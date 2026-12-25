"""
Weekly New-Product Discovery & Conditional Enricher for Deal Hunter (all 4 stores).
Scans live category pages via curl_cffi, diffs against existing Bronze enriched CSVs,
and performs full spec + variant enrichment ONLY on unseen products.

Usage:
  # Local dry test (scans first 1 page per category, max 3 new items/store, no upload):
  python pipeline/discover_new.py --data-dir work/daily_run --stores all --max-pages 1 --max-new 3

  # Full weekly run + automatic Databricks Bronze -> Silver -> Gold -> JSON sync:
  python pipeline/discover_new.py --stores all --sync-databricks
"""

from __future__ import annotations

import argparse
import os
from types import SimpleNamespace
import json
import random
import re
import sys
import time
from collections import deque
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import parse_qsl, urlencode, urljoin, urlparse, urlunparse

import pandas as pd
from bs4 import BeautifulSoup
from curl_cffi import requests as cffi_requests

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(REPO_ROOT / "pipeline"))

from daily_price_updater import (  # noqa: E402
    MIN_FLOOR_EGP,
    STRICT_CURRENCY_RE,
    _amazon_is_blocked,
    _amazon_parse_aod,
    _dp_parse_price,
    _dp_parse_stock,
    _extract_dubaiphone_rsc,
    _noon_api_path,
    clean_price,
    clean_text,
    finalize_pricing,
    now_stamp,
    parse_count,
)

# ==================== SCHEMAS ====================
SHOP_32_COLS = [
    "source", "category", "subcategory", "product_handle", "parent_sku", "variant_id",
    "sku", "barcode", "is_variant", "brand", "name", "variant_title", "color",
    "variant_attributes", "link", "image_link", "original_price", "price_after_discount",
    "discount_percent", "save", "availability", "in_stock", "price_source", "seller",
    "rate", "number_of_rates", "tags", "additional_tags", "highlights", "specifications",
    "scrape_date", "scrape_time",
]

NOON_29_COLS = [
    "source", "category", "subcategory", "parent_sku", "sku", "is_variant", "brand",
    "name", "color", "variant_style", "variant_size", "variant_attributes", "link",
    "image_link", "original_price", "price_after_discount", "discount_percent", "save",
    "availability", "price_source", "seller", "rate", "number_of_rates", "tags",
    "additional_tags", "highlights", "specifications", "scrape_date", "scrape_time",
]

AMAZON_29_COLS = [
    "source", "category", "subcategory", "parent_asin", "asin", "is_variant", "name",
    "color", "variant_style", "variant_size", "variant_attributes", "link", "image_link",
    "original_price", "price_after_discount", "discount_percent", "save", "availability",
    "price_source", "seller", "rate", "number_of_rates", "tags", "additional_tags",
    "item_details", "additional_details", "other_specs", "scrape_date", "scrape_time",
]

# ==================== CATEGORY TARGETS (EXACT REPO FILTERS) ====================
DREAM2000_TARGETS = [
    {"category": "Mobile Phones", "subcategory": "", "url": "https://dream2000.com/en/collections/mobiles?sort_by=manual&filter.v.price.gte=&filter.v.price.lte=&filter.p.vendor=Apple&filter.p.vendor=Google&filter.p.vendor=Honor&filter.p.vendor=Huawei&filter.p.vendor=Infinix&filter.p.vendor=Itel&filter.p.vendor=Motorola&filter.p.vendor=Nokia&filter.p.vendor=Nothing&filter.p.vendor=Nubia&filter.p.vendor=Oppo&filter.p.vendor=Realme&filter.p.vendor=Samsung&filter.p.vendor=Tecno&filter.p.vendor=Vivo&filter.p.vendor=Xiaomi"},
    {"category": "Tablets", "subcategory": "", "url": "https://dream2000.com/en/collections/tablets?filter.p.vendor=Honor&filter.p.vendor=Apple&filter.p.vendor=Samsung&filter.p.vendor=Lenovo&filter.p.vendor=Huawei&filter.p.vendor=Xiaomi&filter.p.vendor=Google&filter.p.vendor=Infinix&filter.p.vendor=G-Tab&filter.p.vendor=Realme&filter.p.vendor=Redmi&filter.p.vendor=TCL"},
    {"category": "Wearables", "subcategory": "Activity Trackers", "url": "https://dream2000.com/en/collections/smart-band?filter.p.vendor=Huawei&filter.p.vendor=Whoop&filter.p.vendor=Armfit&filter.p.vendor=Honor&filter.p.vendor=Porodo&filter.p.vendor=Garmin&filter.p.vendor=Google&filter.p.vendor=Fitbit&filter.p.vendor=Lenovo&filter.p.vendor=Oppo&filter.p.vendor=Xiaomi&filter.p.vendor=Samsung"},
    {"category": "Wearables", "subcategory": "Smartwatches", "url": "https://dream2000.com/en/collections/smart-watch?filter.p.vendor=Xiaomi&filter.p.vendor=Oraimo&filter.p.vendor=Huawei&filter.p.vendor=Samsung&filter.p.vendor=Apple&filter.p.vendor=Infinix&filter.p.vendor=Joyroom&filter.p.vendor=Honor&filter.p.vendor=Itel&filter.p.vendor=Mibro&filter.p.vendor=Google&filter.p.vendor=Fitbit&filter.p.vendor=Titan&filter.p.vendor=OnePlus&filter.p.vendor=Motorola&filter.p.vendor=Lenovo"},
    {"category": "Wearables", "subcategory": "Virtual Reality", "url": "https://dream2000.com/en/search?sort_by=relevance&q=vr&options%5Bprefix%5D=last&filter.v.price.gte=&filter.v.price.lte=&filter.p.vendor=Cardoo&filter.p.vendor=Sony"},
    {"category": "Styli", "subcategory": "", "url": "https://dream2000.com/en/collections/smart-pen"},
    {"category": "Laptops", "subcategory": "", "url": "https://dream2000.com/en/collections/laptop?sort_by=price-ascending&filter.v.price.gte=&filter.v.price.lte="},
    {"category": "Monitors", "subcategory": "", "url": "https://dream2000.com/en/collections/monitors"},
    {"category": "TVs", "subcategory": "", "url": "https://dream2000.com/en/collections/tvs"},
]

DUBAIPHONE_TARGETS = [
    {"category": "Mobile Phones", "subcategory": "", "url": "https://www.dubaiphone.net/en/category/mobiles-all-2?brand=apple%2Cmotorola%2Chonor%2Cvivo%2Chuawei%2Cnokia%2Cxiaomi%2Citel%2Cgoogle%2Cinfinix%2Cnothing%2Csamsung%2Coppo%2Crealme%2Cnubia%2Ctecno%2Cnothing-cmf"},
    {"category": "Tablets", "subcategory": "", "url": "https://www.dubaiphone.net/en/category/tablets?brand=apple%2Chuawei%2Chonor%2Csamsung%2Clenovo%2Cxiaomi%2Cgoogle%2Cinfinix%2Cg-tab%2Crealme%2Credmi%2Ctcl"},
    {"category": "Wearables", "subcategory": "Activity Trackers", "url": "https://www.dubaiphone.net/en/category/smart-band"},
    {"category": "Wearables", "subcategory": "Smartwatches", "url": "https://www.dubaiphone.net/en/category/smart-watch-2?brand=xiaomi%2Coraimo%2Chuawei%2Csamsung%2Capple%2Cinfinix%2Cjoyroom%2Chonor%2Citel%2Cmibro%2Cgoogle%2Cfitbit%2Ctitan%2Coneplus%2Cmotorola%2Clenovo"},
    {"category": "Wearables", "subcategory": "Virtual Reality", "url": "https://www.dubaiphone.net/en/category/vr"},
    {"category": "Styli", "subcategory": "", "url": "https://www.dubaiphone.net/en/category/touch-pen"},
    {"category": "Laptops", "subcategory": "", "url": "https://www.dubaiphone.net/en/category/all-laptops?sort=price_asc"},
    {"category": "Desktops", "subcategory": "All_in_one", "url": "https://www.dubaiphone.net/en/category/desktop-pc"},
    {"category": "Monitors", "subcategory": "", "url": "https://www.dubaiphone.net/en/category/monitors"},
    {"category": "TVs", "subcategory": "", "url": "https://www.dubaiphone.net/en/category/tvs"},
]

