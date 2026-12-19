-- Databricks notebook source
-- MAGIC %md
-- MAGIC # Deal Hunter — Create Gold Layer in Databricks SQL
-- MAGIC
-- MAGIC Transforms `dealhunter.silver.*` into website-serving tables, incremental price history, hot deals, filter facets, and market analytics inside `dealhunter.gold`.

-- COMMAND ----------
-- MAGIC %md
-- MAGIC ## Step 1: Initialize `gold` Schema

-- COMMAND ----------
USE CATALOG dealhunter;

CREATE SCHEMA IF NOT EXISTS dealhunter.gold
COMMENT 'Business-ready Gold Delta tables powering the Deal Hunter static JSON website and analytics';

USE SCHEMA gold;

-- COMMAND ----------
-- MAGIC %md
-- MAGIC ## Step 2: Unified Offers Table (`gold.all_offers_unified`)
-- MAGIC Combines all 8 category offer tables, normalizes effective price and stock flags, packs non-null category specs into `specs_json`, and attaches cross-store match statistics.

-- COMMAND ----------
CREATE OR REPLACE TABLE dealhunter.gold.all_offers_unified AS
WITH raw_union AS (
  SELECT
    'mobile_phones' AS category_slug,
    full_id, match_id, id_part_1, id_part_2, store, store_parent_id, store_item_id,
    is_variant, category, subcategory, name, brand_std, model_name_std, model_number_std,
    link, image_link, original_price, price_after_discount, discount_percent, save,
    availability, seller, rate, rate_numeric, number_of_rates, scrape_date, scrape_time,
    CAST(NULL AS STRING) AS cpu_std,
    CAST(NULL AS STRING) AS gpu_std,
    ram_std, storage_std, screen_size_std,
    CAST(NULL AS STRING) AS resolution_std,
    refresh_rate_std, network_std, os_std, battery_std, color_std, base_color_std
  FROM dealhunter.silver.mobile_phones

  UNION ALL
  SELECT
    'tablets' AS category_slug,
    full_id, match_id, id_part_1, id_part_2, store, store_parent_id, store_item_id,
    is_variant, category, subcategory, name, brand_std, model_name_std, model_number_std,
    link, image_link, original_price, price_after_discount, discount_percent, save,
    availability, seller, rate, rate_numeric, number_of_rates, scrape_date, scrape_time,
    CAST(NULL AS STRING) AS cpu_std,
    CAST(NULL AS STRING) AS gpu_std,
    ram_std, storage_std, screen_size_std,
    CAST(NULL AS STRING) AS resolution_std,
    CAST(NULL AS STRING) AS refresh_rate_std,
    network_std, os_std, battery_std, color_std, base_color_std
  FROM dealhunter.silver.tablets

  UNION ALL
  SELECT
    'laptops' AS category_slug,
    full_id, match_id, id_part_1, id_part_2, store, store_parent_id, store_item_id,
    is_variant, category, subcategory, name, brand_std, model_name_std, model_number_std,
    link, image_link, original_price, price_after_discount, discount_percent, save,
    availability, seller, rate, rate_numeric, number_of_rates, scrape_date, scrape_time,
    cpu_std, gpu_std, ram_std, storage_std, screen_size_std,
    CAST(NULL AS STRING) AS resolution_std,
    CAST(NULL AS STRING) AS refresh_rate_std,
    CAST(NULL AS STRING) AS network_std,
    os_std,
    CAST(NULL AS STRING) AS battery_std,
    color_std, base_color_std
  FROM dealhunter.silver.laptops

  UNION ALL
  SELECT
    'desktops' AS category_slug,
    full_id, match_id, id_part_1, id_part_2, store, store_parent_id, store_item_id,
    is_variant, category, subcategory, name, brand_std, model_name_std, model_number_std,
    link, image_link, original_price, price_after_discount, discount_percent, save,
    availability, seller, rate, rate_numeric, number_of_rates, scrape_date, scrape_time,
    cpu_std, gpu_std, ram_std, storage_std, screen_size_std,
    CAST(NULL AS STRING) AS resolution_std,
    CAST(NULL AS STRING) AS refresh_rate_std,
    CAST(NULL AS STRING) AS network_std,
    os_std,
    CAST(NULL AS STRING) AS battery_std,
    color_std, base_color_std
  FROM dealhunter.silver.desktops

  UNION ALL
  SELECT
    'monitors' AS category_slug,
    full_id, match_id, id_part_1, id_part_2, store, store_parent_id, store_item_id,
    is_variant, category, subcategory, name, brand_std, model_name_std, model_number_std,
    link, image_link, original_price, price_after_discount, discount_percent, save,
    availability, seller, rate, rate_numeric, number_of_rates, scrape_date, scrape_time,
    CAST(NULL AS STRING) AS cpu_std,
    CAST(NULL AS STRING) AS gpu_std,
    CAST(NULL AS STRING) AS ram_std,
    CAST(NULL AS STRING) AS storage_std,
    screen_size_std, resolution_std, refresh_rate_std,
    CAST(NULL AS STRING) AS network_std,
    CAST(NULL AS STRING) AS os_std,
    CAST(NULL AS STRING) AS battery_std,
    color_std, base_color_std
  FROM dealhunter.silver.monitors

  UNION ALL
  SELECT
    'tvs' AS category_slug,
    full_id, match_id, id_part_1, id_part_2, store, store_parent_id, store_item_id,
    is_variant, category, subcategory, name, brand_std, model_name_std, model_number_std,
    link, image_link, original_price, price_after_discount, discount_percent, save,
    availability, seller, rate, rate_numeric, number_of_rates, scrape_date, scrape_time,
    CAST(NULL AS STRING) AS cpu_std,
    CAST(NULL AS STRING) AS gpu_std,
    CAST(NULL AS STRING) AS ram_std,
    CAST(NULL AS STRING) AS storage_std,
    screen_size_std, resolution_std, refresh_rate_std,
    CAST(NULL AS STRING) AS network_std,
    os_std,
    CAST(NULL AS STRING) AS battery_std,
    color_std, base_color_std
  FROM dealhunter.silver.tvs

  UNION ALL
  SELECT
    'wearables' AS category_slug,
    full_id, match_id, id_part_1, id_part_2, store, store_parent_id, store_item_id,
    is_variant, category, subcategory, name, brand_std, model_name_std, model_number_std,
    link, image_link, original_price, price_after_discount, discount_percent, save,
    availability, seller, rate, rate_numeric, number_of_rates, scrape_date, scrape_time,
    CAST(NULL AS STRING) AS cpu_std,
    CAST(NULL AS STRING) AS gpu_std,
    CAST(NULL AS STRING) AS ram_std,
    storage_std, screen_size_std,
    CAST(NULL AS STRING) AS resolution_std,
    CAST(NULL AS STRING) AS refresh_rate_std,
    CAST(NULL AS STRING) AS network_std,
    CAST(NULL AS STRING) AS os_std,
    battery_std, color_std, base_color_std
  FROM dealhunter.silver.wearables

  UNION ALL
  SELECT
    'styli' AS category_slug,
    full_id, match_id, id_part_1, id_part_2, store, store_parent_id, store_item_id,
    is_variant, category, subcategory, name, brand_std, model_name_std, model_number_std,
    link, image_link, original_price, price_after_discount, discount_percent, save,
    availability, seller, rate, rate_numeric, number_of_rates, scrape_date, scrape_time,
    CAST(NULL AS STRING) AS cpu_std,
    CAST(NULL AS STRING) AS gpu_std,
    CAST(NULL AS STRING) AS ram_std,
    CAST(NULL AS STRING) AS storage_std,
    CAST(NULL AS STRING) AS screen_size_std,
    CAST(NULL AS STRING) AS resolution_std,
    CAST(NULL AS STRING) AS refresh_rate_std,
    CAST(NULL AS STRING) AS network_std,
    CAST(NULL AS STRING) AS os_std,
    CAST(NULL AS STRING) AS battery_std,
    color_std, base_color_std
  FROM dealhunter.silver.styli
),
enriched AS (
  SELECT
    r.*,
    COALESCE(
      CASE WHEN r.price_after_discount > 0 THEN r.price_after_discount END,
      CASE WHEN r.original_price > 0 THEN r.original_price END
    ) AS effective_price,
    CASE
      WHEN r.availability IS NULL THEN TRUE
      WHEN LOWER(TRIM(r.availability)) RLIKE '(out of stock|unavailable|sold out|currently unavailable|false|^0$)' THEN FALSE
      ELSE TRUE
    END AS is_in_stock,
    CASE
      WHEN LOWER(COALESCE(r.rate, '')) LIKE '%verified%' THEN TRUE
      ELSE FALSE
    END AS is_verified_badge
  FROM raw_union r
),
priced AS (
  SELECT
    e.*,
    CASE
      WHEN e.original_price > e.effective_price THEN ROUND(e.original_price - e.effective_price, 2)
      WHEN e.save > 0 THEN ROUND(e.save, 2)
      ELSE 0.0
    END AS computed_savings,
    CASE
      WHEN e.discount_percent IS NOT NULL AND e.discount_percent >= 0 AND e.discount_percent <= 95
        THEN ROUND(e.discount_percent, 2)
      WHEN e.original_price > 0 AND e.effective_price > 0 AND e.original_price > e.effective_price
        THEN ROUND(((e.original_price - e.effective_price) / e.original_price) * 100.0, 2)
      ELSE 0.0
    END AS computed_discount_pct,
    to_json(
      map_filter(
        map(
          'cpu', e.cpu_std,
          'gpu', e.gpu_std,
          'ram', e.ram_std,
          'storage', e.storage_std,
          'screen_size', e.screen_size_std,
          'resolution', e.resolution_std,
          'refresh_rate', e.refresh_rate_std,
          'network', e.network_std,
          'os', e.os_std,
          'battery', e.battery_std,
          'color', e.color_std,
          'base_color', e.base_color_std
        ),
        (k, v) -> v IS NOT NULL
      )
    ) AS specs_json
  FROM enriched e
),
match_stats AS (
  SELECT
    match_id,
    COUNT(DISTINCT store) AS match_store_count,
    COUNT(*) AS match_offer_count,
    MIN(effective_price) AS match_min_price,
    ROUND(AVG(effective_price), 2) AS match_avg_price,
    MAX(effective_price) AS match_max_price
  FROM priced
  WHERE match_id IS NOT NULL AND effective_price IS NOT NULL
  GROUP BY match_id
)
SELECT
  p.*,
  COALESCE(m.match_store_count, 1) AS match_store_count,
  COALESCE(m.match_offer_count, 1) AS match_offer_count,
  m.match_min_price,
  m.match_avg_price,
  m.match_max_price,
  CASE
    WHEN p.match_id IS NOT NULL AND p.effective_price IS NOT NULL THEN
      ROW_NUMBER() OVER (
        PARTITION BY p.match_id
        ORDER BY p.is_in_stock DESC, p.effective_price ASC, COALESCE(p.rate_numeric, 0) DESC, p.full_id ASC
      )
    ELSE 1
  END AS price_rank_in_match
