"""Run as a Databricks Git task with one concurrent run."""
import hashlib
import json
import os
import re
import sys
import tempfile
from pathlib import Path

# Serverless can execute a Git Python task without setting __file__.
HERE = Path(__file__).resolve().parent if "__file__" in globals() else Path.cwd()
REPO = next((d for d in (HERE, *HERE.parents) if (d / "pipeline/landing.py").is_file()), None)
if not REPO:
    raise RuntimeError(f"Git task could not locate project files from {HERE}")
VOLUME = Path("/Volumes/dealhunter/bronze/bronze_files")
STORES = {"amazon", "dream2000", "dubaiphone", "noon"}


def cells(path):
    notebook = json.loads((REPO / path).read_text(encoding="utf8"))
    for cell in notebook["cells"]:
        if cell["cell_type"] == "code":
            yield "".join(cell["source"])


def transform(work):
    previous = Path.cwd()
    try:
        os.chdir(work)
        for notebook in ("transformation/transformation.ipynb",
                         "transformation/transformed_tables_v2/build_products_table.ipynb"):
            scope = {"__name__": "__main__", "display": lambda *args: None}
            for code in cells(notebook):
                exec(compile(code, notebook, "exec"), scope)
    finally:
        os.chdir(previous)
    outputs = list((work / "transformed_tables_v2").glob("*.csv"))
    if len(outputs) != 9:
        raise RuntimeError("Expected products and eight offer tables")
    return outputs


def statements(layer, trial):
    if layer == "silver":
        script = "\n".join(cells("silver_database/silver_database.ipynb"))
    else:
        script = (REPO / "gold_layer/create_dealhunter_gold_db.sql").read_text(encoding="utf-8-sig")
    script = "\n".join(line for line in script.splitlines() if not line.lstrip().startswith("--"))
    for part in script.split(";"):
        sql = part.strip()
        if not sql or sql.upper().startswith(("LIST ", "SELECT ")):
            continue
        if not sql.upper().startswith(("USE ", "CREATE ", "ALTER ", "MERGE ")):
            raise ValueError(f"Unexpected statement {sql[:80]}")
        scope = "trial_" if trial else "live_"
        sql = re.sub(r"(?i)(dealhunter\.|USE SCHEMA )(silver|gold)\b", rf"\1{scope}\2", sql)
        yield sql


def ingest(spark, root, prefix, manifest):
    from pyspark.sql import functions as F
    batch = manifest["batch"]
    if not re.fullmatch(r"\d{4}-\d\d-\d\d/\d{6}-(daily|weekly)-\d+-\d+|trial-\d+", batch):
        raise ValueError("Invalid snapshot path")
    if set(manifest["files"]) != STORES:
        raise ValueError("Incomplete manifest")
    for store in sorted(STORES):
        source, = (root / batch / store).glob("*.csv")
        meta = manifest["files"][store]
        if hashlib.sha256(source.read_bytes()).hexdigest() != meta["sha256"]:
            raise ValueError(f"Checksum failed: {store}")
        df = (spark.read.options(header=True, multiLine=True, escape='"', mode="FAILFAST")
              .csv(str(source)).withColumn("_batch", F.lit(batch))
              .withColumn("_ingested_at", F.current_timestamp()))
        if df.count() != meta["rows"] or not meta["rows"]:
            raise ValueError(f"Invalid row count: {store}")
        (df.write.format("delta").mode("overwrite").option("replaceWhere", f"_batch = '{batch}'")
         .option("mergeSchema", "true").saveAsTable(f"{prefix}bronze.raw_{store}"))
        print(store, meta["rows"])


def silver(spark, root, prefix, manifest):
    from landing import FILES
    batch = manifest["batch"]
    stage = root / "processed" / batch
    stage.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        for store, name in FILES.items():
            raw = (spark.table(f"{prefix}bronze.raw_{store}").filter(f"_batch = '{batch}'")
                   .drop("_batch", "_ingested_at").toPandas())
            if len(raw) != manifest["files"][store]["rows"]:
                raise ValueError(f"Incomplete Bronze input: {store}")
            raw.to_csv(work / name, index=False)
        for output in transform(work):
            (stage / output.name).write_bytes(output.read_bytes())


def trial_input(root, run):
    from landing import FILES, validate
    batch = f"trial-{run}"
    files = {}
    for store, name in FILES.items():
        path = root / batch / store / name
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.exists():
            path.write_bytes((REPO / "transformation" / name).read_bytes())
        files[store] = validate(path)
    return {"batch": batch, "files": files}


