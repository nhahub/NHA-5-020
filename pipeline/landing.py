"""Isolated download, scrape and publish steps for GitHub Actions."""
import csv
import hashlib
import json
import os
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

FILES = {
    "amazon": "amazon_eg_enriched_products.csv",
    "dream2000": "dream2000_enriched_products.csv",
    "dubaiphone": "dubaiphone_eg_enriched_products.csv",
    "noon": "noon_eg_enriched_products.csv",
}
SAMPLE = os.getenv("GITHUB_REF_NAME") == "codex/daily-sample-10" and os.getenv("GITHUB_EVENT_NAME") == "workflow_dispatch"
DATA = Path("work/raw")
ROOT = "bronze/snapshots"
LATEST = f"{ROOT}/latest.json"


def validate(path):
    with path.open(encoding="utf-8-sig", newline="") as fh:
        csv.field_size_limit(16_000_000)
        rows = csv.reader(fh, strict=True)
        header = next(rows)
        count = 0
        for row in rows:
            if len(row) != len(header):
                raise ValueError(f"Malformed CSV: {path.name}")
            count += 1
        if not count:
            raise ValueError(f"Empty CSV: {path.name}")
    return {"rows": count, "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}


def storage():
    from azure.storage.blob import ContainerClient
    return ContainerClient("https://dealhunter.blob.core.windows.net", "dealhunter",
                           credential=os.environ["BLOB_SAS"].lstrip("?"))


def prepare(client):
    from azure.core.exceptions import ResourceNotFoundError
    DATA.mkdir(parents=True, exist_ok=True)
    try:
        last = json.loads(client.download_blob(LATEST).readall())
    except ResourceNotFoundError as exc:
        if exc.error_code != "BlobNotFound":
            raise
        last = None
    for store, name in FILES.items():
        path = DATA / name
        if last is None:
            shutil.copyfile(Path("transformation") / name, path)
        else:
            blob = f"{ROOT}/{last['batch']}/{store}/{name}"
            path.write_bytes(client.download_blob(blob).readall())
        metadata = validate(path)
        if last and metadata != last["files"][store]:
            raise ValueError(f"Corrupt snapshot: {store}")


def scrape():
    raw = os.environ.get("STORES", "all").lower().strip()
    stores = list(FILES) if raw == "all" else list(dict.fromkeys(s.strip() for s in raw.split(",")))
    if not set(stores) <= FILES.keys():
        raise ValueError("Unknown store")
    if os.environ["MODE"] == "daily":
        from daily_price_updater import run_updates
        summary = run_updates(DATA, stores, limit=10 if SAMPLE else None)
        counts = {s: summary[s]["rows_updated"] for s in stores}
        if not any(counts.values()):
            raise RuntimeError("No prices refreshed")
    else:
        from discover_new import STORE_RUNNERS
        cap = int(os.environ.get("MAX_NEW") or 0)
        if cap < 0:
            raise ValueError("max_new must be positive")
        counts = {s: STORE_RUNNERS[s][1](DATA / FILES[s], max_pages=None, max_new=cap or None)
                  for s in stores}
    print(counts)
    with open(os.environ["GITHUB_OUTPUT"], "a") as out:
        print(f"publish={str(any(counts.values())).lower()}", file=out)


def publish(client):
    if SAMPLE:
        batch = "trial-" + os.environ["GITHUB_RUN_ID"] + os.environ["GITHUB_RUN_ATTEMPT"]
        meta = {s: validate(DATA / name) for s, name in FILES.items()}
        for store, name in FILES.items():
            with (DATA / name).open("rb") as fh:
                client.upload_blob(f"bronze/trials/{batch}/{store}/{name}", fh, overwrite=True)
        client.upload_blob(f"bronze/trials/{batch}/manifest.json",
                           json.dumps({"batch": batch, "files": meta}).encode(), overwrite=True)
        print("Published isolated sample", batch)
        return
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d/%H%M%S")
    batch = f"{stamp}-{os.environ['MODE']}-{os.environ['GITHUB_RUN_ID']}-{os.environ['GITHUB_RUN_ATTEMPT']}"
    meta = {s: validate(DATA / name) for s, name in FILES.items()}
    for store, name in FILES.items():
        with (DATA / name).open("rb") as fh:
            client.upload_blob(f"{ROOT}/{batch}/{store}/{name}", fh, overwrite=True)
    manifest = json.dumps({"batch": batch, "files": meta}).encode()
    client.upload_blob(LATEST, manifest, overwrite=True)
    client.upload_blob(f"{ROOT}/ready/{batch.replace('/', '_')}.json", manifest, overwrite=True)
    print(f"Published {batch}")


if __name__ == "__main__":
    step = sys.argv[1]
    if step == "scrape":
        scrape()
    else:
        {"prepare": prepare, "publish": publish}[step](storage())
