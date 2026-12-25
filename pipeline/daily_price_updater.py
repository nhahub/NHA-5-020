"""
Unified fast parallel daily price/stock/seller updater for Deal Hunter (all 4 stores).
Uses curl_cffi with cached static specs + safe upsert + circuit-breakers + per-store time limits.
"""

from __future__ import annotations

import argparse
import os
import json
import random
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import pandas as pd
from bs4 import BeautifulSoup
from attempts import Attempts
from curl_cffi import requests as cffi_requests

# ==================== SHARED CONSTANTS & HELPERS ====================
UNICODE_JUNK_RE = re.compile(r"[\u200e\u200f\u202a-\u202e\ufeff\xa0]")
PRICE_FIRST_NUM_RE = re.compile(r"(\d[\d,]*(?:\.\d{1,2})?)")
STRICT_CURRENCY_RE = re.compile(
    r"(?<![A-Za-z])(?:EGP|L\.E\.|LE)(?![A-Za-z])\s*(\d[\d,]*(?:\.\d{1,2})?)"
)
RSC_SENTINEL_RE = re.compile(r"^\$(?:undefined|Infinity|-Infinity|NaN|[L@SFQ][A-Za-z0-9_]*|[0-9a-fA-F]{1,4})$")

SOFT_DEADLINE_MINUTES = 90  # Stops scraping cleanly so Databricks sync ALWAYS finishes before timeout

MIN_FLOOR_EGP = {
    "Mobile Phones": 400.0,
    "Tablets": 1500.0,
    "Laptops": 5000.0,
    "Desktops": 3500.0,
    "Monitors": 1500.0,
    "TVs": 2500.0,
    "Wearables": 250.0,
    "Styli": 80.0,
}

AMAZON_BLOCK_SIGS = (
    "sorry! something went wrong",
    "dogs of amazon",
    "api-services-support@amazon.com",
    "to discuss automated access",
    "request could not be satisfied",
    "enter the characters you see below",
    "type the characters you see in this image",
    "validatecaptcha",
)


def log(msg: str) -> None:
    print(msg, flush=True)


def now_stamp() -> tuple[str, str]:
    now = datetime.now(timezone.utc)
    return now.strftime("%Y-%m-%d"), now.strftime("%H:%M:%S")


def clean_text(val: Any) -> str:
    if val is None or (isinstance(val, float) and pd.isna(val)):
        return ""
    s = str(val)
    if s.startswith("$") and RSC_SENTINEL_RE.match(s.strip()):
        return ""
    return re.sub(r"\s+", " ", UNICODE_JUNK_RE.sub(" ", s)).strip()


def clean_price(val: Any, from_cents: bool = False) -> float | None:
    if val is None or val == "" or (isinstance(val, float) and pd.isna(val)):
        return None
    if isinstance(val, str) and val.strip().startswith("$") and RSC_SENTINEL_RE.match(val.strip()):
        return None
    try:
        if isinstance(val, (int, float)):
            num = float(val)
        else:
            m = PRICE_FIRST_NUM_RE.search(str(val))
            if not m:
                return None
            num = float(m.group(1).replace(",", ""))
        if from_cents:
            num = num / 100.0
        num = round(num, 2)
        return num if num > 0 else None
    except (TypeError, ValueError):
        return None


def finalize_pricing(orig: float | None, curr: float | None) -> tuple[float | None, float | None, float | None, float | None]:
    if curr is None:
        return None, None, None, None
    if orig is None or orig < curr:
        orig = curr
    save = round(orig - curr, 2)
    disc = round((save / orig) * 100.0, 2) if orig > 0 and save > 0 else 0.0
    return orig, curr, disc, save


def parse_count(val: Any) -> int | None:
    if val is None or val == "" or (isinstance(val, float) and pd.isna(val)):
        return None
    if isinstance(val, (int, float)):
        return int(round(val))
    m = re.search(r"(\d[\d,]*)", str(val))
    return int(m.group(1).replace(",", "")) if m else None


