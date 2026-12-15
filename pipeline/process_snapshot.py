"""Run as a Databricks Git task with one concurrent run."""
import hashlib
import json
import os
import re
import shutil
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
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


def statements():
    silver = "\n".join(cells("silver_database/silver_database.ipynb"))
    gold = (REPO / "gold_layer/create_dealhunter_gold_db.sql").read_text(encoding="utf-8-sig")
    for script in (silver, gold):
        lines = [line for line in script.splitlines() if not line.lstrip().startswith("--")]
        for part in "\n".join(lines).split(";"):
            sql = part.strip()
            if not sql or sql.upper().startswith(("LIST ", "SELECT ")):
                continue
            if not sql.upper().startswith(("USE ", "CREATE ", "ALTER ", "MERGE ")):
                raise ValueError(f"Unexpected statement {sql[:80]}")
            yield sql


def process(spark, marker):
    manifest = json.loads(marker.read_bytes())
    batch = manifest["batch"]
    if not re.fullmatch(r"\d{4}-\d\d-\d\d/\d{6}-(daily|weekly)-\d+-\d+", batch):
        raise ValueError("Invalid snapshot path")
    if set(manifest["files"]) != STORES or marker.stem != batch.replace("/", "_"):
        raise ValueError("Invalid manifest")
    from pyspark.sql import functions as F
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        for store in sorted(STORES):
            source, = (VOLUME / "snapshots" / batch / store).glob("*.csv")
            meta = manifest["files"][store]
            if hashlib.sha256(source.read_bytes()).hexdigest() != meta["sha256"]:
                raise ValueError(f"Checksum failed: {store}")
            df = (spark.read.options(header=True, multiLine=True, escape='"', mode="FAILFAST")
                  .csv(str(source)).withColumn("_batch", F.lit(batch))
                  .withColumn("_ingested_at", F.current_timestamp()))
            if df.count() != meta["rows"] or not meta["rows"]:
                raise ValueError(f"Invalid row count: {store}")
            (df.write.format("delta").mode("overwrite").option("replaceWhere", f"_batch = '{batch}'")
             .option("mergeSchema", "true").saveAsTable(f"dealhunter.bronze.raw_{store}"))
            # Keep original CSV quoting and types for the existing pandas notebooks.
            shutil.copyfile(source, work / source.name)
        stage = VOLUME / "processed" / batch
        stage.mkdir(parents=True, exist_ok=True)
        for output in transform(work):
            shutil.copyfile(output, stage / output.name)
        for sql in statements():
            spark.sql(sql.replace("/Volumes/dealhunter/bronze/landing/", f"{stage}/")).collect()
        spark.sql(f"INSERT INTO dealhunter.bronze.completed_batches VALUES ('{batch}', current_timestamp())")


def main(spark):
    spark.sql("CREATE TABLE IF NOT EXISTS dealhunter.bronze.completed_batches "
              "(batch STRING, finished TIMESTAMP) USING DELTA")
    done = {row.batch for row in spark.table("dealhunter.bronze.completed_batches").collect()}
    for marker in sorted((VOLUME / "snapshots/ready").glob("*.json")):
        if marker.stem.replace("_", "/") not in done:
            process(spark, marker)


if __name__ == "__main__":
    from pyspark.sql import SparkSession
    main(SparkSession.builder.getOrCreate())
