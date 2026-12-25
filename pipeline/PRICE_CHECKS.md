# Price checks

GitHub runs the daily workflow on main at 02:17, 08:17, 14:17 and 20:17 UTC. Scheduled starts can be delayed. Scheduled sweeps signal Databricks when new or pending prices exist and at least 12 hours have passed since the previous signal. Interim sweeps save checkpoints. This is a minimum interval, not a guaranteed start time. A workflow edit attempts to release an already collected, validated checkpoint from today if publication is due. Manual runs and weekly discovery can also publish. Jobs share a concurrency group.

Amazon and Noon reserve one in five queue positions for offers without prices or previously unavailable pages while both queues have work. Each sweep prioritizes old data and skips prices checked within 18 hours. A store block or an unmatched variant leaves the previous observation in place. In Actions, the summary shows rolling 24-hour coverage. The website uses the UTC date of the Gold export because each published offer only includes a date.

## Optional merchant files

The container is dealhunter. A trusted publisher with existing blob write access can update one UTF-8 CSV per store at bronze/snapshots/feeds/{store}.csv. No new publisher is granted access by this code. Store names are amazon, noon, dream2000 and dubaiphone.

Use the exact CSV header below. The id field is the Amazon ASIN, Noon SKU, Dream 2000 variant_id or full Dubai Phone SKU (DP-...) in the catalog. Keep leading zeros. Use one record per variant and plain decimal prices in EGP. Leave original_price empty if unavailable. checked_at must be a timezone-aware ISO timestamp from the source.

```csv
id,currency,price,original_price,checked_at
```

Only newer observations less than 24 hours old are applied. Credentials and raw price files stay out of Git. The importer does not supply a merchant agreement or fetch a private feed on its own.

## Optional weekly catalogs

For an existing trusted publisher, the optional file path is
`bronze/snapshots/feeds/{store}.catalog.csv` inside the same container.
Use the store's raw CSV header in the same order plus a final `currency` column.
Only EGP prices observed in the last day are accepted (UTC scrape_date and scrape_time).
Include the exact source name, store URL, product name, category, parent and variant
identifiers, stock, price and the attributes needed to identify each variant.
The weekly import only adds unseen identifiers. Daily price updates use the smaller
price file above. A missing file supplies no data and triggers no synthetic observations.

Noon sibling IDs observed during successful daily queries are retained for up to
14 days with the check records. Weekly discovery validates each new SKU against
its own product response before importing it. A hint never updates a price.

## Partner-hosted exports

Only configure feeds after obtaining permission for price comparison, storage,
historical trends, and redistribution under your actual retention policy.
Amazon Egypt requires special approval for this use. A Creators API account
alone is insufficient. This adapter accepts agreed CSV exports, not API tokens.

For each store set the appropriate GitHub Actions repository secrets:

| Store | Price file URL | Catalog file URL | Permitted HTTPS host suffix |
| --- | --- | --- | --- |
| Dubai Phone | DH_DUBAIPHONE_PRICES_URL | DH_DUBAIPHONE_CATALOG_URL | dubaiphone.net or dubaiphone.com |
| Noon | DH_NOON_PRICES_URL | DH_NOON_CATALOG_URL | noon.com or noon.partners |
| Amazon Egypt | DH_AMAZON_PRICES_URL | DH_AMAZON_CATALOG_URL | amazon.eg |

Use a direct HTTPS URL returning the matching CSV format above. No redirects
or cross-host credentials. A signed URL must stay valid for the scheduled runs.
The runner reads these secrets only in the partner step on main. No secret
means no remote export. No data is generated when a merchant denies access.
Keep the existing Azure upload option for independently delivered exports.
Partner prices fill matched rows before scraping. The scheduler can still
revisit a row once its price is 18 hours old. Catalog additions require the
weekly run without a manual product cap.