NOON_TARGETS = [
    {"category": "Mobile Phones", "subcategory": "", "url": "https://www.noon.com/egypt-en/electronics-and-mobiles/mobiles-and-accessories/mobiles-20905/apple/google/honor/huawei/infinix/itel/motorola/nokia/nothing/nubia/oppo/realme/samsung/tecno/vivo/xiaomi/?sort%5Bby%5D=popularity&sort%5Bdir%5D=desc"},
    {"category": "Tablets", "subcategory": "", "url": "https://www.noon.com/egypt-en/electronics-and-mobiles/tablets-and-accessories/tablets/honor/apple/samsung/lenovo/huawei/xiaomi/google/infinix/g_tab/realme/redmi/tcl/?sort%5Bby%5D=popularity&sort%5Bdir%5D=desc"},
    {"category": "Wearables", "subcategory": "Activity Trackers", "url": "https://www.noon.com/egypt-en/electronics-and-mobiles/wearable-technology/fitness-trackers-and-accessories/fitness-trackers/huawei/whoop/armfit/honor/porodo/garmin/google/fitbit/lenovo/oppo/xiaomi/samsung/?sort%5Bby%5D=popularity&sort%5Bdir%5D=desc"},
    {"category": "Wearables", "subcategory": "Glasses", "url": "https://www.noon.com/egypt-en/electronics-and-mobiles/wearable-technology/smart-glasses/chamelo/meta/xiaomi/?f%5BisCarousel%5D=true&sort%5Bby%5D=price&sort%5Bdir%5D=asc"},
    {"category": "Wearables", "subcategory": "Smartwatches", "url": "https://www.noon.com/egypt-en/electronics-and-mobiles/wearable-technology/smart-watches-and-accessories/smartwatches/xiaomi/oraimo/huawei/samsung/apple/infinix/joyroom/honor/itel/mibro/google/fitbit/titan/oneplus/motorola/lenovo/?sort%5Bby%5D=popularity&sort%5Bdir%5D=desc"},
    {"category": "Wearables", "subcategory": "Virtual Reality", "url": "https://www.noon.com/egypt-en/electronics-and-mobiles/wearable-technology/virtual-reality-headsets/ray_ban/sony/cardoo/meta/vr_shinecon/vr_box/vrbox/shinelife/meta_quest/playstation/enet/startrc_games/?f%5BisCarousel%5D=true&sort%5Bby%5D=price&sort%5Bdir%5D=asc"},
    {"category": "Styli", "subcategory": "", "url": "https://www.noon.com/egypt-en/electronics-and-mobiles/tablets-and-accessories/tablet-accessories/styluses/samsung/apple/lenovo/anker/dell/microsoft/google/hp/xiaomi/honor/honor_choice/joyroom/ecosystem/aimery/vinmooog/accokids/esr/next_store/?sort%5Bby%5D=popularity&sort%5Bdir%5D=desc"},
    {"category": "Laptops", "subcategory": "", "url": "https://www.noon.com/egypt-en/electronics-and-mobiles/computers-and-accessories/computers-new/laptops/?f%5BisCarousel%5D=true&f%5Bprice%5D%5Bmax%5D=300000&f%5Bprice%5D%5Bmin%5D=10000&sort%5Bby%5D=price&sort%5Bdir%5D=asc"},
    {"category": "Desktops", "subcategory": "All_in_one", "url": "https://www.noon.com/egypt-en/electronics-and-mobiles/computers-and-accessories/computers-new/desktops/all-in-one-pcs/?f%5Bprice%5D%5Bmax%5D=98500&f%5Bprice%5D%5Bmin%5D=5000&sort%5Bby%5D=price&sort%5Bdir%5D=asc"},
    {"category": "Desktops", "subcategory": "Minis", "url": "https://www.noon.com/egypt-en/electronics-and-mobiles/computers-and-accessories/computers-new/desktops/mini-pcs/?f%5Bprice%5D%5Bmax%5D=98500&f%5Bprice%5D%5Bmin%5D=5000&sort%5Bby%5D=price&sort%5Bdir%5D=asc"},
    {"category": "Monitors", "subcategory": "", "url": "https://www.noon.com/egypt-en/eg-monitors-all-fk/asus/benq/dell/hp/lenovo/lg/magicraven/msi/philips/redragon/samsung/viewsonic/xiamoi/xiaomi/?sort%5Bby%5D=popularity&sort%5Bdir%5D=desc"},
    {"category": "TVs", "subcategory": "", "url": "https://www.noon.com/egypt-en/electronics-and-mobiles/television-and-video/televisions/armadillo/ata/beko/fresh/google/haier/hisense/hyundai/itel/jac/levon/lg/panasonic/samsung/sharp/skyline/syinix/tcl/tornado/toshiba/ultra/xiaomi/sary/?sort%5Bby%5D=price&sort%5Bdir%5D=asc"},
]

