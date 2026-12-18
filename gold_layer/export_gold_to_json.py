"""
Export Deal Hunter Gold Delta tables from Databricks SQL Warehouse
into split, minified static JSON files for the website frontend.

Required environment variables:
  DATABRICKS_HOST          e.g. https://dbc-xxxxxxxx-xxxx.cloud.databricks.com
  DATABRICKS_TOKEN         Personal Access Token (dapi...)
  DATABRICKS_WAREHOUSE_ID  2X-Small Serverless Starter Warehouse ID
Optional:
  OUTPUT_DIR               Defaults to ./public/data
"""

from __future__ import annotations

import json
import os
import time
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests

HOST = os.environ.get("DATABRICKS_HOST", "").rstrip("/")
TOKEN = os.environ.get("DATABRICKS_TOKEN", "")
WAREHOUSE_ID = os.environ.get("DATABRICKS_WAREHOUSE_ID", "")
OUTPUT_DIR = Path(os.environ.get("OUTPUT_DIR", "website/public/data"))

HEADERS = {
    "Authorization": f"Bearer {TOKEN}",
    "Content-Type": "application/json",
}

NUMERIC_INT_TYPES = {"INT", "LONG", "SHORT", "BYTE"}
NUMERIC_FLOAT_TYPES = {"DOUBLE", "FLOAT", "DECIMAL"}
JSON_STRING_COLUMNS = {"specs_json", "offers_json"}


def cast_value(val: Any, col_name: str, type_name: str) -> Any:
    if val is None:
        return None
    if col_name in JSON_STRING_COLUMNS and isinstance(val, str):
        try:
            return json.loads(val)
        except json.JSONDecodeError:
            return {} if col_name == "specs_json" else []
    if type_name in NUMERIC_INT_TYPES:
        return int(val)
    if type_name in NUMERIC_FLOAT_TYPES:
        return float(val)
    if type_name == "BOOLEAN":
        return val if isinstance(val, bool) else str(val).lower() == "true"
    if type_name == "ARRAY" and isinstance(val, str):
        try:
            return json.loads(val)
        except json.JSONDecodeError:
            return val
    return val