FROM priced p
LEFT JOIN match_stats m
  ON p.match_id = m.match_id;

ALTER TABLE dealhunter.gold.all_offers_unified ALTER COLUMN full_id SET NOT NULL;
ALTER TABLE dealhunter.gold.all_offers_unified ADD CONSTRAINT pk_gold_all_offers PRIMARY KEY (full_id);

-- COMMAND ----------
-- MAGIC %md
-- MAGIC ## Step 3: Historical Price Tracking (`gold.price_history` & `gold.price_drops`)
-- MAGIC Uses `CREATE TABLE IF NOT EXISTS` + `MERGE INTO` so daily GitHub Actions scrapes accumulate history instead of overwriting.

-- COMMAND ----------
CREATE TABLE IF NOT EXISTS dealhunter.gold.price_history (
  full_id STRING NOT NULL,
  match_id STRING,
  id_part_1 STRING,
  category_slug STRING,
  store STRING,
  scrape_date DATE NOT NULL,
  original_price DOUBLE,
  effective_price DOUBLE,
  discount_percent DOUBLE,
  is_in_stock BOOLEAN
) USING DELTA;

MERGE INTO dealhunter.gold.price_history AS tgt
USING (
  SELECT
    full_id,
    match_id,
    id_part_1,
    category_slug,
    store,
    scrape_date,
    original_price,
    effective_price,
    computed_discount_pct AS discount_percent,
    is_in_stock
  FROM dealhunter.gold.all_offers_unified
  WHERE effective_price IS NOT NULL AND scrape_date IS NOT NULL
) AS src
ON tgt.full_id = src.full_id AND tgt.scrape_date = src.scrape_date
WHEN MATCHED THEN UPDATE SET
  tgt.match_id         = src.match_id,
  tgt.id_part_1        = src.id_part_1,
  tgt.category_slug    = src.category_slug,
  tgt.store            = src.store,
  tgt.original_price   = src.original_price,
  tgt.effective_price  = src.effective_price,
  tgt.discount_percent = src.discount_percent,
  tgt.is_in_stock      = src.is_in_stock