AMAZON_TARGETS = [
    {"category": "Mobile Phones", "subcategory": "", "url": "https://www.amazon.eg/s?i=electronics&rh=n%3A21832883031%2Cp_123%3A110955%257C146762%257C1500397%257C15807623%257C32374%257C329744%257C338933%257C367594%257C370584%257C380758%257C424137%257C46655%257C559198%257C568349%257C663834%257C909254&s=popularity-rank&dc&fs=true&language=en"},
    {"category": "Tablets", "subcategory": "", "url": "https://www.amazon.eg/s?i=electronics&rh=n%3A21832915031%2Cp_123%3A110955%257C1500397%257C249374%257C32374%257C338933%257C339703%257C370584%257C380758%257C391242%257C46655%257C568349%257C859430&s=popularity-rank&dc&fs=true&language=en"},
    {"category": "Wearables", "subcategory": "Activity Trackers", "url": "https://www.amazon.eg/s?i=sports&bbn=18018102031&rh=n%3A21858460031%2Cp_123%3A1500397%257C1556237%257C213215%257C222211%257C32374%257C338933%257C370584%257C391242%257C4239497%257C46655%257C545329%257C559198&s=price-asc-rank&dc&fs=true&language=en"},
    {"category": "Wearables", "subcategory": "Glasses", "url": "https://www.amazon.eg/-/en/s?i=electronics&rh=n%3A51376119031%2Cp_36%3A70000-&s=price-asc-rank&fs=true&language=en"},
    {"category": "Wearables", "subcategory": "Smartwatches", "url": "https://www.amazon.eg/s?i=electronics&rh=n%3A21832958031%2Cp_123%3A110955%257C146762%257C1500397%257C213215%257C253649%257C32374%257C338933%257C367594%257C370584%257C380758%257C391242%257C431151%257C46655%257C495606%257C895162&s=popularity-rank&dc&fs=true&language=en"},
    {"category": "Wearables", "subcategory": "Virtual Reality", "url": "https://www.amazon.eg/s?i=electronics&bbn=18018102031&rh=n%3A21833007031%2Cp_123%3A1263036%257C17700493%257C1885713%257C1949310%257C358345%257C429121%257C681134%257C6872515&s=price-asc-rank&dc&fs=true&language=en"},
    {"category": "Styli", "subcategory": "", "url": "https://www.amazon.eg/s?i=electronics&rh=n%3A21832997031%2Cp_123%3A110955%257C1146883%257C1179089%257C1423048%257C1500397%257C1941811%257C241862%257C2691751%257C308445%257C3271%257C338933%257C370584%257C39118%257C391242%257C42439%257C46655%257C495606%257C5218681%257C809994&s=price-asc-rank&dc&fs=true&language=en"},
    {"category": "Laptops", "subcategory": "", "url": "https://www.amazon.eg/s?i=electronics&rh=n%3A21832907031&s=price-asc-rank&dc=&fs=true&language=en&low-price=10000&high-price="},
    {"category": "Desktops", "subcategory": "All_in_one", "url": "https://www.amazon.eg/s?rh=n%3A21833041031%2Cp_123%3A391242&dc&language=en"},
    {"category": "Desktops", "subcategory": "Minis", "url": "https://www.amazon.eg/-/en/s?i=electronics&rh=n%3A21833042031%2Cp_123%3A1052537%257C108544%257C110955%257C1505597%257C219979%257C308445%257C4131992%257C620959&s=price-asc-rank&dc&fs=true&language=en"},
    {"category": "Monitors", "subcategory": "", "url": "https://www.amazon.eg/s?i=electronics&rh=n%3A21832909031%2Cp_123%3A111070%257C163017%257C195698%257C219979%257C226340%257C241862%257C2710095%257C308445%257C338933%257C378555%257C391242%257C46655%257C46658&s=price-asc-rank&dc&fs=true&language=en"},
    {"category": "TVs", "subcategory": "", "url": "https://www.amazon.eg/s?i=electronics&rh=n%3A21832982031%2Cp_123%3A1332676%257C2138%257C245696%257C248315%257C249374%257C254407%257C254597%257C331399%257C338933%257C339142%257C349462%257C367594%257C370584%257C378921%257C404318%257C46655%257C46658%257C501062%257C5298870%257C605363&s=price-asc-rank&dc&fs=true&language=en"},
]


def set_query_param(url: str, key: str, value: str) -> str:
    p = urlparse(url)
    params = [(k, v) for k, v in parse_qsl(p.query, keep_blank_values=True) if k != key]
    params.append((key, value))
    return urlunparse(p._replace(query=urlencode(params, doseq=True)))


def fix_url(url: str | None, base: str) -> str:
    if not url:
        return ""
    u = str(url).strip()
    if u.startswith("//"):
        return "https:" + u
    if u.startswith("/"):
        return urljoin(base, u)
    return u


def strip_html(text: Any) -> str:
    if not text:
        return ""
    s = str(text)
    if "<" in s or "&" in s:
        return clean_text(BeautifulSoup(s, "lxml").get_text(" ", strip=True))
    return clean_text(s)


def extract_json_after_key(html: str, key_name: str):
    m = re.search(rf'["\']?{re.escape(key_name)}["\']?\s*:\s*([\{{\[])', html)
    if not m:
        return None
    start, open_ch = m.start(1), m.group(1)
    close_ch = "}" if open_ch == "{" else "]"
    depth, in_str, esc = 0, False, False
    for i in range(start, min(len(html), start + 250_000)):
        c = html[i]
        if esc:
            esc = False
            continue
        if c == "\\" and in_str:
            esc = True
            continue
        if c == '"':
            in_str = not in_str
            continue
        if not in_str:
            if c == open_ch:
                depth += 1
            elif c == close_ch:
                depth -= 1
                if depth == 0:
                    try:
                        return json.loads(html[start : i + 1])
                    except Exception:
                        return None
    return None


# ==================== 1. DREAM 2000 DISCOVERY + ENRICHMENT ====================
ERP_ID_RE = re.compile(r"^\d{4,7}$")


def _d2k_parse_specs(html_text: str, body_html: str) -> tuple[dict[str, str], list[str], float | None, int | None]:
    specs: dict[str, str] = {}
    highlights: list[str] = []
    rate, num_rates = None, None

    def put_spec(k: str, v: str):
        k = clean_text(re.sub(r"^[\s•\-*▪►]+", "", k)).rstrip(":-").strip()
        v = clean_text(v)
        if not k or not v or len(k) > 65 or len(v) > 500 or k.lower() == v.lower():
            return
        if ERP_ID_RE.match(v) and not any(w in k.lower() for w in ("year", "battery", "mah", "weight", "watt", "hz", "model", "sku")):
            return
        if k.lower() not in {x.lower() for x in specs}:
            specs[k] = v

    if html_text:
        soup = BeautifulSoup(html_text, "lxml")
        main = soup.select_one("main") or soup
        for tbl in main.select("table"):
            cls = " ".join(tbl.get("class") or []).lower()
            if any(w in cls for w in ("bundle", "installment", "cart")):
                continue
            for tr in tbl.select("tr"):
                cells = tr.find_all(["th", "td"])
                if len(cells) >= 2:
                    put_spec(cells[0].get_text(" ", strip=True), cells[1].get_text(" ", strip=True))
        jdgm = soup.select_one(".jdgm-prev-badge")
        if jdgm:
            num_rates = parse_count(jdgm.get("data-number-of-reviews"))
            try:
                rv = round(float(jdgm.get("data-average-rating") or 0), 2)
                if rv > 0:
                    rate = rv
            except ValueError:
                pass

    if body_html:
        dsoup = BeautifulSoup(body_html, "lxml")
        for br in dsoup.find_all("br"):
            br.replace_with("\n")
        for el in dsoup.find_all(["li", "p"]):
            for line in el.get_text(" ", strip=False).splitlines():
                ln = clean_text(line)
                if not ln:
                    continue
                m = re.match(r"^([^:：]{2,55})[:：]\s+(.+)$", ln)
                if m and len(m.group(1).split()) <= 6:
                    put_spec(m.group(1), m.group(2))
                if el.name == "li" and 4 <= len(ln) <= 300 and ln not in highlights:
                    highlights.append(ln)
    return specs, highlights, rate, num_rates


class DiscoverySession:
    """Keep completed rows when a page fails. Stop on rate limits or a challenge."""
    def __init__(self, store, session):
        self.store = store
        self.session = session
        self.cookies = session.cookies
        self.deadline = time.monotonic() + int(os.getenv("DH_DISCOVERY_SECONDS", "14400"))
        self.stopped = False
        self.missed = 0
        self.completed = 0

    def get(self, url, **kwargs):
        if time.monotonic() >= self.deadline:
            self.stopped = True
        if self.stopped:
            return SimpleNamespace(status_code=429, text="")
        try:
            result = self.session.get(url, **kwargs)
        except (cffi_requests.RequestsError, TimeoutError) as exc:
            print(f"::warning::{self.store} page skipped: {type(exc).__name__}")
            response = getattr(exc, "response", None)
            code = getattr(response, "status_code", None)
            result = SimpleNamespace(status_code=code if code and code >= 400 else 599, text="")
        if result.status_code != 200:
            self.missed += 1
        else:
            self.completed += 1
        if result.status_code in (403, 429) or (result.status_code == 200 and
                "validatecaptcha" in (result.text or "").lower()):
            self.stopped = True
            print(f"::warning::{self.store} access restricted (HTTP {result.status_code}), stopping.")
            return SimpleNamespace(status_code=429, text="")
        return result

    def close(self):
        self.session.close()
        if os.getenv("GITHUB_STEP_SUMMARY"):
            with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as report:
                status = "partial" if self.missed or self.stopped else "no HTTP errors"
                print(f"- {self.store}: {self.completed} responses (HTTP 200), {self.missed} missed, {status}", file=report)
        if self.missed or self.stopped:
            print(f"::warning::{self.store} discovery incomplete: missed={self.missed}, stopped={self.stopped}")


