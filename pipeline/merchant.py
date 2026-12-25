"""Optional merchant CSV files, validated against exact store variant identifiers."""
from collections import Counter
import csv
import math
from datetime import datetime, timedelta, timezone

KEYS = {"amazon": "asin", "noon": "sku", "dream2000": "variant_id", "dubaiphone": "variant_id"}


def apply_feed(path, store, feed, now):
    prices = {}
    with feed.open(encoding="utf-8-sig", newline="") as src:
        for row in csv.DictReader(src):
            key = row["id"].strip()
            stamp = datetime.fromisoformat(row["checked_at"].replace("Z", "+00:00"))
            price, original = float(row["price"]), float(row["original_price"] or row["price"])
            if not key or key in prices or row["currency"] != "EGP":
                raise ValueError("Invalid feed key or currency")
            if not stamp.tzinfo or not (0 < price <= original and math.isfinite(original)):
                raise ValueError("Invalid merchant price or time")
            if now - timedelta(hours=24) < stamp <= now:
                prices[key] = price, original, stamp.astimezone(timezone.utc)
    with path.open(encoding="utf-8-sig", newline="") as src:
        csv.field_size_limit(16_000_000)
        reader = csv.DictReader(src)
        columns = reader.fieldnames
        rows = list(reader)
    ids = Counter(row[KEYS[store]].strip() for row in rows)
    skus = Counter((r.get("sku") or "").strip() for r in rows) if store == "dubaiphone" else Counter()
    if any(ids[k] > 1 or skus[k] > 1 for k in prices):
        raise ValueError("Ambiguous variant ID. Supply the unique store SKU.")
    changed = 0
    for row in rows:
        key = row[KEYS[store]].strip()
        # Some Dubai Phone product IDs also occur as variant IDs on other products.
        sku = (row.get("sku") or "").strip() if store == "dubaiphone" else ""
        if sku and sku in prices:
            if key in prices and key != sku:
                raise ValueError("Two feed records for the same variant")
            key = sku
        if key not in prices:
            continue
        price, original, stamp = prices[key]
        date, hour = stamp.strftime("%Y-%m-%d"), stamp.strftime("%H:%M:%S")
        if (row["scrape_date"], row["scrape_time"]) >= (date, hour):
            continue
        row.update(price_after_discount=price, original_price=original,
                   save=round(original-price, 2), discount_percent=round(100*(original-price)/original, 2),
                   scrape_date=date, scrape_time=hour)
        if "price_source" in row:
            row["price_source"] = "merchant"
        changed += 1
    if changed:
        tmp = path.with_suffix(".merchant.csv")
        with tmp.open("w", encoding="utf-8-sig", newline="") as out:
            writer = csv.DictWriter(out, fieldnames=columns)
            writer.writeheader()
            writer.writerows(rows)
        tmp.replace(path)
    return changed


def append_catalog(path, store, feed, now):
    """Import previously unseen variants from a trusted native-schema catalog."""
    from urllib.parse import urlparse
    from decimal import Decimal, InvalidOperation
    code = "sku" if store == "dubaiphone" else KEYS[store]
    host = {"amazon":"www.amazon.eg", "noon":"www.noon.com",
            "dubaiphone":"www.dubaiphone.net", "dream2000":"dream2000.com"}[store]
    csv.field_size_limit(16_000_000)
    with path.open(encoding="utf-8-sig", newline="") as src:
        reader = csv.DictReader(src)
        fields = reader.fieldnames
        rows = list(reader)
    known = {r[code].strip().upper() for r in rows}
    slots = {(r["product_handle"],r["variant_id"]) for r in rows} if "product_handle" in fields else set()
    added = []
    with feed.open(encoding="utf-8-sig", newline="") as src:
        reader = csv.DictReader(src)
        if reader.fieldnames != fields + ["currency"]:
            raise ValueError("Unexpected merchant catalog header")
        for row in reader:
            if None in row or None in row.values():
                raise ValueError("Incomplete catalog row")
            key = row[code].strip().upper()
            if key in known:
                continue
            link = urlparse(row["link"])
            if (not key or not row["name"].strip() or row["source"] != rows[0]["source"]
                    or row.pop("currency") != "EGP" or link.scheme != "https" or link.netloc != host
                    or row["category"] not in {"Mobile Phones","Wearables","Laptops","Monitors","TVs","Tablets","Desktops","Styli"}):
                raise ValueError("Unexpected merchant metadata")
            if "product_handle" in fields:
                pair = row["product_handle"],row["variant_id"]
                if not all(pair) or pair in slots:
                    raise ValueError("Missing or conflicting store identifiers")
                slots.add(pair)
            stamp = datetime.strptime(row["scrape_date"]+" "+row["scrape_time"],"%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc)
            if not now-timedelta(hours=24) < stamp <= now:
                continue
            try:
                price = Decimal(row["price_after_discount"])
                original = Decimal(row["original_price"] or row["price_after_discount"])
                if not price.is_finite() or not original.is_finite() or not 0 < price <= original:
                    raise ValueError("Invalid catalog price")
            except InvalidOperation as exc:
                raise ValueError("Invalid catalog price") from exc
            row.update(price_source="merchant", original_price=str(original), save=str(original-price),
                       discount_percent=str(round(100*(original-price)/original,2)))
            added.append(row)
            known.add(key)
    if added:
        tmp = path.with_suffix(".catalog.csv")
        with tmp.open("w", encoding="utf-8-sig", newline="") as dest:
            writer = csv.DictWriter(dest, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows + added)
        tmp.replace(path)
    return len(added)