WHEN NOT MATCHED THEN INSERT (
  full_id, match_id, id_part_1, category_slug, store, scrape_date,
  original_price, effective_price, discount_percent, is_in_stock
) VALUES (
  src.full_id, src.match_id, src.id_part_1, src.category_slug, src.store, src.scrape_date,
  src.original_price, src.effective_price, src.discount_percent, src.is_in_stock
);

-- COMMAND ----------
CREATE OR REPLACE TABLE dealhunter.gold.price_drops AS
WITH ordered_history AS (
  SELECT
    h.*,
    LAG(h.effective_price) OVER (PARTITION BY h.full_id ORDER BY h.scrape_date) AS previous_price,
    LAG(h.scrape_date)     OVER (PARTITION BY h.full_id ORDER BY h.scrape_date) AS previous_date,
    MIN(h.effective_price) OVER (PARTITION BY h.full_id) AS all_time_low_price,
    COUNT(*)               OVER (PARTITION BY h.full_id) AS history_points,
    ROW_NUMBER()           OVER (PARTITION BY h.full_id ORDER BY h.scrape_date DESC) AS recency_rank
  FROM dealhunter.gold.price_history h
)
SELECT
  oh.full_id,
  oh.match_id,
  oh.id_part_1,
  oh.category_slug,
  o.category,
  o.brand_std,
  o.model_name_std,
  o.name,
  oh.store,
  o.link,
  o.image_link,
  oh.scrape_date,
  oh.previous_date,
  oh.previous_price,
  oh.effective_price AS current_price,
  ROUND(oh.previous_price - oh.effective_price, 2) AS drop_amount,
  ROUND(((oh.previous_price - oh.effective_price) / oh.previous_price) * 100.0, 2) AS drop_percent,
  oh.all_time_low_price,
  (oh.effective_price <= oh.all_time_low_price) AS is_all_time_low,
  oh.history_points