def page_json(response):
    try:
        value = response.json()
        return value if isinstance(value, dict) else {}
    except ValueError:
        print("::warning::Ignoring malformed catalog response")
        return {}


def discover_and_enrich_dream2000(csv_path: Path, max_pages: int | None, max_new: int | None) -> int:
    df = pd.read_csv(csv_path, dtype={"variant_id": str, "sku": str, "parent_sku": str, "barcode": str})
    known_ids = set(df["variant_id"].dropna().astype(str))
    known = set(df["product_handle"].dropna().astype(str).str.lower())
    sess = DiscoverySession("dream2000", cffi_requests.Session(impersonate="chrome"))
    headers = {"accept": "text/html,application/xhtml+xml,*/*", "accept-language": "en-US,en;q=0.9"}

    discovered: dict[str, dict[str, str]] = {}
    try:
        for tgt in DREAM2000_TARGETS:
            if sess.stopped:
                break
            seen_cat = set()
            page = 1
            while True:
                if page > (max_pages or 200):
                    break
                url = tgt["url"] if page == 1 else set_query_param(tgt["url"], "page", str(page))
                r = sess.get(url, headers=headers, timeout=20)
                if r.status_code != 200:
                    break
                soup = BeautifulSoup(r.text, "lxml")
                root = soup.select_one("#product-grid, #ProductGridContainer, main") or soup
                page_handles = []
                for a in root.select('a[href*="/products/"]'):
                    if a.find_parent(["header", "footer", "nav"]):
                        continue
                    m = re.search(r"/products/([^/?#]+)", a.get("href", ""))
                    if m:
                        h = m.group(1).lower()
                        if h not in seen_cat:
                            seen_cat.add(h)
                            page_handles.append(h)
                            if h not in discovered:
                                discovered[h] = {"category": tgt["category"], "subcategory": tgt["subcategory"]}
                if not page_handles or not soup.select_one('a[rel="next"], a[aria-label*="Next" i]'):
                    break
                page += 1
                time.sleep(random.uniform(0.4, 0.9))

        new_items = sorted(discovered.items(), key=lambda pair: pair[0] in known)[:max_new]
        print(f"[Dream 2000] Discovered {len(discovered)} product handles (checking {len(new_items)}).")
        if not new_items:
            raise RuntimeError("No product handles found; check store access")

        new_rows = []
        for handle, meta in new_items:
            if sess.stopped:
                break
            time.sleep(random.uniform(0.35, 0.8))
            rj = sess.get(f"https://dream2000.com/en/products/{handle}.js", headers={"accept": "application/json"}, timeout=18)
            if rj.status_code in (403, 429):
                break
            if rj.status_code != 200 or not (rj.text or "").strip().startswith("{"):
                continue
            s_date, s_time = now_stamp()
            prod = page_json(rj)
            if not any(v.get("id") and str(v["id"]) not in known_ids for v in prod.get("variants") or []):
                continue
            rh = sess.get(f"https://dream2000.com/en/products/{handle}", headers=headers, timeout=20)
            html_text = rh.text if rh.status_code == 200 else ""
            base_specs, highlights, rate, num_rates = _d2k_parse_specs(html_text, prod.get("description") or "")

            brand = clean_text(prod.get("vendor") or base_specs.get("Brand") or "")
            if brand:
                base_specs = {"Brand": brand, **base_specs}
            name = clean_text(prod.get("title") or handle)
            opt_names = [clean_text(o.get("name") if isinstance(o, dict) else o) for o in (prod.get("options") or [])]
            def_img = fix_url(prod.get("featured_image") or ((prod.get("images") or [""])[0]), "https://dream2000.com")
            variants = prod.get("variants") or []
            parent_sku = next((clean_text(v.get("sku")) for v in variants if v.get("sku")), handle)

            for idx_v, v in enumerate(variants):
                vid = str(v.get("id") or "")
                if not vid or vid in known_ids:
                    continue
                known_ids.add(vid)
                orig, curr, disc, save = finalize_pricing(
                    clean_price(v.get("compare_at_price"), from_cents=True),
                    clean_price(v.get("price"), from_cents=True),
                )
                in_stock = bool(v.get("available", True))
                attrs = {}
                for i_o, val in enumerate([v.get("option1"), v.get("option2"), v.get("option3")]):
                    vc = clean_text(val)
                    if vc and vc.lower() != "default title":
                        oname = opt_names[i_o] if i_o < len(opt_names) and opt_names[i_o] else f"Option {i_o+1}"
                        attrs[oname] = vc
                v_specs = {**base_specs, **attrs}
                color = next((val for k, val in attrs.items() if "col" in k.lower()), v_specs.get("Color", ""))
                feat = v.get("featured_image")
                v_img = fix_url(feat.get("src") if isinstance(feat, dict) else feat, "https://dream2000.com") or def_img
                v_title = clean_text(v.get("title") or "")
                if v_title.lower() == "default title":
                    v_title = ""
                new_rows.append({
                    "source": "Dream 2000", "category": meta["category"], "subcategory": meta["subcategory"],
                    "product_handle": handle, "parent_sku": parent_sku, "variant_id": vid,
                    "sku": clean_text(v.get("sku")), "barcode": clean_text(v.get("barcode")),
                    "is_variant": idx_v > 0, "brand": brand, "name": name, "variant_title": v_title,
                    "color": color, "variant_attributes": json.dumps(attrs, ensure_ascii=False),
                    "link": f"https://dream2000.com/en/products/{handle}?variant={vid}", "image_link": v_img,
                    "original_price": orig, "price_after_discount": curr, "discount_percent": disc, "save": save,
                    "availability": "In Stock" if in_stock else "Out of Stock", "in_stock": in_stock,
                    "price_source": "shopify_js" if curr is not None else "unavailable", "seller": "Dream 2000",
                    "rate": rate, "number_of_rates": num_rates, "tags": "", "additional_tags": "",
                    "highlights": json.dumps(highlights, ensure_ascii=False),
                    "specifications": json.dumps(v_specs, ensure_ascii=False),
                    "scrape_date": s_date, "scrape_time": s_time,
                })

        if new_rows:
            out = pd.concat([df, pd.DataFrame(new_rows)], ignore_index=True)
            out = out.drop_duplicates(subset=["product_handle", "variant_id"], keep="first").reindex(columns=SHOP_32_COLS)
            out.to_csv(csv_path, index=False, encoding="utf-8-sig")
            print(f"[Dream 2000] Appended {len(out)-len(df)} new variant rows -> total {len(out)}.")
        return len(out) - len(df) if new_rows else 0
    finally:
        sess.close()


# ==================== 2. DUBAI PHONE DISCOVERY + ENRICHMENT ====================
def _dp_build_page_url(base_url: str, page: int, mode: str = "path") -> str:
    if page <= 1:
        return base_url
    p = urlparse(base_url)
    if mode == "path":
        clean_path = re.sub(r"/page/\d+/?$", "", p.path.rstrip("/"))
        return urlunparse(p._replace(path=f"{clean_path}/page/{page}"))
    return set_query_param(base_url, "page", str(page))