def run_query(sql: str) -> list[dict[str, Any]]:
    """Execute SQL on the Databricks SQL Warehouse and return typed dict rows."""
    payload = {
        "warehouse_id": WAREHOUSE_ID,
        "catalog": "dealhunter",
        "schema": "gold",
        "statement": sql,
        "format": "JSON_ARRAY",
        "disposition": "INLINE",
        "wait_timeout": "50s",
        "on_wait_timeout": "CONTINUE",
    }
    resp = requests.post(
        f"{HOST}/api/2.0/sql/statements",
        headers=HEADERS,
        json=payload,
        timeout=65,
    )
    resp.raise_for_status()
    data = resp.json()
    statement_id = data["statement_id"]

    # Poll until warehouse wakes up and finishes execution
    while data["status"]["state"] in {"PENDING", "RUNNING"}:
        time.sleep(2)
        poll = requests.get(
            f"{HOST}/api/2.0/sql/statements/{statement_id}",
            headers=HEADERS,
            timeout=30,
        )
        poll.raise_for_status()
        data = poll.json()

    if data["status"]["state"] != "SUCCEEDED":
        err = data["status"].get("error", {})
        raise RuntimeError(f"SQL failed ({data['status']['state']}): {err}")

    columns = [
        (col["name"], col["type_name"])
        for col in data.get("manifest", {}).get("schema", {}).get("columns", [])
    ]

    rows: list[dict[str, Any]] = []
    result = data.get("result", {})

    def append_chunk(chunk: dict[str, Any]) -> None:
        for raw_row in chunk.get("data_array", []):
            row_dict = {}
            for (col_name, type_name), raw_val in zip(columns, raw_row):
                out_key = col_name.replace("_json", "") if col_name in JSON_STRING_COLUMNS else col_name
                row_dict[out_key] = cast_value(raw_val, col_name, type_name)
            rows.append(row_dict)

    append_chunk(result)

    next_chunk = result.get("next_chunk_index")
    while next_chunk is not None:
        chunk_resp = requests.get(
            f"{HOST}/api/2.0/sql/statements/{statement_id}/result/chunks/{next_chunk}",
            headers=HEADERS,
            timeout=30,
        )
        chunk_resp.raise_for_status()
        chunk_data = chunk_resp.json()
        append_chunk(chunk_data)
        next_chunk = chunk_data.get("next_chunk_index")

    return rows


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    # Compact separators minimize bundle size for static hosting
    path.write_text(
        json.dumps(payload, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8",
    )
    size_kb = path.stat().st_size / 1024
    print(f"Wrote {path} ({size_kb:.1f} KB)")


def export_all(run_query=run_query) -> None:
    print("Fetching Gold tables from Databricks...")

    catalog_rows = run_query("""
        SELECT
            id_part_1, category_slug, category, subcategory, brand_name, model_name,
            min_price, max_price, best_discount_percent, max_savings,
            offer_count, in_stock_count, store_count, stores_available,
            cheapest_store, best_offer_full_id, best_offer_match_id,
            best_offer_link, hero_image, avg_rating, total_reviews, last_scraped
        FROM dealhunter.gold.product_catalog_cards
        ORDER BY category_slug, offer_count DESC, min_price ASC
    """)

    offer_rows = run_query("""
        SELECT
            full_id, match_id, id_part_1, category_slug, category, subcategory,
            store, seller, name, brand_std, model_name_std, model_number_std,
            link, image_link, original_price, effective_price,
            computed_discount_pct AS discount_percent, computed_savings AS savings,
            is_in_stock, availability, rate_numeric, number_of_rates,
            is_verified_badge, match_store_count, price_rank_in_match,
            specs_json, scrape_date
        FROM dealhunter.gold.all_offers_unified
        ORDER BY category_slug, id_part_1, is_in_stock DESC, effective_price ASC
    """)

    match_rows = run_query("""
        SELECT
            match_id, id_part_1, category_slug, category, brand_std, model_name_std,
            sample_name, store_count, offer_count, lowest_price, highest_price,
            avg_price, price_spread, price_spread_pct,
            cheapest_store, cheapest_link, hero_image, specs_json, offers_json
        FROM dealhunter.gold.price_comparison_matches
        ORDER BY category_slug, price_spread_pct DESC
    """)

    hot_deals = run_query("""
        SELECT
            full_id, match_id, id_part_1, category_slug, category, brand_std,
            model_name_std, name, store, link, image_link,
            original_price, effective_price, savings, discount_percent,
            match_store_count, below_market_pct, rate_numeric, number_of_rates,
            is_verified_badge, is_all_time_low, specs_json, deal_score,
            global_rank, category_rank
        FROM dealhunter.gold.hot_deals
        WHERE global_rank <= 100 OR category_rank <= 20
        ORDER BY global_rank ASC
    """)

    price_drops = run_query("""
        SELECT
            full_id, match_id, id_part_1, category_slug, category, brand_std,
            model_name_std, name, store, link, image_link,
            scrape_date, previous_date, previous_price, current_price,
            drop_amount, drop_percent, all_time_low_price, is_all_time_low
        FROM dealhunter.gold.price_drops
        LIMIT 100
    """)

    facet_rows = run_query("""
        SELECT category_slug, facet_name, facet_value, offer_count, product_count
        FROM dealhunter.gold.filter_facets
    """)

    store_comp = run_query("SELECT * FROM dealhunter.gold.store_competitiveness")
    brand_summary = run_query("SELECT * FROM dealhunter.gold.category_brand_summary")

    history_rows = run_query("""
        SELECT full_id, scrape_date, effective_price
        FROM dealhunter.gold.price_history
        WHERE scrape_date >= DATE_SUB(CURRENT_DATE(), 90)
        ORDER BY full_id, scrape_date ASC
    """)

    # 1. Split catalog, offers, and matches by category_slug
    catalog_by_cat: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in catalog_rows:
        catalog_by_cat[row["category_slug"]].append(row)
    for slug, items in catalog_by_cat.items():
        write_json(OUTPUT_DIR / "catalog" / f"{slug}.json", items)

    offers_by_cat: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in offer_rows:
        offers_by_cat[row["category_slug"]].append(row)
    for slug, items in offers_by_cat.items():
        write_json(OUTPUT_DIR / "offers" / f"{slug}.json", items)

    matches_by_cat: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in match_rows:
        matches_by_cat[row["category_slug"]].append(row)
    for slug, items in matches_by_cat.items():
        write_json(OUTPUT_DIR / "matches" / f"{slug}.json", items)

    # 2. Lightweight global search index
    search_index = [
        {
            "id": r["id_part_1"],
            "c": r["category_slug"],
            "b": r["brand_name"],
            "m": r["model_name"],
            "p": r["min_price"],
            "d": r["best_discount_percent"],
            "s": r["store_count"],
            "img": r["hero_image"],
        }
        for r in catalog_rows
    ]
    write_json(OUTPUT_DIR / "search_index.json", search_index)

    # 3. Homepage feeds
    write_json(OUTPUT_DIR / "hot_deals.json", hot_deals)
    write_json(OUTPUT_DIR / "price_drops.json", price_drops)

    # 4. Nested facets: { category_slug: { facet_name: [{ value, offers, products }] } }
    facets_nested: dict[str, dict[str, list[dict[str, Any]]]] = defaultdict(lambda: defaultdict(list))
    for r in facet_rows:
        facets_nested[r["category_slug"]][r["facet_name"]].append(
            {
                "value": r["facet_value"],
                "offers": r["offer_count"],
                "products": r["product_count"],
            }
        )
    write_json(OUTPUT_DIR / "facets.json", facets_nested)

    # 5. Analytics bundle
    write_json(
        OUTPUT_DIR / "analytics.json",
        {
            "store_competitiveness": store_comp,
            "category_brand_summary": brand_summary,
        },
    )

    # 6. Ultra-compact price history: { full_id: [[date, price], ...] }
    history_map: dict[str, list[list[Any]]] = defaultdict(list)
    for r in history_rows:
        history_map[r["full_id"]].append([r["scrape_date"], r["effective_price"]])
    write_json(OUTPUT_DIR / "history" / "price_history.json", history_map)

    # 7. Site metadata manifest
    categories_meta = [
        {
            "slug": slug,
            "label": items[0]["category"] if items else slug,
            "product_count": len(items),
            "offer_count": len(offers_by_cat.get(slug, [])),
            "match_count": len(matches_by_cat.get(slug, [])),
        }
        for slug, items in sorted(catalog_by_cat.items())
    ]
    write_json(
        OUTPUT_DIR / "meta.json",
        {
            "generated_at_utc": datetime.now(timezone.utc).isoformat(),
            "total_products": len(catalog_rows),
            "total_offers": len(offer_rows),
            "total_matches": len(match_rows),
            "total_price_drops": len(price_drops),
            "categories": categories_meta,
        },
    )
    print("Static JSON export complete.")


if __name__ == "__main__":
    export_all()