FROM ordered_history oh
INNER JOIN dealhunter.gold.all_offers_unified o
  ON oh.full_id = o.full_id
WHERE oh.recency_rank = 1
  AND oh.previous_price IS NOT NULL
  AND oh.effective_price < oh.previous_price
  AND o.is_in_stock = TRUE
ORDER BY drop_percent DESC, drop_amount DESC;

-- COMMAND ----------
-- MAGIC %md
-- MAGIC ## Step 4: Product Catalog Cards (`gold.product_catalog_cards`)
-- MAGIC One card per `id_part_1` powering the main catalog grid and global search index.

-- COMMAND ----------
CREATE OR REPLACE TABLE dealhunter.gold.product_catalog_cards AS
WITH ranked_offers AS (
  SELECT
    o.*,
    ROW_NUMBER() OVER (
      PARTITION BY o.id_part_1
      ORDER BY o.is_in_stock DESC, o.effective_price ASC NULLS LAST, COALESCE(o.rate_numeric, 0) DESC, o.full_id ASC
    ) AS best_rank,
    ROW_NUMBER() OVER (
      PARTITION BY o.id_part_1
      ORDER BY CASE WHEN o.image_link IS NOT NULL AND TRIM(o.image_link) <> '' THEN 0 ELSE 1 END,
               o.is_in_stock DESC, o.effective_price ASC NULLS LAST
    ) AS img_rank
  FROM dealhunter.gold.all_offers_unified o
),
agg AS (
  SELECT
    id_part_1,
    FIRST(category_slug) AS category_slug,
    MIN(effective_price) AS min_price,
    MAX(effective_price) AS max_price,
    MAX(computed_discount_pct) AS best_discount_percent,
    MAX(computed_savings) AS max_savings,
    COUNT(*) AS offer_count,
    SUM(CASE WHEN is_in_stock THEN 1 ELSE 0 END) AS in_stock_count,
    COUNT(DISTINCT store) AS store_count,
    SORT_ARRAY(COLLECT_SET(store)) AS stores_available,
    ROUND(AVG(rate_numeric), 2) AS avg_rating,
    COALESCE(SUM(number_of_rates), 0) AS total_reviews,
    MAX(scrape_date) AS last_scraped
  FROM dealhunter.gold.all_offers_unified
  GROUP BY id_part_1
)
SELECT
  p.id_part_1,
  COALESCE(a.category_slug, LOWER(REGEXP_REPLACE(TRIM(p.category), '[^a-zA-Z0-9]+', '_'))) AS category_slug,
  p.category,
  p.subcategory,
  p.brand_name,
  p.model_name,
  a.min_price,
  a.max_price,
  a.best_discount_percent,
  a.max_savings,
  COALESCE(a.offer_count, 0) AS offer_count,
  COALESCE(a.in_stock_count, 0) AS in_stock_count,
  COALESCE(a.store_count, 0) AS store_count,
  a.stores_available,
  bo.store AS cheapest_store,
  bo.full_id AS best_offer_full_id,
  bo.match_id AS best_offer_match_id,
  bo.link AS best_offer_link,
  img.image_link AS hero_image,
  a.avg_rating,
  a.total_reviews,
  a.last_scraped