# ==================== 1. DREAM 2000 (Shopify .js) ====================
def due_indices(df, limit=None):
    """Skip recently confirmed rows on catch-up sweeps, without rearranging the CSV."""
    if not {"scrape_date", "scrape_time"} <= set(df) or not os.getenv("DH_SWEEP"):
        return df.index.tolist()[:limit]
    stamp = pd.to_datetime(df.scrape_date.fillna("").astype(str) + " " +
                           df.scrape_time.fillna("").astype(str), errors="coerce", utc=True)
    now = datetime.now(timezone.utc)
    due = stamp[stamp.isna() | (stamp <= now - timedelta(hours=18)) | (stamp > now)]
    # Rotate equal-age failures so a blocked prefix cannot starve later products.
    order = due.sample(frac=1, random_state=int(os.getenv("GITHUB_RUN_ID", "0")) % (2**32))
    ordered = order.sort_values(kind="stable", na_position="first").index.tolist()
    # Interleave the oldest rows with a shuffled remainder on every sweep.
    oldest = ordered[:len(ordered)//2]
    set_old = set(oldest)
    rest = [idx for idx in order.index if idx not in set_old]
    if len(ordered) < 20:
        return ordered[:limit]
    return ([idx for pair in zip(oldest, rest) for idx in pair] + rest[len(oldest):])[:limit]


def eligible_handles(df, limit):
    return df.loc[due_indices(df), "product_handle"].dropna().astype(str).str.lower().unique().tolist()[:limit]


def update_dream2000(csv_path: Path, limit: int | None = None, workers: int = 1) -> dict[str, int]:
    df = pd.read_csv(csv_path, dtype={"variant_id": str, "sku": str, "parent_sku": str, "barcode": str})
    handles = eligible_handles(df, limit)
    if limit:
        handles = handles[:limit]

    journal = Attempts(csv_path.parent, "dream2000")
    due = len(handles)
    handles = journal.queue(handles, lambda task: task)
    log(f"[Dream 2000] Starting {len(handles)} handles ({workers} workers)...")
    headers = {
        "accept": "application/json, text/javascript, */*; q=0.01",
        "accept-language": "en-US,en;q=0.9",
        "x-requested-with": "XMLHttpRequest",
        "referer": "https://dream2000.com/en/",
    }
    tl = threading.local()
    sessions: list[Any] = []
    lock = threading.Lock()

    def get_sess():
        if not hasattr(tl, "s"):
            s = cffi_requests.Session(impersonate="chrome")
            tl.s = s
            with lock:
                sessions.append(s)
        return tl.s

    stop = threading.Event()
    deadline = time.monotonic() + SOFT_DEADLINE_MINUTES * 60

    def fetch_handle(handle: str):
        if stop.is_set() or time.monotonic() >= deadline:
            return handle, None
        time.sleep(1.5)
        journal.note(handle, "failed")
        sess = get_sess()
        for url in (f"https://dream2000.com/en/products/{handle}.js", f"https://dream2000.com/products/{handle}.js"):
            for attempt in range(1, 3):
                try:
                    r = sess.get(url, headers=headers, timeout=15)
                    if r.status_code == 200 and (r.text or "").strip().startswith("{"):
                        return handle, r.json()
                    if r.status_code in (403, 429):
                        journal.note(handle, "blocked")
                        if r.status_code == 429:
                            journal.pause(r)
                        log(f"::warning::Dream 2000 HTTP {r.status_code}")
                        if r.status_code == 429:
                            stop.set()
                        return handle, None
                    elif r.status_code == 404:
                        break
                except Exception:
                    time.sleep(0.8 * attempt)
        return handle, None

    updates_by_key: dict[tuple[str, str], dict[str, Any]] = {}
    ok_handles, fail_handles = 0, 0

    try:
        with ThreadPoolExecutor(max_workers=workers) as ex:
            futs = [ex.submit(fetch_handle, h) for h in handles]
            for n, fut in enumerate(as_completed(futs), 1):
                handle, payload = fut.result()
                if not isinstance(payload, dict) or not payload.get("variants"):
                    fail_handles += 1
                    continue
                journal.note(handle, "ok")
                ok_handles += 1
                for v in payload["variants"]:
                    if not isinstance(v, dict):
                        continue
                    vid = str(v.get("id") or "")
                    if not vid:
                        continue
                    curr = clean_price(v.get("price"), from_cents=True)
                    orig = clean_price(v.get("compare_at_price"), from_cents=True)
                    orig, curr, disc, save = finalize_pricing(orig, curr)
                    in_stock = bool(v.get("available", True))
                    updates_by_key[(handle, vid)] = {
                        "original_price": orig,
                        "price_after_discount": curr,
                        "discount_percent": disc,
                        "save": save,
                        "availability": "In Stock" if in_stock else "Out of Stock",
                        "in_stock": in_stock,
                        "price_source": "shopify_js" if curr is not None else "unavailable",
                        "scrape_date": now_stamp()[0],
                        "scrape_time": now_stamp()[1],
                    }
                if n % 100 == 0 or n == len(handles):
                    log(f"[Dream 2000] {n}/{len(handles)} handles | ok={ok_handles} | fail={fail_handles}")
    finally:
        for s in sessions:
            try:
                s.close()
            except Exception:
                pass

    updated_rows = 0
    for idx, row in df.iterrows():
        key = (str(row["product_handle"]).lower(), str(row["variant_id"]))
        upd = updates_by_key.get(key)
        if upd and upd.get("price_after_discount") is not None:
            for col, val in upd.items():
                df.at[idx, col] = val
            updated_rows += 1

    outcomes = journal.finish("Dream 2000", due)
    df.to_csv(csv_path, index=False, encoding="utf-8-sig")
    log(f"[Dream 2000] DONE | handles_ok={ok_handles}/{len(handles)} | rows_updated={updated_rows}")
    return {"outcomes": outcomes, "handles_ok": ok_handles, "handles_fail": fail_handles, "rows_updated": updated_rows}


# ==================== 2. DUBAI PHONE (Next.js RSC Props) ====================
def _extract_balanced_json_at(text: str, start_idx: int, max_len: int = 2_000_000):
    if start_idx < 0 or start_idx >= len(text) or text[start_idx] != "{":
        return None
    d, in_str, esc = 0, False, False
    for k in range(start_idx, min(len(text), start_idx + max_len)):
        c = text[k]
        if esc:
            esc = False
            continue
        if c == "\\":
            esc = True
            continue
        if c == '"':
            in_str = not in_str
            continue
        if not in_str:
            if c == "{":
                d += 1
            elif c == "}":
                d -= 1
                if d == 0:
                    try:
                        return json.loads(text[start_idx : k + 1], strict=False)
                    except Exception:
                        return None
    return None


def _extract_dubaiphone_rsc(html: str):
    chunks = []
    for m in re.finditer(r'self\.__next_f\.push\(\[\s*\d+\s*,\s*"((?:\\.|[^"\\])*)"\s*\]\)', html):
        try:
            chunks.append(json.loads('"' + m.group(1) + '"'))
        except Exception:
            continue
    if not chunks:
        return None
    joined = "".join(chunks)

    best_props, best_score = None, -1
    for pat in (r'"product"\s*:\s*\{\s*"id"\s*:', r'"variantResolution"\s*:\s*\{'):
        for m in re.finditer(pat, joined):
            idx, depth, starts = m.start(), 0, []
            for j in range(idx - 1, max(-1, idx - 60000), -1):
                ch = joined[j]
                if ch == "}":
                    depth += 1
                elif ch == "{":
                    if depth == 0:
                        starts.append(j)
                        if len(starts) >= 2:
                            break
                    else:
                        depth -= 1
            for st_i in starts:
                obj = _extract_balanced_json_at(joined, st_i)
                if not isinstance(obj, dict):
                    continue
                sc = (5 if isinstance(obj.get("product"), dict) else 0) + (
                    5 if isinstance(obj.get("variantResolution"), dict) else 0
                )
                if sc > best_score:
                    best_score, best_props = sc, obj
        if best_score >= 10:
            break
    return best_props


def _dp_parse_stock(stock_val: Any, qty_val: Any, fallback_in_stock: Any = None) -> tuple[str, bool | None]:
    qty = int(qty_val) if isinstance(qty_val, (int, float)) else None
    is_in_stock, store_only = None, False
    if isinstance(stock_val, bool):
        is_in_stock = stock_val
    elif isinstance(stock_val, (int, float)):
        is_in_stock = stock_val > 0
        qty = qty if qty is not None else int(stock_val)
    elif isinstance(stock_val, dict):
        store_only = bool(stock_val.get("inStoreOnly") or stock_val.get("storeOnly"))
        if isinstance(stock_val.get("inStock"), bool):
            is_in_stock = stock_val["inStock"]
        elif isinstance(stock_val.get("available"), bool):
            is_in_stock = stock_val["available"]
    elif isinstance(stock_val, str):
        low = stock_val.lower()
        store_only = "store" in low
        if any(w in low for w in ("out of stock", "outofstock", "out_of_stock", "unavailable", "sold")):
            is_in_stock = False
        elif any(w in low for w in ("in stock", "instock", "in_stock", "available")):
            is_in_stock = True

    if is_in_stock is None:
        is_in_stock = (qty > 0) if qty is not None else (fallback_in_stock if isinstance(fallback_in_stock, bool) else None)

    if is_in_stock is False:
        return ("Out of Stock (In Store Only)" if store_only else "Out of Stock"), False
    if store_only:
        return "Available in Store Only", True
    if is_in_stock is True:
        return (f"Only {qty} left in stock" if qty is not None and 0 < qty <= 5 else "In Stock"), True
    return "Unknown", None


def _dp_parse_price(entry: Any, fallback_obj: Any = None):
    orig, curr = None, None
    if isinstance(entry, dict):
        curr = clean_price(entry.get("current") or entry.get("sale_price") or entry.get("salePrice") or entry.get("price"))
        orig = clean_price(entry.get("original") or entry.get("regular_price") or entry.get("regularPrice") or entry.get("old_price"))
    else:
        curr = clean_price(entry)
    if curr is None and isinstance(fallback_obj, dict):
        curr = clean_price(fallback_obj.get("current") or fallback_obj.get("price"))
        orig = orig or clean_price(fallback_obj.get("original") or fallback_obj.get("regular_price"))
    return finalize_pricing(orig, curr)


def dubai_structured_variants(html, ids):
    """Only exact SKUs in a public Product or ProductGroup can identify a variant."""
    prices, stock = {}, {}
    for tag in BeautifulSoup(html, "lxml").select('script[type="application/ld+json"]'):
        try:
            data = json.loads(tag.string or "")
        except ValueError:
            continue
        queue = data if isinstance(data, list) else [data]
        for item in queue:
            if not isinstance(item, dict):
                continue
            for name in ("@graph", "hasVariant"):
                values = item.get(name, [])
                queue.extend(values if isinstance(values, list) else [values])
            sku = str(item.get("sku", "")).strip().upper()
            if item.get("@type") != "Product" or sku not in ids:
                continue
            offers = item.get("offers")
            if isinstance(offers, list):
                offers = offers[0] if len(offers) == 1 else None
            if not isinstance(offers, dict) or offers.get("priceCurrency") != "EGP":
                continue
            price = clean_price(offers.get("price"))
            status = str(offers.get("availability", "")).rsplit("/", 1)[-1]
            if price and status in ("InStock", "OutOfStock"):
                prices[sku] = price
                stock[sku] = status == "InStock"
    if prices:
        return {"product": {}, "_source": "schema_org", "variantResolution": {
            "variantIdMap": {sku: ids[sku] for sku in prices},
            "variantPriceMap": prices, "variantStockMap": stock,
        }}
    return None


def update_dubaiphone(csv_path: Path, limit: int | None = None, workers: int = 1) -> dict[str, int]:
    df = pd.read_csv(csv_path, dtype={"variant_id": str, "sku": str, "parent_sku": str, "barcode": str})
    handles = eligible_handles(df, limit)
    if limit:
        handles = handles[:limit]

    journal = Attempts(csv_path.parent, "dubaiphone")
    due = len(handles)
    handles = journal.queue(handles, lambda task: task)
    log(f"[Dubai Phone] Starting {len(handles)} handles ({workers} workers)...")
    headers = {
        "accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "accept-language": "en-US,en;q=0.9",
        "referer": "https://www.dubaiphone.net/en/",
    }
    sku_ids = {}
    if "sku" in df:
        for row in df.dropna(subset=["sku", "variant_id", "product_handle"]).itertuples():
            sku_ids.setdefault(str(row.product_handle).lower(), {})[str(row.sku).upper()] = str(row.variant_id)
    tl = threading.local()
    sessions: list[Any] = []
    lock = threading.Lock()

    def get_sess():
        if not hasattr(tl, "s"):
            s = cffi_requests.Session(impersonate="chrome")
            tl.s = s
            with lock:
                sessions.append(s)
        return tl.s

    stop = threading.Event()
    deadline = time.monotonic() + SOFT_DEADLINE_MINUTES * 60

    def fetch_handle(handle: str):
        if stop.is_set() or time.monotonic() >= deadline:
            return handle, None
        time.sleep(1.5)
        journal.note(handle, "failed")
        sess = get_sess()
        url = f"https://www.dubaiphone.net/en/shop/{handle}"
        for attempt in range(1, 3):
            try:
                r = sess.get(url, headers=headers, timeout=18)
                if r.status_code == 200 and "__next_f" in (r.text or ""):
                    props = _extract_dubaiphone_rsc(r.text)
                    if isinstance(props, dict) and isinstance(props.get("product"), dict):
                        return handle, props
                if r.status_code == 200:
                    return handle, dubai_structured_variants(r.text, sku_ids.get(handle, {}))
                if r.status_code in (403, 429):
                    journal.note(handle, "blocked")
                    if r.status_code == 429:
                        journal.pause(r)
                    stop.set()
                    log(f"::warning::Dubai Phone returned HTTP {r.status_code}. Stopping until next run.")
                    return handle, None
                elif r.status_code == 404:
                    break
            except Exception:
                time.sleep(0.8 * attempt)
        return handle, None

    updates_by_key: dict[tuple[str, str], dict[str, Any]] = {}
    ok_handles, fail_handles = 0, 0

    try:
        with ThreadPoolExecutor(max_workers=workers) as ex:
            futs = [ex.submit(fetch_handle, h) for h in handles]
            for n, fut in enumerate(as_completed(futs), 1):
                handle, props = fut.result()
                if not props:
                    fail_handles += 1
                    continue
                journal.note(handle, "ok")
                ok_handles += 1
                prod = props["product"]
                vr = props.get("variantResolution")
                if isinstance(vr, dict) and isinstance(vr.get("variantIdMap"), dict) and vr["variantIdMap"]:
                    id_map = vr.get("variantIdMap") or {}
                    price_map = vr.get("variantPriceMap") or {}
                    stock_map = vr.get("variantStockMap") or {}
                    qty_map = vr.get("variantQtyMap") or {}
                    for ck, raw_vid in id_map.items():
                        vid = str(raw_vid) if raw_vid is not None else ck
                        orig, curr, disc, save = _dp_parse_price(price_map.get(ck))
                        avail, in_stock = _dp_parse_stock(stock_map.get(ck), qty_map.get(ck), prod.get("inStock"))
                        updates_by_key[(handle, vid)] = {
                            "original_price": orig,
                            "price_after_discount": curr,
                            "discount_percent": disc,
                            "save": save,
                            "availability": avail,
                            "in_stock": in_stock,
                            "price_source": props.get("_source", "rsc_props") if curr is not None else "unavailable",
                            "scrape_date": now_stamp()[0],
                            "scrape_time": now_stamp()[1],
                        }
                else:
                    vid = clean_text(prod.get("id")) or handle
                    orig, curr, disc, save = _dp_parse_price(prod.get("price"))
                    avail, in_stock = _dp_parse_stock(prod.get("inStock"), prod.get("maxQty"), prod.get("inStock"))
                    updates_by_key[(handle, vid)] = {
                        "original_price": orig,
                        "price_after_discount": curr,
                        "discount_percent": disc,
                        "save": save,
                        "availability": avail,
                        "in_stock": in_stock,
                        "price_source": props.get("_source", "rsc_props") if curr is not None else "unavailable",
                        "scrape_date": now_stamp()[0],
                        "scrape_time": now_stamp()[1],
                    }
                if n % 100 == 0 or n == len(handles):
                    log(f"[Dubai Phone] {n}/{len(handles)} handles | ok={ok_handles} | fail={fail_handles}")
    finally:
        for s in sessions:
            try:
                s.close()
            except Exception:
                pass

    updated_rows = 0
    for idx, row in df.iterrows():
        key = (str(row["product_handle"]).lower(), str(row["variant_id"]))
        upd = updates_by_key.get(key)
        if upd and upd.get("price_after_discount") is not None:
            for col, val in upd.items():
                df.at[idx, col] = val
            updated_rows += 1

    outcomes = journal.finish("Dubai Phone", due)
    df.to_csv(csv_path, index=False, encoding="utf-8-sig")
    log(f"[Dubai Phone] DONE | handles_ok={ok_handles}/{len(handles)} | rows_updated={updated_rows}")
    return {"outcomes": outcomes, "handles_ok": ok_handles, "handles_fail": fail_handles, "rows_updated": updated_rows}


# ==================== 3. NOON EGYPT (Catalog API v3) ====================
def _noon_api_path(link: str, sku: str) -> str:
    sku = re.sub(r"-\d+$", "", str(sku).strip()).upper()
    if link and isinstance(link, str) and "/p/" in link:
        path = urlparse(link).path.strip("/")
        if path.lower().startswith("egypt-en/"):
            path = path[len("egypt-en/") :]
        if f"/{sku.lower()}/p" in f"/{path.lower()}":
            return path.rstrip("/") + "/"
    return f"{sku}/p/"


def structured_offer(html, sku):
    for script in BeautifulSoup(html, "lxml").select('script[type="application/ld+json"]'):
        try:
            root = json.loads(script.string or "")
        except ValueError:
            continue
        nodes = root if isinstance(root, list) else [root]
        for item in nodes:
            if not isinstance(item, dict):
                continue
            if isinstance(item.get("@graph"), list):
                nodes.extend(item["@graph"])
            if item.get("@type") != "Product" or str(item.get("sku", "")).upper() != sku:
                continue
            offers = item.get("offers")
            for offer in offers if isinstance(offers, list) else [offers]:
                if not isinstance(offer, dict) or offer.get("priceCurrency") != "EGP":
                    continue
                price = clean_price(offer.get("price"))
                stock = str(offer.get("availability", "")).split("/")[-1]
                if price and stock in ("InStock", "OutOfStock"):
                    return {"price": price, "is_buyable": stock == "InStock", "_source": "schema_org"}
    return None


noon_structured_offer = structured_offer


def price_queue(journal, tasks, df):
    """Reserve four of five slots for priced offers. Rotate both queues independently."""
    queued = journal.queue(tasks, lambda task: task[1])
    if not journal.enabled or "price_after_discount" not in df:
        return queued
    active, revisit = [], []
    for task in queued:
        idx, key, _ = task
        status = journal.records.get(key, [0, ""])[1]
        priced = clean_price(df.at[idx, "price_after_discount"]) is not None
        bucket = active if priced and status not in ("unavailable", "not_found") else revisit
        bucket.append(task)
    result = []
    for i in range(max(len(revisit), (len(active) + 3) // 4)):
        result.extend(active[4*i:4*i+4])
        result.extend(revisit[i:i+1])
    return result


def update_noon(csv_path: Path, limit: int | None = None, workers: int = 2, max_consec_blocks: int = 25) -> dict[str, int]:
    df = pd.read_csv(csv_path, dtype={"sku": str, "parent_sku": str})
    idxs = due_indices(df, limit)
    tasks = [(i, str(df.at[i, "sku"]).strip().upper(), str(df.at[i, "link"] or "")) for i in idxs]

    journal = Attempts(csv_path.parent, "noon")
    known_skus = set(df["sku"].astype(str).str.upper())
    due = len(tasks)
    tasks = price_queue(journal, tasks, df)
    log(f"[Noon] Starting {len(tasks)} SKUs ({workers} workers, {SOFT_DEADLINE_MINUTES}m soft cap)...")
    headers = {
        "accept": "application/json, text/plain, */*",
        "accept-language": "en-US,en;q=0.9",
        "x-locale": "en-eg",
        "x-platform": "web",
        "x-cms": "v2",
        "referer": "https://www.noon.com/egypt-en/",
        "origin": "https://www.noon.com",
    }

    tl = threading.local()
    sessions: list[Any] = []
    lock = threading.Lock()
    stop_event = threading.Event()
    deadline = time.time() + (SOFT_DEADLINE_MINUTES * 60)
    consec_blocks = 0

    def get_sess():
        if not hasattr(tl, "s"):
            s = cffi_requests.Session(impersonate="firefox")
            tl.s = s
            with lock:
                sessions.append(s)
        return tl.s

    def fetch_row(task: tuple[int, str, str]):
        idx, sku, link = task
        if stop_event.is_set():
            return idx, sku, "skipped", None
        if time.time() >= deadline:
            stop_event.set()
            return idx, sku, "skipped", None

        time.sleep(1.3)
        api_path = _noon_api_path(link, sku)
        sess = get_sess()

        for path in dict.fromkeys((api_path, f"{sku}/p/")):
            url = f"https://www.noon.com/_svc/catalog/api/v3/u/{path}"
            for attempt in range(1, 3):
                if stop_event.is_set() or time.time() >= deadline:
                    return idx, sku, "skipped", None
                try:
                    r = sess.get(url, headers=headers, timeout=12)
                    if r.status_code == 200:
                        data = r.json()
                        prod = data.get("product") if isinstance(data, dict) else None
                        if isinstance(prod, dict):
                            return idx, sku, "ok", prod
                        break  # Do not repeat a successful but empty response.
                    elif r.status_code in (403, 429):
                        if r.status_code == 429:
                            journal.pause(r)
                            stop_event.set()
                        return idx, sku, "blocked", None
                    elif r.status_code == 404:
                        break
                except Exception:
                    time.sleep(0.8 * attempt)
        # Only accept an offer for the exact SKU from its public product page.
        if stop_event.is_set() or time.time() >= deadline:
            return idx, sku, "skipped", None
        if urlparse(link).hostname == "www.noon.com" and link.startswith("https://"):
            try:
                page = sess.get(link, timeout=15)
                if page.status_code == 200:
                    product = noon_structured_offer(page.text, sku)
                    if product:
                        return idx, sku, "ok", product
                elif page.status_code in (404, 410):
                    return idx, sku, "not_found", None
                elif page.status_code in (403, 429):
                    if page.status_code == 429:
                        journal.pause(page)
                        stop_event.set()
                    return idx, sku, "blocked", None
            except Exception:
                pass
        return idx, sku, "failed", None

    updated, failed, blocked = 0, 0, 0

    try:
        with ThreadPoolExecutor(max_workers=workers) as ex:
            futs = [ex.submit(fetch_row, t) for t in tasks]
            for n, fut in enumerate(as_completed(futs), 1):
                idx, sku, status, prod = fut.result()
                journal.note(str(df.at[idx, "sku"]).strip().upper(), status)
                if status == "ok" and isinstance(prod, dict):
                    consec_blocks = 0
                    default_code = prod.get("offer_code")
                    variants = prod.get("variants") or []
                    mv = next((v for v in variants if isinstance(v, dict) and re.sub(r"-\d+$", "", str(v.get("sku", ""))).upper() == sku), None)
                    if mv is None and (variants or (prod.get("sku") and re.sub(r"-\d+$", "", str(prod["sku"])).upper() != sku)):
                        journal.note(sku, "mismatch")
                        failed += 1
                        continue
                    exact = re.sub(r"-\d+$", "", str(prod.get("sku") or "")).upper() == sku
                    if exact or mv is not None:
                        # Hints never supply prices. The weekly job must verify the sibling independently.
                        for group in prod.get("groups") or []:
                            if not isinstance(group, dict):
                                continue
                            for option in group.get("options") or []:
                                if isinstance(option, dict):
                                    other = re.sub(r"-\d+$", "", str(option.get("sku") or "")).upper()
                                    if other not in known_skus and re.fullmatch(r"[A-Z0-9]{5,48}", other):
                                        journal.siblings[other] = [sku, int(time.time())]
                    if mv is not None and not exact and not (isinstance(mv.get("offers"), list) and mv["offers"]):
                        journal.note(sku, "no_price")
                        failed += 1
                        continue
                    offers = (mv.get("offers") if mv and isinstance(mv.get("offers"), list) else prod.get("offers")) or []
                    first = next((o for o in offers if isinstance(o, dict) and o.get("offer_code") == default_code), offers[0] if offers else None)

                    if isinstance(first, dict):
                        raw_p = clean_price(first.get("price"))
                        raw_s = clean_price(first.get("sale_price"))
                        seller = clean_text(first.get("store_name") or first.get("seller_name"))
                        qty = first.get("stock")
                        if not first.get("is_buyable", True):
                            avail = "Out of Stock"
                        elif isinstance(qty, (int, float)) and 0 < qty <= 10:
                            avail = f"Only {int(qty)} left in stock"
                        else:
                            avail = "In Stock"
                    else:
                        raw_p, raw_s = clean_price(prod.get("price")), clean_price(prod.get("sale_price"))
                        seller = ""
                        avail = "In Stock" if prod.get("is_buyable") else "Out of Stock"

                    if (first if isinstance(first, dict) else prod).get("is_buyable") is False:
                        journal.note(sku, "unavailable")
                        continue
                    curr = raw_s if raw_s is not None else raw_p
                    orig = raw_p if (raw_p is not None and curr is not None and raw_p >= curr) else curr
                    orig, curr, disc, save = finalize_pricing(orig, curr)

                    if curr is None:
                        journal.note(sku, "no_price")
                        failed += 1
                        continue
                    df.at[idx, "original_price"] = orig
                    df.at[idx, "price_after_discount"] = curr
                    df.at[idx, "discount_percent"] = disc
                    df.at[idx, "save"] = save
                    df.at[idx, "availability"] = avail
                    df.at[idx, "price_source"] = prod.get("_source", "api_v3")
                    if seller:
                        df.at[idx, "seller"] = seller
                    rev = prod.get("product_rating") or {}
                    if isinstance(rev, dict):
                        if rev.get("value"):
                            try:
                                rv = round(float(rev["value"]), 2)
                                if rv > 0:
                                    df.at[idx, "rate"] = rv
                            except ValueError:
                                pass
                        c_val = parse_count(rev.get("count"))
                        if c_val and c_val > 0:
                            df.at[idx, "number_of_rates"] = c_val
                    df.at[idx, "scrape_date"], df.at[idx, "scrape_time"] = now_stamp()
                    updated += 1
                elif status == "blocked":
                    blocked += 1
                    consec_blocks += 1
                    if consec_blocks >= max_consec_blocks:
                        log(f"[Noon] Circuit breaker triggered ({consec_blocks} consecutive blocks). Saving partial updates.")
                        stop_event.set()
                elif status in ("failed", "not_found"):
                    failed += 1

                if n % 200 == 0 or n == len(tasks):
                    log(f"[Noon] {n}/{len(tasks)} | updated={updated} | blocked={blocked} | failed={failed}")
    finally:
        for s in sessions:
            try:
                s.close()
            except Exception:
                pass

    outcomes = journal.finish("Noon", due)
    df.to_csv(csv_path, index=False, encoding="utf-8-sig")
    log(f"[Noon] DONE | updated={updated}/{len(tasks)} | blocked={blocked} | failed={failed}")
    return {"outcomes": outcomes, "rows_updated": updated, "blocked": blocked, "failed": failed}


# ==================== 4. AMAZON EGYPT (PDP + Conditional AOD) ====================
def _amazon_is_blocked(html: str) -> bool:
    if not html or len(html) < 4000:
        return True
    low = html.lower()
    if any(sig in low for sig in AMAZON_BLOCK_SIGS):
        return True
    return "producttitle" not in low and "dp-container" not in low


def _amazon_parse_aod(aod_html: str) -> list[dict[str, Any]]:
    soup = BeautifulSoup(aod_html, "lxml")
    offers = soup.select("#aod-pinned-offer, #aod-offer") or soup.select("div[id^='aod-offer-'][class*='a-section']")
    parsed = []
    for off in offers:
        off_id = (off.get("id") or "").lower()
        off_low = clean_text(off.get_text(" ", strip=True)).lower()
        if off_id == "aod-pinned-offer" and (
            "currently unavailable" in off_low
            or "no featured offers available" in off_low
            or not off.select_one(".a-price, span[id^='aod-price-']")
        ):
            continue
        p_val = None
        for psel in (
            "span[id^='aod-price-'] .a-offscreen",
            "span[id^='aod-price-'] .aok-offscreen",
            ".a-price:not(.a-text-price) .a-offscreen",
            ".a-price:not(.a-text-price) .aok-offscreen",
        ):
            el = off.select_one(psel)
            if el:
                p_val = clean_price(el.get_text(strip=True))
                if p_val:
                    break
        if p_val is None:
            pnode = off.select_one("span[id^='aod-price-'], #aod-offer-price")
            if pnode:
                m = STRICT_CURRENCY_RE.search(clean_text(pnode.get_text(" ", strip=True)))
                if m:
                    p_val = clean_price(m.group(1))
        if p_val is None:
            continue
        cond = clean_text((off.select_one("#aod-offer-heading") or off).get_text(" ", strip=True))
        s_el = off.select_one("#aod-offer-soldBy a, #aod-offer-soldBy .a-col-right, div[id*='soldBy'] a")
        parsed.append({
            "price": p_val,
            "is_new": ("new" in cond.lower()) or ("used" not in cond.lower()),
            "condition": cond or "New",
            "seller": clean_text(s_el.get_text(" ", strip=True)) if s_el else "",
        })
    return parsed


def update_amazon(csv_path: Path, limit: int | None = None, workers: int = 1, max_consec_blocks: int = 20) -> dict[str, int]:
    df = pd.read_csv(csv_path, dtype={"asin": str, "parent_asin": str})
    idxs = due_indices(df, limit)
    tasks = [(i, str(df.at[i, "asin"]).strip().upper(), str(df.at[i, "category"] or "")) for i in idxs]

    journal = Attempts(csv_path.parent, "amazon")
    due = len(tasks)
    tasks = price_queue(journal, tasks, df)
    log(f"[Amazon] Starting {len(tasks)} ASINs ({workers} workers, {SOFT_DEADLINE_MINUTES}m soft cap)...")
    headers = {
        "accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "accept-language": "en-US,en;q=0.9",
        "referer": "https://www.amazon.eg/-/en/",
    }
    tl = threading.local()
    sessions: list[Any] = []
    lock = threading.Lock()
    stop_event = threading.Event()
    deadline = time.time() + (SOFT_DEADLINE_MINUTES * 60)
    consec_blocks = 0

    def get_sess():
        if not hasattr(tl, "s"):
            s = cffi_requests.Session(impersonate="chrome")
            try:
                s.get("https://www.amazon.eg/-/en/", headers=headers, timeout=12)
            except Exception:
                pass
            tl.s = s
            with lock:
                sessions.append(s)
        return tl.s

    def fetch_row(task: tuple[int, str, str]):
        idx, asin, cat = task
        if stop_event.is_set():
            return idx, "skipped", None
        if time.time() >= deadline:
            stop_event.set()
            return idx, "skipped", None

        time.sleep(1.5)
        sess = get_sess()

        html = None
        for attempt in range(1, 3):
            if stop_event.is_set() or time.time() >= deadline:
                return idx, "skipped", None
            try:
                r = sess.get(f"https://www.amazon.eg/-/en/dp/{asin}?th=1&psc=1", headers=headers, timeout=15)
                if r.status_code == 200 and _amazon_is_blocked(r.text):
                    return idx, "blocked", None
                if r.status_code == 200:
                    html = r.text
                    break
                if r.status_code in (403, 429):
                    if r.status_code == 429:
                        journal.pause(r)
                        stop_event.set()
                    return idx, "blocked", None
                if r.status_code in (404, 410):
                    return idx, "not_found", None
                time.sleep(1.5 * attempt)
            except Exception:
                time.sleep(1.0 * attempt)

        if not html:
            return idx, "failed", None

        soup = BeautifulSoup(html, "lxml")
        selected = soup.select_one("input#ASIN, input[name=ASIN]")
        selected_id = str(selected.get("value", "")).strip().upper() if selected else ""
        if selected_id and selected_id != asin:
            return idx, "failed", None
        curr, orig, seller, avail, source = None, None, "", "", "unavailable"

        for sel in ("#corePriceDisplay_desktop_feature_div", "#apex_desktop_newAccordionRow", "#apex_desktop", "#corePrice_feature_div"):
            area = soup.select_one(sel)
            if not area:
                continue
            for psel in (".priceToPay .a-offscreen", ".priceToPay .aok-offscreen", ".apexPriceToPay .a-offscreen", ".a-price:not(.a-text-price) .a-offscreen"):
                el = area.select_one(psel)
                if el:
                    curr = clean_price(el.get_text(strip=True))
                    if curr:
                        break
            if curr:
                for osel in (".basisPrice .a-price.a-text-price .a-offscreen", 'span[data-a-strike="true"] .a-offscreen', ".a-price.a-text-price .a-offscreen"):
                    oel = area.select_one(osel)
                    if oel:
                        orig = clean_price(oel.get_text(strip=True))
                        if orig:
                            break
                source = "buy_box"
                break

        avail_el = soup.select_one("#availability span, #outOfStock .a-color-price")
        if avail_el:
            avail = clean_text(avail_el.get_text(" ", strip=True))
        seller_el = soup.select_one('#sellerProfileTriggerId, div[tabular-attribute-name="Sold by"] .tabular-buybox-text')
        if seller_el:
            seller = clean_text(seller_el.get_text(" ", strip=True))

        if curr is None:
            offer = structured_offer(html, asin)
            if offer:
                curr, source = offer["price"], "schema_org"
                avail = "In Stock" if offer["is_buyable"] else "Out of Stock"
        if curr is None and (
            soup.select_one("#buybox-see-all-buying-choices, span[data-action='show-all-offers-display'], #aod-ingress-link")
            or "see all buying options" in html.lower()
        ):
            try:
                ar = sess.get(
                    f"https://www.amazon.eg/-/en/gp/product/ajax/ref=dp_aod_NEW_mbc?asin={asin}&pc=dp&experienceId=aodAjaxMain",
                    headers={**headers, "x-requested-with": "XMLHttpRequest"},
                    timeout=12,
                )
                if ar.status_code == 429:
                    journal.pause(ar)
                    stop_event.set()
                    return idx, "blocked", None
                if ar.status_code == 200 and ("aod-offer" in ar.text or "aod-price" in ar.text):
                    offers = _amazon_parse_aod(ar.text)
                    if offers:
                        best = min([o for o in offers if o["is_new"]] or offers, key=lambda x: x["price"])
                        curr = best["price"]
                        seller = best["seller"] or seller
                        avail = f"Available via Buying Options ({best['condition']}, {len(offers)} options)"
                        source = "buying_options_drawer"
            except Exception:
                pass

        if curr is not None and curr < MIN_FLOOR_EGP.get(cat, 0.0):
            return idx, "failed", None

        orig, curr, disc, save = finalize_pricing(orig, curr)
        if curr is None and selected_id == asin and any(term in avail.lower() for term in
                ("currently unavailable", "out of stock", "temporarily unavailable")):
            return idx, "unavailable", None

        rate = None
        r_el = soup.select_one("#acrPopover .a-size-base.a-color-base, #acrPopover span.a-icon-alt")
        if r_el:
            mr = re.search(r"(\d+(?:\.\d+)?)", r_el.get_text(strip=True))
            if mr:
                rate = float(mr.group(1))
        num_rates = None
        rev_el = soup.select_one("#acrCustomerReviewText")
        if rev_el:
            num_rates = parse_count(rev_el.get_text(strip=True))

        if curr is None:
            return idx, "failed", None
        return idx, "ok", {
            "original_price": orig,
            "price_after_discount": curr,
            "discount_percent": disc,
            "save": save,
            "availability": avail,
            "price_source": source,
            "seller": seller,
            "rate": rate,
            "number_of_rates": num_rates,
        }

    updated, failed, blocked = 0, 0, 0

    try:
        with ThreadPoolExecutor(max_workers=workers) as ex:
            futs = [ex.submit(fetch_row, t) for t in tasks]
            for n, fut in enumerate(as_completed(futs), 1):
                idx, status, upd = fut.result()
                journal.note(str(df.at[idx, "asin"]).strip().upper(), status)
                if status == "ok" and isinstance(upd, dict) and upd.get("price_after_discount") is not None:
                    consec_blocks = 0
                    for col in ("original_price", "price_after_discount", "discount_percent", "save", "availability", "price_source"):
                        df.at[idx, col] = upd[col]
                    if upd["seller"]:
                        df.at[idx, "seller"] = upd["seller"]
                    if upd["rate"] is not None:
                        df.at[idx, "rate"] = upd["rate"]
                    if upd["number_of_rates"] is not None:
                        df.at[idx, "number_of_rates"] = upd["number_of_rates"]
                    df.at[idx, "scrape_date"], df.at[idx, "scrape_time"] = now_stamp()
                    updated += 1
                elif status == "blocked":
                    blocked += 1
                    consec_blocks += 1
                    if consec_blocks >= max_consec_blocks:
                        log(f"[Amazon] Circuit breaker triggered ({consec_blocks} consecutive blocks). Saving partial updates.")
                        stop_event.set()
                elif status in ("failed", "not_found"):
                    failed += 1

                if n % 100 == 0 or n == len(tasks):
                    log(f"[Amazon] {n}/{len(tasks)} | updated={updated} | blocked={blocked} | failed={failed}")
    finally:
        for s in sessions:
            try:
                s.close()
            except Exception:
                pass

    outcomes = journal.finish("Amazon", due)
    df.to_csv(csv_path, index=False, encoding="utf-8-sig")
    log(f"[Amazon] DONE | updated={updated}/{len(tasks)} | blocked={blocked} | failed={failed}")
    return {"outcomes": outcomes, "rows_updated": updated, "blocked": blocked, "failed": failed}


# ==================== PARALLEL STORE ORCHESTRATOR ====================
STORE_FILES = {
    "dream2000": ("dream2000_enriched_products.csv", update_dream2000),
    "dubaiphone": ("dubaiphone_eg_enriched_products.csv", update_dubaiphone),
    "noon": ("noon_eg_enriched_products.csv", update_noon),
    "amazon": ("amazon_eg_enriched_products.csv", update_amazon),
}


def run_updates(data_dir: Path, stores: list[str], limit: int | None = None) -> dict[str, dict[str, int]]:
    def _run_one(st: str):
        fname, fn = STORE_FILES[st]
        fpath = data_dir / fname
        if not fpath.exists():
            log(f"[SKIP] {fpath} not found.")
            return st, {"rows_updated": 0, "skipped": 1}
        t0 = time.time()
        candidate = fpath.with_suffix(".pending.csv")
        candidate.write_bytes(fpath.read_bytes())
        res = fn(candidate, limit=limit)
        if res["rows_updated"]:
            candidate.replace(fpath)
        res["elapsed_sec"] = round(time.time() - t0, 1)
        return st, res

    results: dict[str, dict[str, int]] = {}
    with ThreadPoolExecutor(max_workers=max(1, len(stores))) as ex:
        futs = {ex.submit(_run_one, st): st for st in stores}
        for fut in as_completed(futs):
            try:
                st, res = fut.result()
                results[st] = res
            except Exception as exc:
                st = futs[fut]
                log(f"::warning::{st} failed ({type(exc).__name__}); retaining previous snapshot")
                results[st] = {"rows_updated": 0, "failed": 1}
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", type=Path, default=Path("work/raw"))
    parser.add_argument("--stores", default="all")
    parser.add_argument("--limit", type=int, default=None)
    args = parser.parse_args()

    selected = list(STORE_FILES.keys()) if args.stores.strip().lower() == "all" else [
        s.strip().lower() for s in args.stores.split(",") if s.strip().lower() in STORE_FILES
    ]
    summary = run_updates(args.data_dir, selected, limit=args.limit)
    log("\n=== DAILY UPDATE SUMMARY ===")
    log(json.dumps(summary, indent=2))