def discover_and_enrich_dubaiphone(csv_path: Path, max_pages: int | None, max_new: int | None) -> int:
    df = pd.read_csv(csv_path, dtype={"variant_id": str, "sku": str, "parent_sku": str, "barcode": str})
    known = set(df["product_handle"].dropna().astype(str).str.lower())
    sess = DiscoverySession("dubaiphone", cffi_requests.Session(impersonate="chrome"))
    sess.cookies.update({"NEXT_LOCALE": "en"})
    headers = {"accept": "text/html,application/xhtml+xml,*/*", "accept-language": "en-US,en;q=0.9", "referer": "https://www.dubaiphone.net/en"}

    discovered: dict[str, dict[str, str]] = {}
    try:
        for tgt in DUBAIPHONE_TARGETS:
            if sess.stopped:
                break
            seen_cat = set()
            page = 1
            mode = "path"
            while True:
                if page > (max_pages or 200):
                    break
                r = sess.get(_dp_build_page_url(tgt["url"], page, mode), headers=headers, timeout=22)
                if r.status_code in (403, 429):
                    break
                if r.status_code != 200:
                    break
                soup = BeautifulSoup(r.text, "lxml")
                added = 0
                for a in soup.select("a[href]"):
                    if a.find_parent(["header", "nav", "footer"]):
                        continue
                    m = re.search(r"/(?:shop|products?)/([^/?#]+)", a.get("href", ""), re.I)
                    if m:
                        h = m.group(1).lower()
                        if h not in seen_cat:
                            seen_cat.add(h)
                            added += 1
                            if h not in discovered:
                                discovered[h] = {"category": tgt["category"], "subcategory": tgt["subcategory"]}
                if added == 0:
                    if page == 2 and mode == "path":
                        mode = "query"
                        continue
                    break
                page += 1
                time.sleep(random.uniform(0.25, 0.55))

        new_items = sorted(discovered.items(), key=lambda pair: pair[0] in known)[:max_new]
        print(f"[Dubai Phone] Discovered {len(discovered)} product handles (checking {len(new_items)}).")
        if not new_items:
            raise RuntimeError("No product handles found; check store access")

        new_rows = []
        for handle, meta in new_items:
            if sess.stopped:
                break
            time.sleep(random.uniform(0.35, 0.75))
            r = sess.get(f"https://www.dubaiphone.net/en/shop/{handle}", headers=headers, timeout=22)
            if r.status_code in (403, 429):
                break
            if r.status_code != 200:
                continue
            s_date, s_time = now_stamp()
            props = _extract_dubaiphone_rsc(r.text)
            if not isinstance(props, dict) or not isinstance(props.get("product"), dict):
                continue
            prod = props["product"]
            prod_id = clean_text(prod.get("id"))
            brand = clean_text(prod.get("brand"))
            name = clean_text(prod.get("title") or handle)
            parent_sku = f"DP-{prod_id}" if prod_id else handle

            base_specs: dict[str, str] = {"Brand": brand} if brand else {}
            highlights: list[str] = []
            tabs = props.get("productTabsData") or {}
            if isinstance(tabs, dict):
                add_info = tabs.get("additionalInfo") or {}
                for sp in (add_info.get("specifications") or []) if isinstance(add_info, dict) else []:
                    if isinstance(sp, dict):
                        k = clean_text(sp.get("label") or sp.get("name"))
                        v = strip_html(sp.get("value"))
                        if k and v:
                            base_specs["Available Colors" if k.lower() == "colors" else k] = v
                desc = tabs.get("description") or {}
                if isinstance(desc, dict) and isinstance(desc.get("header"), dict):
                    hd = strip_html(desc["header"].get("description"))
                    if hd:
                        highlights.append(hd[:300])

            imgs = prod.get("images") or []
            def_img = fix_url((imgs[0].get("url") if isinstance(imgs[0], dict) else imgs[0]) if imgs else "", "https://www.dubaiphone.net")
            vr = props.get("variantResolution")

            if isinstance(vr, dict) and isinstance(vr.get("variantIdMap"), dict) and vr["variantIdMap"]:
                part_meta = {str(v["id"]): clean_text(v.get("name")) for v in (prod.get("variants") or []) + (props.get("colorVariations") or []) if isinstance(v, dict) and v.get("id")}
                part_type = vr.get("partTypeMap") or {}
                img_map, price_map, stock_map, qty_map = vr.get("variantImagesMap") or {}, vr.get("variantPriceMap") or {}, vr.get("variantStockMap") or {}, vr.get("variantQtyMap") or {}

                for idx_v, (ck, raw_vid) in enumerate(vr["variantIdMap"].items()):
                    vid = str(raw_vid) if raw_vid is not None else ck
                    orig, curr, disc, save = _dp_parse_price(price_map.get(ck))
                    avail, in_stock = _dp_parse_stock(stock_map.get(ck), qty_map.get(ck), prod.get("inStock"))
                    attrs, color = {}, ""
                    for p_uid in ck.split("."):
                        pname = part_meta.get(p_uid, "")
                        ptype = clean_text(part_type.get(p_uid) or ("Color" if "color" in p_uid.lower() else "Option"))
                        if pname:
                            if "col" in ptype.lower():
                                attrs["Color"] = pname
                                color = pname
                            else:
                                attrs[ptype.replace("_", " ").title()] = pname
                    v_imgs = img_map.get(ck)
                    v_img = fix_url((v_imgs[0].get("url") if isinstance(v_imgs[0], dict) else v_imgs[0]) if isinstance(v_imgs, list) and v_imgs else "", "https://www.dubaiphone.net") or def_img
                    new_rows.append({
                        "source": "Dubai Phone", "category": meta["category"], "subcategory": meta["subcategory"],
                        "product_handle": handle, "parent_sku": parent_sku, "variant_id": vid,
                        "sku": f"DP-{prod_id}-{vid}" if prod_id else vid, "barcode": "", "is_variant": idx_v > 0,
                        "brand": brand, "name": name, "variant_title": " / ".join(attrs.values()), "color": color,
                        "variant_attributes": json.dumps(attrs, ensure_ascii=False),
                        "link": f"https://www.dubaiphone.net/en/shop/{handle}?variant={vid}", "image_link": v_img,
                        "original_price": orig, "price_after_discount": curr, "discount_percent": disc, "save": save,
                        "availability": avail, "in_stock": in_stock,
                        "price_source": "rsc_props" if curr is not None else "unavailable", "seller": "Dubai Phone",
                        "rate": "verified by dubai phone", "number_of_rates": None, "tags": "", "additional_tags": "",
                        "highlights": json.dumps(highlights, ensure_ascii=False),
                        "specifications": json.dumps({**base_specs, **attrs}, ensure_ascii=False),
                        "scrape_date": s_date, "scrape_time": s_time,
                    })
            else:
                orig, curr, disc, save = _dp_parse_price(prod.get("price"))
                avail, in_stock = _dp_parse_stock(prod.get("inStock"), prod.get("maxQty"), prod.get("inStock"))
                color = base_specs.get("Color", "")
                new_rows.append({
                    "source": "Dubai Phone", "category": meta["category"], "subcategory": meta["subcategory"],
                    "product_handle": handle, "parent_sku": parent_sku, "variant_id": prod_id or handle,
                    "sku": parent_sku, "barcode": "", "is_variant": False, "brand": brand, "name": name,
                    "variant_title": color, "color": color, "variant_attributes": json.dumps({"Color": color} if color else {}, ensure_ascii=False),
                    "link": f"https://www.dubaiphone.net/en/shop/{handle}", "image_link": def_img,
                    "original_price": orig, "price_after_discount": curr, "discount_percent": disc, "save": save,
                    "availability": avail, "in_stock": in_stock,
                    "price_source": "rsc_props" if curr is not None else "unavailable", "seller": "Dubai Phone",
                    "rate": "verified by dubai phone", "number_of_rates": None, "tags": "", "additional_tags": "",
                    "highlights": json.dumps(highlights, ensure_ascii=False),
                    "specifications": json.dumps(base_specs, ensure_ascii=False),
                    "scrape_date": s_date, "scrape_time": s_time,
                })

        if new_rows:
            out = pd.concat([df, pd.DataFrame(new_rows)], ignore_index=True)
            out = out.drop_duplicates(subset=["product_handle", "variant_id"], keep="first").reindex(columns=SHOP_32_COLS)
            out.to_csv(csv_path, index=False, encoding="utf-8-sig")
            print(f"[Dubai Phone] Appended {len(out)-len(df)} new variant rows -> total {len(out)}.")
        return len(out) - len(df) if new_rows else 0
    finally:
        sess.close()