FROM dealhunter.silver.products p
INNER JOIN agg a
  ON p.id_part_1 = a.id_part_1
LEFT JOIN ranked_offers bo
  ON p.id_part_1 = bo.id_part_1 AND bo.best_rank = 1
LEFT JOIN ranked_offers img
  ON p.id_part_1 = img.id_part_1 AND img.img_rank = 1;

ALTER TABLE dealhunter.gold.product_catalog_cards ALTER COLUMN id_part_1 SET NOT NULL;
ALTER TABLE dealhunter.gold.product_catalog_cards ADD CONSTRAINT pk_gold_catalog_cards PRIMARY KEY (id_part_1);

-- COMMAND ----------
-- MAGIC %md
-- MAGIC ## Step 5: Cross-Store Price Comparisons (`gold.price_comparison_matches`)
-- MAGIC Exact SKU matches (`match_id`) sold by at least 2 distinct stores, with pre-sorted offers packed into `offers_json`.

-- COMMAND ----------
CREATE OR REPLACE TABLE dealhunter.gold.price_comparison_matches AS
WITH matched_offers AS (
  SELECT *
  FROM dealhunter.gold.all_offers_unified
  WHERE match_id IS NOT NULL AND effective_price IS NOT NULL
),
cheapest_per_match AS (
  SELECT
    match_id,
    store AS cheapest_store,
    link AS cheapest_link,
    image_link AS hero_image,
    specs_json,
    ROW_NUMBER() OVER (
      PARTITION BY match_id
      ORDER BY is_in_stock DESC, effective_price ASC, COALESCE(rate_numeric, 0) DESC, full_id ASC
    ) AS rn
  FROM matched_offers
)
SELECT
  o.match_id,
  FIRST(o.id_part_1) AS id_part_1,
  FIRST(o.category_slug) AS category_slug,
  FIRST(o.category) AS category,
  FIRST(o.brand_std) AS brand_std,
  FIRST(o.model_name_std) AS model_name_std,
  FIRST(o.name) AS sample_name,
  COUNT(DISTINCT o.store) AS store_count,
  COUNT(*) AS offer_count,
  MIN(o.effective_price) AS lowest_price,
  MAX(o.effective_price) AS highest_price,
  ROUND(AVG(o.effective_price), 2) AS avg_price,
  ROUND(MAX(o.effective_price) - MIN(o.effective_price), 2) AS price_spread,
  ROUND(((MAX(o.effective_price) - MIN(o.effective_price)) / NULLIF(MAX(o.effective_price), 0)) * 100.0, 2) AS price_spread_pct,
  c.cheapest_store,
  c.cheapest_link,
  c.hero_image,
  c.specs_json,
  to_json(
    array_sort(
      collect_list(
        named_struct(
          'full_id', o.full_id,
          'store', o.store,
          'seller', o.seller,
          'effective_price', o.effective_price,
          'original_price', o.original_price,
          'discount_percent', o.computed_discount_pct,
          'is_in_stock', o.is_in_stock,
          'availability', o.availability,
          'rate_numeric', o.rate_numeric,
          'number_of_rates', o.number_of_rates,
          'is_verified_badge', o.is_verified_badge,
          'link', o.link
        )
      ),
      (l, r) -> CASE
        WHEN l.is_in_stock <> r.is_in_stock THEN CASE WHEN l.is_in_stock THEN -1 ELSE 1 END
        WHEN l.effective_price < r.effective_price THEN -1
        WHEN l.effective_price > r.effective_price THEN 1
        ELSE 0
      END
    )
  ) AS offers_json