def merge_observations(spark, root, prefix, manifest):
    """Include every confirmed checkpoint even if several arrive on the same day."""
    import csv
    import math
    from datetime import datetime
    from landing import FILES
    keys = {"amazon": "asin", "noon": "sku", "dubaiphone": "sku", "dream2000": "variant_id"}
    csv.field_size_limit(16_000_000)
    readings = {}
    for entry in [*manifest.get("checkpoints", []), manifest]:
        batch = entry["batch"]
        if not re.fullmatch(r"\d{4}-\d\d-\d\d/\d{6}-(daily|weekly)-\d+-\d+|trial-\d+", batch):
            raise ValueError("Invalid checkpoint path")
        for store, name in FILES.items():
            path = root / batch / store / name
            if hashlib.sha256(path.read_bytes()).hexdigest() != entry["files"][store]["sha256"]:
                raise ValueError("Checkpoint checksum mismatch")
            with path.open(encoding="utf-8-sig", newline="") as fh:
                for row in csv.DictReader(fh):
                    try:
                        sku = row[keys[store]].strip()
                        at = datetime.fromisoformat(row["scrape_date"] + "T" + row["scrape_time"])
                        price = float(row["price_after_discount"] or row["original_price"])
                    except (KeyError, TypeError, ValueError):
                        continue
                    if sku and math.isfinite(price) and price > 0:
                        readings[(store, sku, at.isoformat(timespec="seconds"))] = price
    if not readings:
        raise ValueError("No timestamped prices")
    spark.createDataFrame([(*key, price) for key, price in readings.items()],
                          "store STRING, item STRING, observed STRING, price DOUBLE"
                          ).createOrReplaceTempView("dh_price_ticks")
    table = prefix + "gold.price_observations"
    spark.sql(f"""CREATE TABLE IF NOT EXISTS {table} (
                  store STRING, item STRING, observed STRING, price DOUBLE) USING DELTA""").collect()
    spark.sql(f"""MERGE INTO {table} t USING dh_price_ticks s ON
                  t.store=s.store AND t.item=s.item AND t.observed=s.observed
                  WHEN MATCHED THEN UPDATE SET t.price=s.price
                  WHEN NOT MATCHED THEN INSERT *""").collect()


def observation_query(prefix):
    # Retain the original daily history for days without timestamped records.
    return f"""WITH ticks AS (
        SELECT o.full_id, p.observed AS scrape_date, p.price AS effective_price
        FROM {prefix}gold.price_observations p
        JOIN {prefix}gold.all_offers_unified o
          ON p.store=o.store AND p.item=CAST(o.store_item_id AS STRING)
        WHERE CAST(substr(p.observed,1,10) AS DATE) >= date_sub(current_date(),90)
    )
    SELECT * FROM ticks
    UNION ALL
    SELECT h.full_id, CAST(h.scrape_date AS STRING), h.effective_price
    FROM {prefix}gold.price_history h LEFT ANTI JOIN ticks t
      ON h.full_id=t.full_id AND CAST(h.scrape_date AS STRING)=substr(t.scrape_date,1,10)
    WHERE h.scrape_date >= date_sub(current_date(),90) AND h.effective_price > 0
    ORDER BY full_id, scrape_date"""


def export_site(spark, folder, prefix):
    from decimal import Decimal
    from datetime import date
    import zipfile
    sys.path.insert(0, str(REPO / "gold_layer"))
    import export_gold_to_json as exporter

    def query(sql):
        if "FROM dealhunter.gold.price_history" in sql:
            sql = observation_query(prefix)
        rows = spark.sql(sql.replace("dealhunter.gold.", prefix + "gold.")).collect()
        return [{(k.removesuffix("_json") if k in exporter.JSON_STRING_COLUMNS else k): (v.isoformat() if isinstance(v, date) else
                     float(v) if isinstance(v, Decimal) else exporter.cast_value(v, k, ""))
                 for k, v in row.asDict(recursive=True).items()} for row in rows]

    with tempfile.TemporaryDirectory() as tmp:
        exporter.OUTPUT_DIR = Path(tmp) / "data"
        exporter.export_all(query)
        history = json.loads((exporter.OUTPUT_DIR / "history/price_history.json").read_bytes())
        if not history or any(not rows or len({v[0] for v in rows}) != len(rows) for rows in history.values()):
            raise ValueError("Missing history or duplicate observations")
        print("Verified history:", len(history), "offers,", sum(map(len,history.values())), "points")
        archive = Path(tmp) / "site.zip"
        with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as z:
            for path in exporter.OUTPUT_DIR.rglob("*.json"):
                z.write(path, path.relative_to(exporter.OUTPUT_DIR))
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "site.zip").write_bytes(archive.read_bytes())