# ==================== 3. NOON DISCOVERY + ENRICHMENT ====================
def discover_and_enrich_noon(csv_path: Path, max_pages: int | None, max_new: int | None) -> int:
    df = pd.read_csv(csv_path, dtype={"sku": str, "parent_sku": str})
    known = set(df["sku"].dropna().astype(str).str.upper())
    hints_path = csv_path.parent / "noon.hints"
    state = json.loads(hints_path.read_text()) if hints_path.exists() else {}
    if state.get("resume_at", 0) > time.time():
        raise RuntimeError("Noon Retry-After is still active")
    sess = DiscoverySession("noon", cffi_requests.Session(impersonate="firefox"))
    headers = {
        "accept": "application/json, text/plain, */*", "accept-language": "en-US,en;q=0.9",
        "x-locale": "en-eg", "x-platform": "web", "x-cms": "v2",
        "referer": "https://www.noon.com/egypt-en/", "origin": "https://www.noon.com",
    }

    discovered: dict[str, dict[str, str]] = {}
    blocks = 0
    try:
        for tgt in NOON_TARGETS:
            if sess.stopped:
                break
            if blocks >= 10:
                print("[Noon] Discovery circuit breaker hit (blocked by WAF).")
                break
            p = urlparse(tgt["url"])
            rel_path = p.path.lstrip("/")
            if rel_path.lower().startswith("egypt-en/"):
                rel_path = rel_path[len("egypt-en/") :]
            page = 1
            while True:
                if page > (max_pages or 200):
                    break
                api_url = set_query_param(f"https://www.noon.com/_svc/catalog/api/v3/u/{rel_path}?{p.query}", "page", str(page))
                r = sess.get(api_url, headers=headers, timeout=18)
                if r.status_code in (403, 429):
                    blocks += 1
                    break
                if r.status_code != 200:
                    break
                blocks = 0
                payload = page_json(r)
                hits = payload.get("hits") or []
                if not hits:
                    break
                for h in hits:
                    if h.get("is_sponsored"):
                        continue
                    sku = re.sub(r"-\d+$", "", str(h.get("sku") or "").strip()).upper()
                    slug = str(h.get("url") or "").strip("/")
                    if sku and sku not in discovered:
                        discovered[sku] = {
                            "category": tgt["category"],
                            "subcategory": tgt["subcategory"],
                            "link": f"https://www.noon.com/egypt-en/{slug}/{sku}/p/" if slug else f"https://www.noon.com/egypt-en/{sku}/p/",
                        }
                nb_pages = payload.get("nbPages") or page
                if page >= nb_pages:
                    break
                page += 1
                time.sleep(random.uniform(0.4, 0.85))

        parents = dict(zip(df.sku, df.parent_sku.fillna(df.sku)))
        index = {str(row.sku).upper():row for row in df.itertuples()}
        hint_ids = set()
        for sku, (parent, seen) in state.get("siblings", {}).items():
            if sku in known or parent not in index or not re.fullmatch(r"[A-Z0-9]{5,48}", sku):
                continue
            if time.time() - seen > 14*86400:
                continue
            anchor = index[parent]
            parents[sku] = parents.get(parent, parent)
            hint_ids.add(sku)
            discovered.setdefault(sku, {"category":anchor.category, "subcategory":clean_text(anchor.subcategory),
                                       "link":f"https://www.noon.com/egypt-en/{sku}/p/"})
        seed_items = sorted(discovered.items(), key=lambda pair: (pair[0] in known, pair[0] not in hint_ids))[:max_new]
        print(f"[Noon] Discovered {len(discovered)} listed SKUs (checking {len(seed_items)} + unseen variants).")
        if not seed_items or sess.stopped:
            raise RuntimeError("No accessible catalog items; check store access")

        queue = deque((sku, meta, parents.get(sku, sku), sku in hint_ids) for sku, meta in seed_items)
        seen_enrich = set(known) | {sku for sku, _ in seed_items}
        new_rows = []

        while queue and not sess.stopped and blocks < 15:
            sku, meta, parent_sku, is_var = queue.popleft()
            time.sleep(random.uniform(0.35, 0.8))
            api_path = _noon_api_path(meta.get("link", ""), sku)
            r = sess.get(f"https://www.noon.com/_svc/catalog/api/v3/u/{api_path}", headers=headers, timeout=15)
            if r.status_code in (403, 429):
                blocks += 1
                continue
            if r.status_code != 200:
                continue
            s_date, s_time = now_stamp()
            prod = page_json(r).get("product")
            if not isinstance(prod, dict):
                continue

            brand = clean_text(prod.get("brand") or prod.get("brand_name"))
            name = clean_text(prod.get("product_title") or prod.get("title"))
            variants = prod.get("variants") or []
            mv = next((v for v in variants if isinstance(v, dict) and re.sub(r"-\d+$", "", str(v.get("sku", ""))).upper() == sku), None)
            exact = re.sub(r"-\d+$", "", str(prod.get("sku") or "").strip()).upper() == sku
            if not name or (not exact and mv is None):
                continue
            offers = (mv.get("offers") if mv else prod.get("offers")) or []
            first = next((o for o in offers if isinstance(o, dict) and o.get("offer_code") == prod.get("offer_code")), offers[0] if offers else None)

            raw_p = clean_price(first.get("price")) if isinstance(first, dict) else clean_price((mv or prod).get("price"))
            raw_s = clean_price(first.get("sale_price")) if isinstance(first, dict) else clean_price((mv or prod).get("sale_price"))
            curr = raw_s if raw_s is not None else raw_p
            orig = raw_p if (raw_p is not None and curr is not None and raw_p >= curr) else curr
            orig, curr, disc, save = finalize_pricing(orig, curr)

            seller = clean_text(first.get("store_name") or first.get("seller_name")) if isinstance(first, dict) else ""
            qty = first.get("stock") if isinstance(first, dict) else None
            avail = "Out of Stock" if (isinstance(first, dict) and not first.get("is_buyable", True)) else (
                f"Only {int(qty)} left in stock" if isinstance(qty, (int, float)) and 0 < qty <= 10 else "In Stock"
            )
            specs = {"Brand": brand} if brand else {}
            for s in prod.get("specifications") or []:
                if isinstance(s, dict) and s.get("name") and s.get("value"):
                    specs[clean_text(s["name"])] = clean_text(s["value"])
            highlights = [strip_html(b.get("text") if isinstance(b, dict) else b) for b in (prod.get("feature_bullets") or [])]
            highlights = [h for h in highlights if h]

            selected_attrs = {}
            for grp in prod.get("groups") or []:
                if not isinstance(grp, dict):
                    continue
                gname = clean_text(grp.get("name") or grp.get("code"))
                for opt in grp.get("options") or []:
                    if not isinstance(opt, dict):
                        continue
                    osku = re.sub(r"-\d+$", "", str(opt.get("sku") or "").strip()).upper()
                    if osku == sku and gname and opt.get("name"):
                        selected_attrs[gname] = clean_text(opt["name"])
                    elif osku and osku not in seen_enrich:
                        seen_enrich.add(osku)
                        oslug = str(opt.get("url") or "").strip("/")
                        queue.append((osku, {**meta, "link": f"https://www.noon.com/egypt-en/{oslug}/{osku}/p/"}, parent_sku, True))

            color = next((v for k, v in selected_attrs.items() if "col" in k.lower()), specs.get("Color", ""))
            img_urls = prod.get("image_urls") or []
            img_keys = prod.get("image_keys") or []
            img = img_urls[0] if img_urls else (f"https://f.nooncdn.com/p/{img_keys[0]}.jpg?width=800" if img_keys else "")
            rev = prod.get("product_rating") or {}
            rate = round(float(rev["value"]), 2) if isinstance(rev, dict) and rev.get("value") else None
            num_rates = parse_count(rev.get("count")) if isinstance(rev, dict) else None

            if sku in known:
                continue
            new_rows.append({
                "source": "Noon", "category": meta["category"], "subcategory": meta["subcategory"],
                "parent_sku": parent_sku, "sku": sku, "is_variant": is_var, "brand": brand, "name": name,
                "color": color, "variant_style": "", "variant_size": "",
                "variant_attributes": json.dumps(selected_attrs, ensure_ascii=False),
                "link": meta["link"], "image_link": img, "original_price": orig, "price_after_discount": curr,
                "discount_percent": disc, "save": save, "availability": avail,
                "price_source": "api_v3" if curr is not None else "unavailable", "seller": seller,
                "rate": rate, "number_of_rates": num_rates, "tags": "", "additional_tags": "",
                "highlights": json.dumps(highlights, ensure_ascii=False),
                "specifications": json.dumps(specs, ensure_ascii=False),
                "scrape_date": s_date, "scrape_time": s_time,
            })

        if new_rows:
            out = pd.concat([df, pd.DataFrame(new_rows)], ignore_index=True)
            out = out.drop_duplicates(subset=["sku"], keep="first").reindex(columns=NOON_29_COLS)
            out.to_csv(csv_path, index=False, encoding="utf-8-sig")
            print(f"[Noon] Appended {len(out)-len(df)} new SKU rows -> total {len(out)}.")
        return len(out) - len(df) if new_rows else 0
    finally:
        sess.close()