FROM matched_offers o
LEFT JOIN cheapest_per_match c
  ON o.match_id = c.match_id AND c.rn = 1
GROUP BY o.match_id, c.cheapest_store, c.cheapest_link, c.hero_image, c.specs_json
HAVING COUNT(DISTINCT o.store) >= 2;

ALTER TABLE dealhunter.gold.price_comparison_matches ALTER COLUMN match_id SET NOT NULL;
ALTER TABLE dealhunter.gold.price_comparison_matches ADD CONSTRAINT pk_gold_matches PRIMARY KEY (match_id);

-- COMMAND ----------
-- MAGIC %md
-- MAGIC ## Step 6: Ranked Hot Deals (`gold.hot_deals`)
-- MAGIC Combines capped retailer discount, cross-store arbitrage savings, rating trust, and historical all-time-low status.

-- COMMAND ----------
CREATE OR REPLACE TABLE dealhunter.gold.hot_deals AS
WITH hist_min AS (
  SELECT
    full_id,
    MIN(effective_price) AS all_time_low_price,
    COUNT(DISTINCT scrape_date) AS history_days
  FROM dealhunter.gold.price_history
  GROUP BY full_id
),
scored AS (
  SELECT
    o.full_id,
    o.match_id,
    o.id_part_1,
    o.category_slug,
    o.category,
    o.subcategory,
    o.brand_std,
    o.model_name_std,
    o.name,
    o.store,
    o.seller,
    o.link,
    o.image_link,
    o.original_price,
    o.effective_price,
    o.computed_savings AS savings,
    o.computed_discount_pct AS discount_percent,
    o.match_store_count,
    o.match_avg_price,
    CASE
      WHEN o.match_store_count >= 2 AND o.match_avg_price > o.effective_price
        THEN ROUND(((o.match_avg_price - o.effective_price) / o.match_avg_price) * 100.0, 2)
      ELSE 0.0
    END AS below_market_pct,
    o.rate_numeric,
    o.number_of_rates,
    o.is_verified_badge,
    o.specs_json,
    (COALESCE(h.history_days, 0) >= 2 AND o.effective_price <= h.all_time_low_price) AS is_all_time_low,
    ROUND(
      LEAST(o.computed_discount_pct, 50.0) * 0.8
      + CASE
          WHEN o.match_store_count >= 2 AND o.match_avg_price > o.effective_price
            THEN LEAST(((o.match_avg_price - o.effective_price) / o.match_avg_price) * 100.0, 40.0) * 1.2
          ELSE 0.0
        END
      + CASE
          WHEN o.rate_numeric >= 4.0 AND COALESCE(o.number_of_rates, 0) >= 5 THEN 10.0
          WHEN o.rate_numeric >= 3.5 THEN 5.0
          WHEN o.is_verified_badge THEN 4.0
          ELSE 0.0
        END
      + CASE
          WHEN COALESCE(h.history_days, 0) >= 2 AND o.effective_price <= h.all_time_low_price THEN 8.0
          ELSE 0.0
        END,
      2
    ) AS deal_score
  FROM dealhunter.gold.all_offers_unified o
  LEFT JOIN hist_min h
    ON o.full_id = h.full_id
  WHERE o.is_in_stock = TRUE
    AND o.effective_price > 0
    AND (o.computed_discount_pct >= 5.0 OR (o.match_store_count >= 2 AND o.effective_price < o.match_avg_price))
),
deduped AS (
  SELECT
    *,
    ROW_NUMBER() OVER (
      PARTITION BY COALESCE(match_id, full_id)
      ORDER BY deal_score DESC, effective_price ASC, full_id ASC
    ) AS match_rn
  FROM scored
)
SELECT
  full_id, match_id, id_part_1, category_slug, category, subcategory,
  brand_std, model_name_std, name, store, seller, link, image_link,
  original_price, effective_price, savings, discount_percent,
  match_store_count, match_avg_price, below_market_pct,
  rate_numeric, number_of_rates, is_verified_badge, is_all_time_low,
  specs_json, deal_score,
  ROW_NUMBER() OVER (ORDER BY deal_score DESC, savings DESC, full_id ASC) AS global_rank,
  ROW_NUMBER() OVER (PARTITION BY category_slug ORDER BY deal_score DESC, savings DESC, full_id ASC) AS category_rank
