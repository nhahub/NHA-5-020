# Price checks

GitHub runs the daily workflow on main at 02:17, 08:17, 14:17 and 20:17 UTC. Scheduled starts can be delayed. A workflow edit on main starts a checkpoint sweep. The last three scheduled sweeps and the push sweep save raw snapshots only. The 02:17 sweep signals Databricks even if the only changes came from a previous checkpoint. Manual runs and weekly discovery can also publish. Jobs share a concurrency group.

Each sweep prioritizes old data and skips prices checked within 18 hours. A store block or an unmatched variant leaves the previous observation in place. In Actions, the summary shows rolling 24-hour coverage. The website uses the UTC date of the Gold export because each published offer only includes a date.

## Optional merchant files

The container is dealhunter. A trusted publisher with existing blob write access can update one UTF-8 CSV per store at bronze/snapshots/feeds/{store}.csv. No new publisher is granted access by this code. Store names are amazon, noon, dream2000 and dubaiphone.

Use the exact CSV header below. The id field is the Amazon ASIN, Noon SKU or Dream 2000 / Dubai Phone variant_id in the catalog. Keep leading zeros. Use one record per variant and plain decimal prices in EGP. Leave original_price empty if unavailable. checked_at must be a timezone-aware ISO timestamp from the source.

```csv
id,currency,price,original_price,checked_at
```

Only newer observations less than 24 hours old are applied. Credentials and raw price files stay out of Git. The importer does not supply a merchant agreement or fetch a private feed on its own.