# ==================== 4. AMAZON DISCOVERY + ENRICHMENT ====================
def _amz_parse_kv_table(table) -> dict[str, str]:
    data = {}
    for tr in table.select("tr"):
        th, td = tr.find("th"), tr.find("td")
        if th and td:
            k, v = clean_text(th.get_text(" ", strip=True)), clean_text(td.get_text(" ", strip=True))
            if k and v:
                data[k] = v
    return data


def discover_and_enrich_amazon(csv_path: Path, max_pages: int | None, max_new: int | None) -> int:
    df = pd.read_csv(csv_path, dtype={"asin": str, "parent_asin": str})
    known = set(df["asin"].dropna().astype(str).str.upper())
    sess = DiscoverySession("amazon", cffi_requests.Session(impersonate="chrome"))
    headers = {"accept": "text/html,application/xhtml+xml,*/*", "accept-language": "en-US,en;q=0.9", "referer": "https://www.amazon.eg/-/en/"}

    discovered: dict[str, dict[str, str]] = {}
    blocks = 0
    try:
        try:
            sess.get("https://www.amazon.eg/-/en/", headers=headers, timeout=15)
        except Exception:
            pass

        for tgt in AMAZON_TARGETS:
            if sess.stopped:
                break
            if blocks >= 8:
                print("[Amazon] Discovery circuit breaker hit (throttled).")
                break
            next_url = tgt["url"]
            page = 1
            while next_url:
                if page > (max_pages or 200):
                    break
                r = sess.get(next_url, headers=headers, timeout=20)
                if r.status_code != 200 or "validatecaptcha" in (r.text or "").lower():
                    blocks += 1
                    break
                blocks = 0
                soup = BeautifulSoup(r.text, "lxml")
                for card in soup.select('div[data-component-type="s-search-result"][data-asin]'):
                    if card.select_one(".puis-sponsored-label-text, .s-sponsored-label-info-icon"):
                        continue
                    asin = (card.get("data-asin") or "").strip().upper()
                    if re.fullmatch(r"[A-Z0-9]{10}", asin) and asin not in discovered:
                        discovered[asin] = {"category": tgt["category"], "subcategory": tgt["subcategory"]}
                nxt = soup.select_one("a.s-pagination-next:not(.s-pagination-disabled)")
                next_url = urljoin("https://www.amazon.eg", nxt["href"]) if (nxt and nxt.get("href")) else None
                if next_url and urlparse(next_url).hostname != "www.amazon.eg":
                    next_url = None
                page += 1
                time.sleep(random.uniform(1.0, 2.0))

        seed_items = sorted(discovered.items(), key=lambda pair: pair[0] in known)[:max_new]
        print(f"[Amazon] Discovered {len(discovered)} listed ASINs (checking {len(seed_items)} + unseen variants).")
        if not seed_items or sess.stopped:
            raise RuntimeError("No accessible catalog items; check store access")

        parents = dict(zip(df.asin, df.parent_asin.fillna(df.asin)))
        queue = deque((asin, meta, parents.get(asin, asin), False) for asin, meta in seed_items)
        seen_enrich = set(known) | {a for a, _ in seed_items}
        new_rows = []

        while queue and not sess.stopped and blocks < 12:
            asin, meta, parent_asin, is_var = queue.popleft()
            time.sleep(random.uniform(1.0, 2.0))
            r = sess.get(f"https://www.amazon.eg/-/en/dp/{asin}?th=1&psc=1", headers=headers, timeout=20)
            if r.status_code != 200 or _amazon_is_blocked(r.text):
                blocks += 1
                continue
            blocks = 0
            html = r.text
            soup = BeautifulSoup(html, "lxml")
            s_date, s_time = now_stamp()
            selected = soup.select_one("input#ASIN, input[name=ASIN]")
            if selected is None or str(selected.get("value", "")).strip().upper() != asin:
                continue
            title_el = soup.select_one("#productTitle")
            if not title_el:
                continue
            name = clean_text(title_el.get_text(" ", strip=True))

            # Price (Buy Box -> Conditional AOD AJAX)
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

            if curr is None and (
                soup.select_one("#buybox-see-all-buying-choices, span[data-action='show-all-offers-display'], #aod-ingress-link")
                or "see all buying options" in html.lower()
            ):
                ar = sess.get(
                    f"https://www.amazon.eg/-/en/gp/product/ajax/ref=dp_aod_NEW_mbc?asin={asin}&pc=dp&experienceId=aodAjaxMain",
                    headers={**headers, "x-requested-with": "XMLHttpRequest"},
                    timeout=15,
                )
                if ar.status_code == 200 and ("aod-offer" in ar.text or "aod-price" in ar.text):
                    offers = _amazon_parse_aod(ar.text)
                    if offers:
                        best = min([o for o in offers if o["is_new"]] or offers, key=lambda x: x["price"])
                        curr, seller = best["price"], best["seller"] or seller
                        avail = f"Available via Buying Options ({best['condition']}, {len(offers)} options)"
                        source = "buying_options_drawer"

            if curr is not None and curr < MIN_FLOOR_EGP.get(meta["category"], 0.0):
                curr, orig, source, avail = None, None, "unavailable", "Currently unavailable"
            orig, curr, disc, save = finalize_pricing(orig, curr)
            if curr is None and not avail:
                avail = "Currently unavailable"

            # Specs
            item_d, add_d, other_s = {}, {}, {}
            root = soup.select_one("#prodDetails, #productDetails_feature_div")
            if root:
                for exp in root.select(".a-expander-container"):
                    prompt = exp.select_one(".a-expander-prompt, a.a-expander-header")
                    tbl = exp.select_one("table")
                    if not prompt or not tbl:
                        continue
                    kv = _amz_parse_kv_table(tbl)
                    sec = clean_text(prompt.get_text(" ", strip=True)).lower()
                    if "item details" in sec:
                        item_d.update(kv)
                    elif "additional details" in sec:
                        add_d.update(kv)
                    elif kv:
                        other_s[clean_text(prompt.get_text(" ", strip=True))] = kv
            ov_tbl = soup.select_one("#productOverview_feature_div table")
            if ov_tbl:
                ov_kv = _amz_parse_kv_table(ov_tbl)
                if ov_kv:
                    other_s["Product Overview"] = ov_kv

            # Expand siblings even when the parent was previously collected.
            if "dimensionValuesDisplayData" in html:
                dim_map = extract_json_after_key(html, "dimensionValuesDisplayData") or {}
                if isinstance(dim_map, dict):
                    for v_asin in dim_map.keys():
                        va = str(v_asin).upper()
                        if re.fullmatch(r"[A-Z0-9]{10}", va) and va not in seen_enrich:
                            seen_enrich.add(va)
                            queue.append((va, meta, parent_asin, True))

            img_el = soup.select_one("#landingImage, #imgBlkFront")
            img_link = (img_el.get("data-old-hires") or img_el.get("src") or "").strip() if img_el else ""
            rate_el = soup.select_one("#acrPopover .a-size-base.a-color-base, #acrPopover span.a-icon-alt")
            mr = re.search(r"(\d+(?:\.\d+)?)", rate_el.get_text(strip=True)) if rate_el else None
            rate = float(mr.group(1)) if mr else None
            rev_el = soup.select_one("#acrCustomerReviewText")
            num_rates = parse_count(rev_el.get_text(strip=True)) if rev_el else None
            color = add_d.get("Color") or add_d.get("Colour") or item_d.get("Color") or ""

            if asin in known:
                continue
            new_rows.append({
                "source": "Amazon", "category": meta["category"], "subcategory": meta["subcategory"],
                "parent_asin": parent_asin, "asin": asin, "is_variant": is_var, "name": name,
                "color": color, "variant_style": "", "variant_size": "", "variant_attributes": "{}",
                "link": f"https://www.amazon.eg/-/en/dp/{asin}", "image_link": img_link,
                "original_price": orig, "price_after_discount": curr, "discount_percent": disc,
                "save": save, "availability": avail, "price_source": source, "seller": seller,
                "rate": rate, "number_of_rates": num_rates, "tags": "", "additional_tags": "",
                "item_details": json.dumps(item_d, ensure_ascii=False),
                "additional_details": json.dumps(add_d, ensure_ascii=False),
                "other_specs": json.dumps(other_s, ensure_ascii=False),
                "scrape_date": s_date, "scrape_time": s_time,
            })

        if new_rows:
            out = pd.concat([df, pd.DataFrame(new_rows)], ignore_index=True)
            out = out.drop_duplicates(subset=["asin"], keep="first").reindex(columns=AMAZON_29_COLS)
            out.to_csv(csv_path, index=False, encoding="utf-8-sig")
            print(f"[Amazon] Appended {len(out)-len(df)} new ASIN rows -> total {len(out)}.")
        return len(out) - len(df) if new_rows else 0
    finally:
        sess.close()