FROM deduped
WHERE match_rn = 1;

-- COMMAND ----------
-- MAGIC %md
-- MAGIC ## Step 7: Pre-Computed Filter Facets (`gold.filter_facets`)

-- COMMAND ----------
CREATE OR REPLACE TABLE dealhunter.gold.filter_facets AS
SELECT
  category_slug,
  category,
  facet_name,
  facet_value,
  COUNT(*) AS offer_count,
  COUNT(DISTINCT id_part_1) AS product_count
FROM dealhunter.gold.all_offers_unified
LATERAL VIEW STACK(
  13,
  'brand',        brand_std,
  'store',        store,
  'subcategory',  subcategory,
  'ram',          ram_std,
  'storage',      storage_std,
  'screen_size',  screen_size_std,
  'resolution',   resolution_std,
  'refresh_rate', refresh_rate_std,
  'cpu',          cpu_std,
  'gpu',          gpu_std,
  'network',      network_std,
  'os',           os_std,
  'base_color',   base_color_std
) s AS facet_name, facet_value
WHERE facet_value IS NOT NULL AND TRIM(facet_value) <> ''
GROUP BY category_slug, category, facet_name, facet_value
ORDER BY category_slug, facet_name, offer_count DESC;

-- COMMAND ----------
-- MAGIC %md
-- MAGIC ## Step 8: Market Analytics & Scraper Health (`gold.store_competitiveness`, `gold.category_brand_summary`, `gold.pipeline_data_quality`)

-- COMMAND ----------
CREATE OR REPLACE TABLE dealhunter.gold.store_competitiveness AS
SELECT
  store,
  category_slug,
  category,
  COUNT(*) AS total_offers,
  SUM(CASE WHEN is_in_stock THEN 1 ELSE 0 END) AS in_stock_offers,
  ROUND(AVG(CASE WHEN is_in_stock THEN 100.0 ELSE 0.0 END), 2) AS in_stock_rate_pct,
  ROUND(AVG(effective_price), 2) AS avg_price,
  ROUND(AVG(computed_discount_pct), 2) AS avg_discount_pct,
  ROUND(AVG(rate_numeric), 2) AS avg_rating,
  SUM(CASE WHEN match_store_count >= 2 THEN 1 ELSE 0 END) AS matched_offers,
  SUM(CASE WHEN match_store_count >= 2 AND price_rank_in_match = 1 THEN 1 ELSE 0 END) AS price_wins,
  ROUND(
    100.0 * SUM(CASE WHEN match_store_count >= 2 AND price_rank_in_match = 1 THEN 1 ELSE 0 END)
    / NULLIF(SUM(CASE WHEN match_store_count >= 2 THEN 1 ELSE 0 END), 0),
    2
  ) AS price_win_rate_pct