def main(spark, task, run, mode):
    if mode == "history" and task == "gold" and run.isdigit():
        root = VOLUME / "snapshots"
        prefix = "dealhunter.live_"
        done = {r.batch for r in spark.table(prefix + "bronze.completed_batches").collect()}
        published = []
        for marker in sorted((root / "ready").glob("*.json")):
            item = json.loads(marker.read_bytes())
            if item["batch"] in done:
                published.extend(item.get("checkpoints", []))
                published.append({"batch": item["batch"], "files": item["files"]})
        if not published:
            raise ValueError("No published snapshots")
        merge_observations(spark, root, prefix, dict(published[-1], checkpoints=published[:-1]))
        export_site(spark, VOLUME / "site", prefix)
        return
    sample = re.fullmatch(r"sample-(\d+)", mode)
    if sample:
        mode = "trial"
    if not run.isdigit() or mode not in ("trial", "live"):
        raise ValueError("Expected numeric job run ID and trial or live mode")
    trial = mode == "trial"
    root = VOLUME / ("trials" if trial else "snapshots")
    # The legacy bronze schema points at another project's storage.
    # Keep all managed production tables on Deal Hunter's catalog storage.
    prefix = "dealhunter.trial_" if trial else "dealhunter.live_"
    ledger = prefix + "bronze.completed_batches"
    plan = root / "runs" / f"{run}.json"
    if task == "ingest":
        spark.sql(f"CREATE SCHEMA IF NOT EXISTS {prefix}bronze")
        spark.sql(f"CREATE TABLE IF NOT EXISTS {ledger} (batch STRING, finished TIMESTAMP) USING DELTA")
        if not plan.exists():
            if sample:
                key = "trial-" + sample[1]
                entry = json.loads((root / key / "manifest.json").read_bytes())
                if entry["batch"] != key:
                    raise ValueError("Unexpected sample")
                pending = [entry]
            elif trial:
                pending = [trial_input(root, run)]
            else:
                done = {row.batch for row in spark.table(ledger).collect()}
                pending = []
                for marker in sorted((root / "ready").glob("*.json")):
                    if marker.stem.replace("_", "/") in done:
                        continue
                    manifest = json.loads(marker.read_bytes())
                    if manifest["batch"].replace("/", "_") != marker.stem:
                        raise ValueError("Mismatched snapshot marker")
                    pending.append(manifest)
            plan.parent.mkdir(parents=True, exist_ok=True)
            plan.write_text(json.dumps(pending))
    batches = json.loads(plan.read_bytes())
    for manifest in batches:
        batch = manifest["batch"]
        if not re.fullmatch(r"[0-9a-z/-]+", batch):
            raise ValueError("Invalid batch")
        if task == "ingest":
            ingest(spark, root, prefix, manifest)
            continue
        if task == "transform":
            silver(spark, root, prefix, manifest)
            stage = root / "processed" / batch
            for sql in statements("silver", trial):
                spark.sql(sql.replace("/Volumes/dealhunter/bronze/landing/", f"{stage}/")).collect()
            if not spark.table(prefix + "silver.products").count():
                raise ValueError("Empty Silver catalog")
            continue
        if task != "gold":
            raise ValueError(task)
        if spark.table(ledger).filter(f"batch = '{batch}'").count():
            continue
        stage = root / "processed" / batch
        # Rehydrate each historical Silver snapshot only when draining a backlog.
        for layer in (("silver", "gold") if len(batches) > 1 else ("gold",)):
            for sql in statements(layer, trial):
                spark.sql(sql.replace("/Volumes/dealhunter/bronze/landing/", f"{stage}/")).collect()
        result = spark.sql(f"SELECT count(*) AS n, count(DISTINCT full_id) AS ids FROM {prefix}gold.all_offers_unified").first()
        cards = spark.table(prefix + "gold.product_catalog_cards").count()
        if not cards or not result.n or result.n != result.ids:
            raise ValueError("Gold quality gate failed")
        print(f"Verified {result.n} unique Gold offers and {cards} catalog cards")
        if sample or not trial:
            merge_observations(spark, root, prefix, manifest)
            export_site(spark, root / batch if trial else VOLUME / "site", prefix)
        spark.sql(f"INSERT INTO {ledger} VALUES ('{batch}', current_timestamp())")


if __name__ == "__main__":
    sys.path.insert(0, str(REPO / "pipeline"))
    from pyspark.sql import SparkSession
    main(SparkSession.builder.getOrCreate(), *sys.argv[1:])