# ==================== CLI ORCHESTRATOR ====================
STORE_RUNNERS = {
    "dream2000": ("dream2000_enriched_products.csv", discover_and_enrich_dream2000),
    "dubaiphone": ("dubaiphone_eg_enriched_products.csv", discover_and_enrich_dubaiphone),
    "noon": ("noon_eg_enriched_products.csv", discover_and_enrich_noon),
    "amazon": ("amazon_eg_enriched_products.csv", discover_and_enrich_amazon),
}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", type=Path, default=REPO_ROOT / "work" / "weekly_run")
    parser.add_argument("--stores", default="all", help="all or comma-separated: dream2000,dubaiphone,noon,amazon")
    parser.add_argument("--max-pages", type=int, default=None, help="Optional page cap per category for testing")
    parser.add_argument("--max-new", type=int, default=None, help="Optional cap on new products enriched per store")
    parser.add_argument("--sync-databricks", action="store_true", help="Download Bronze first, then rebuild Silver/Gold & export JSON")
    args = parser.parse_args()

    args.data_dir.mkdir(parents=True, exist_ok=True)
    stores = list(STORE_RUNNERS.keys()) if args.stores.lower() == "all" else [
        s.strip().lower() for s in args.stores.split(",") if s.strip().lower() in STORE_RUNNERS
    ]

    sync_mod = None
    if args.sync_databricks:
        import sync_pipeline as sync_mod  # noqa: E402
        for st, (fname, vpath) in sync_mod.BRONZE_VOLUME_MAP.items():
            sync_mod.download_from_volume(vpath, args.data_dir / fname)

    added_summary: dict[str, int] = {}
    for st in stores:
        fname, fn = STORE_RUNNERS[st]
        fpath = args.data_dir / fname
        if not fpath.exists():
            print(f"[SKIP] {fpath} not found.")
            continue
        added_summary[st] = fn(fpath, max_pages=args.max_pages, max_new=args.max_new)

    total_added = sum(added_summary.values())
    print(f"\n=== WEEKLY DISCOVERY SUMMARY ===\n{json.dumps(added_summary, indent=2)}")

    if args.sync_databricks and total_added > 0 and sync_mod is not None:
        tx_ipynb = sync_mod.find_single(REPO_ROOT / "transformation", "*transformation*.ipynb")
        prod_ipynb = sync_mod.find_single(REPO_ROOT / "transformation", "*products*.ipynb")
        sync_mod.exec_python_notebook(tx_ipynb, args.data_dir)
        sync_mod.exec_python_notebook(prod_ipynb, args.data_dir)

        for st, cnt in added_summary.items():
            if cnt > 0:
                fname, vpath = sync_mod.BRONZE_VOLUME_MAP[st]
                sync_mod.upload_to_volume(args.data_dir / fname, vpath)

        landing_dir = args.data_dir / "transformed_tables_v2"
        for csv_f in sorted(landing_dir.glob("*.csv")):
            sync_mod.upload_to_volume(csv_f, f"/Volumes/dealhunter/bronze/landing/{csv_f.name}")

        silver_ipynb = sync_mod.find_single(REPO_ROOT / "silver_database", "*.ipynb")
        gold_sql = sync_mod.find_single(REPO_ROOT / "gold_layer", "*.sql")
        sync_mod.run_databricks_sql_notebook(silver_ipynb, schema="silver")
        sync_mod.run_databricks_sql_file(gold_sql, schema="gold")

        from gold_layer.export_gold_to_json import export_all
        export_all()
        print("Weekly discovery sync complete! Fresh Gold JSON exported.")
    elif args.sync_databricks:
        print("No new products found across stores; skipping Databricks rebuild.")


if __name__ == "__main__":
    main()