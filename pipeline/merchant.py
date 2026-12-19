"""Optional merchant CSV files, matched only to known store variant identifiers."""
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
    changed = 0
    for row in rows:
        key = row[KEYS[store]].strip()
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