FROM dealhunter.gold.all_offers_unified
GROUP BY store, category_slug, category
ORDER BY category_slug, price_win_rate_pct DESC;

-- COMMAND ----------
CREATE OR REPLACE TABLE dealhunter.gold.category_brand_summary AS
SELECT
  category_slug,
  category,
  brand_std,
  COUNT(DISTINCT id_part_1) AS distinct_models,
  COUNT(*) AS total_offers,
  COUNT(DISTINCT store) AS store_count,
  MIN(effective_price) AS min_price,
  ROUND(PERCENTILE_APPROX(effective_price, 0.5), 2) AS median_price,
  MAX(effective_price) AS max_price,
  ROUND(AVG(computed_discount_pct), 2) AS avg_discount_pct
FROM dealhunter.gold.all_offers_unified
WHERE brand_std IS NOT NULL AND effective_price IS NOT NULL
GROUP BY category_slug, category, brand_std
ORDER BY category_slug, total_offers DESC;

-- COMMAND ----------
CREATE TABLE IF NOT EXISTS dealhunter.gold.pipeline_data_quality (
  run_date DATE NOT NULL,
  store STRING NOT NULL,
  category_slug STRING NOT NULL,
  row_count BIGINT,
  distinct_products BIGINT,
  null_price_count BIGINT,
  null_image_count BIGINT,
  out_of_stock_count BIGINT,
  matched_offers_count BIGINT
) USING DELTA;

MERGE INTO dealhunter.gold.pipeline_data_quality AS tgt
USING (
  SELECT
    CURRENT_DATE() AS run_date,
    store,
    category_slug,
    COUNT(*) AS row_count,
    COUNT(DISTINCT id_part_1) AS distinct_products,
    SUM(CASE WHEN effective_price IS NULL THEN 1 ELSE 0 END) AS null_price_count,
    SUM(CASE WHEN image_link IS NULL OR TRIM(image_link) = '' THEN 1 ELSE 0 END) AS null_image_count,
    SUM(CASE WHEN NOT is_in_stock THEN 1 ELSE 0 END) AS out_of_stock_count,
    SUM(CASE WHEN match_store_count >= 2 THEN 1 ELSE 0 END) AS matched_offers_count
  FROM dealhunter.gold.all_offers_unified
  GROUP BY store, category_slug
) AS src
ON tgt.run_date = src.run_date AND tgt.store = src.store AND tgt.category_slug = src.category_slug
WHEN MATCHED THEN UPDATE SET *
WHEN NOT MATCHED THEN INSERT *;

-- COMMAND ----------
-- MAGIC %md
-- MAGIC ## Step 9: Gold Row Count Verification

-- COMMAND ----------
SELECT 'all_offers_unified'       AS table_name, COUNT(*) AS row_count FROM dealhunter.gold.all_offers_unified
UNION ALL SELECT 'product_catalog_cards',    COUNT(*) FROM dealhunter.gold.product_catalog_cards
UNION ALL SELECT 'price_comparison_matches', COUNT(*) FROM dealhunter.gold.price_comparison_matches
UNION ALL SELECT 'hot_deals',                COUNT(*) FROM dealhunter.gold.hot_deals
UNION ALL SELECT 'price_history',            COUNT(*) FROM dealhunter.gold.price_history
UNION ALL SELECT 'price_drops',              COUNT(*) FROM dealhunter.gold.price_drops
UNION ALL SELECT 'filter_facets',            COUNT(*) FROM dealhunter.gold.filter_facets
UNION ALL SELECT 'store_competitiveness',    COUNT(*) FROM dealhunter.gold.store_competitiveness
UNION ALL SELECT 'category_brand_summary',   COUNT(*) FROM dealhunter.gold.category_brand_summary
UNION ALL SELECT 'pipeline_data_quality',    COUNT(*) FROM dealhunter.gold.pipeline_data_quality
ORDER BY table_name;