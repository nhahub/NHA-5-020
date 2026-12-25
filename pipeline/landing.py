"""Isolated download, scrape and publish steps for GitHub Actions."""
import csv
import hashlib
import json
import os
import shutil
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

FILES = {
    "amazon": "amazon_eg_enriched_products.csv",
    "dream2000": "dream2000_enriched_products.csv",
    "dubaiphone": "dubaiphone_eg_enriched_products.csv",
    "noon": "noon_eg_enriched_products.csv",
}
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
    from azure.identity import AzureCliCredential
    return ContainerClient("https://dealhunter.blob.core.windows.net", "dealhunter",
                           credential=AzureCliCredential())


def coverage(path, now=None):
    from datetime import timedelta
    now = now or datetime.now(timezone.utc)
    total = fresh = 0
    with path.open(encoding="utf-8-sig", newline="") as fh:
        csv.field_size_limit(16_000_000)
        for row in csv.DictReader(fh):
            total += 1
            try:
                checked = datetime.fromisoformat(row["scrape_date"] + "T" + row["scrape_time"] + "+00:00")
                if now - timedelta(hours=24) < checked <= now and float(row["price_after_discount"]) > 0:
                    fresh += 1
            except (KeyError, ValueError, TypeError):
                continue
    return fresh, total


def prepare(client):
    from azure.core.exceptions import ResourceNotFoundError
    DATA.mkdir(parents=True, exist_ok=True)
    try:
        last = json.loads(client.download_blob(LATEST).readall())
    except ResourceNotFoundError as exc:
        if exc.error_code != "BlobNotFound":
            raise
        last = None
    (DATA / "prior.json").write_text(json.dumps(last or {}))
    if os.getenv("DH_SWEEP") or os.getenv("MODE") == "weekly":
        try:
            state = json.loads(client.download_blob(f"{ROOT}/recent-checks.json").readall())
        except ResourceNotFoundError:
            state = {}
        for store in FILES:
            if store in state:
                if os.getenv("MODE") == "weekly":
                    (DATA / f"{store}.hints").write_text(json.dumps(state[store]))
                else:
                    (DATA / f"{store}.checks").write_text(json.dumps(state[store]))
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
        if os.getenv("DH_SWEEP") or os.getenv("MODE") == "weekly":
            suffix = ".catalog" if os.getenv("MODE") == "weekly" else ""
            try:
                feed = client.download_blob(f"{ROOT}/feeds/{store}{suffix}.csv").readall()
                (DATA / f"{store}{suffix}.feed").write_bytes(feed)
            except ResourceNotFoundError:
                pass


def prices(path):
    from decimal import Decimal
    with path.open(encoding="utf-8-sig", newline="") as fh:
        csv.field_size_limit(16_000_000)
        return [(row["scrape_date"], row["scrape_time"],
                 Decimal(row["price_after_discount"]) if row["price_after_discount"] else None)
                for row in csv.DictReader(fh)]


def price_changes(before, after):
    verified = changed = first = 0
    # Daily updates preserve the source row order and do not discover new products.
    for old, new in zip(before, after, strict=True):
        if new[:2] != old[:2] and new[2] is not None and new[2] > 0:
            verified += 1
            if not old[2]:
                first += 1
            elif old[2] != new[2]:
                changed += 1
    return verified, changed, first


def scrape():
    raw = os.environ.get("STORES", "all").lower().strip()
    stores = list(FILES) if raw == "all" else list(dict.fromkeys(s.strip() for s in raw.split(",")))
    if not set(stores) <= FILES.keys():
        raise ValueError("Unknown store")
    if os.environ["MODE"] == "daily":
        from daily_price_updater import run_updates
        from merchant import apply_feed
        before = {store: prices(DATA / FILES[store]) for store in stores}
        for store in stores:
            for feed in (DATA / f"{store}.feed", DATA / f"{store}.remote.feed"):
                if not feed.exists():
                    continue
                try:
                    apply_feed(DATA / FILES[store], store, feed, datetime.now(timezone.utc))
                except (ValueError, KeyError, csv.Error):
                    print(f"::warning::{store}: invalid merchant file, keeping previous prices")
        summary = run_updates(DATA, stores)
        counts = {}
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as report:
            print("Store | Checked within 24h | Total | Stale or missing\n---|---|---|---", file=report)
            checked = offered = 0
            for store, name in FILES.items():
                fresh, total = coverage(DATA / name)
                print(f"{store} | {fresh} | {total} | {total-fresh}", file=report)
                checked += fresh
                offered += total
                if fresh < total:
                    print(f"::warning::{store}: {total-fresh}/{total} offers stale or missing")
            print(f"All | {checked} | {offered} | {offered-checked}", file=report)
            print(f"24h price coverage: {checked}/{offered}")
            print("\nStore | Verified now | Changed | Newly priced | Same price\n---|---|---|---|---", file=report)
            for store in stores:
                n, diff, first = price_changes(before[store], prices(DATA / FILES[store]))
                counts[store] = n
                print(f"{store} | {n} | {diff} | {first} | {n-diff-first}", file=report)
            print("\nPage outcomes (a page can cover multiple variants)\n", file=report)
            for store in stores:
                print(f"- {store}  {summary[store].get('outcomes', 'check failed')}", file=report)
    else:
        from discover_new import STORE_RUNNERS
        cap = int(os.environ.get("MAX_NEW") or 0)
        if cap < 0:
            raise ValueError("max_new must be positive")
        from concurrent.futures import ThreadPoolExecutor, as_completed
        def discover(store):
            path = DATA / FILES[store]
            candidate = path.with_suffix(".pending.csv")
            from merchant import append_catalog
            imported = 0
            for catalog in (DATA / f"{store}.catalog.feed", DATA / f"{store}.remote.catalog.feed"):
                if not catalog.exists() or cap:
                    continue
                try:
                    imported += append_catalog(path, store, catalog, datetime.now(timezone.utc))
                    print(f"{store}: {imported} new merchant variants")
                except (ValueError, KeyError, csv.Error):
                    print(f"::warning::{store} catalog rejected. Keeping existing data.")
            shutil.copyfile(path, candidate)
            try:
                added = STORE_RUNNERS[store][1](candidate, int(os.getenv("DH_DISCOVERY_PAGES", "0")) or None, cap or None)
            except Exception:
                if not imported:
                    raise
                print(f"::warning::{store} web discovery failed. Retaining merchant variants.")
                return imported
            if added > 0:
                if validate(candidate)["rows"] != validate(path)["rows"] + added:
                    raise ValueError("Discovery row count mismatch")
                candidate.replace(path)
            return added + imported
        counts = {}
        with ThreadPoolExecutor(max_workers=4) as pool:
            futures = {pool.submit(discover, s): s for s in stores}
            for future in as_completed(futures):
                s = futures[future]
                try:
                    counts[s] = future.result()
                except Exception as exc:
                    print(f"::warning::{s} discovery failed ({type(exc).__name__})")
                    counts[s] = -1
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as report:
            print("\nStore | New variants | Discovery result\n---|---|---", file=report)
            for store, n in counts.items():
                print(f"{store} | {n if n >= 0 else '-'} | {'failed' if n < 0 else 'see HTTP checks above'}", file=report)
        if all(v < 0 for v in counts.values()):
            raise RuntimeError("Every discovery source failed")
    print(counts)
    for store, n in counts.items():
        if n < 0 or (os.environ["MODE"] == "daily" and n == 0):
            print(f"::warning::{store}: no confirmed update. Keeping prior data.")
    with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as report:
        print("Store | Confirmed rows\n---|---", file=report)
        for store, n in counts.items():
            print(f"{store} | {n if n >= 0 else 'failed'}", file=report)
    with open(os.environ["GITHUB_OUTPUT"], "a") as out:
        changed = any(n > 0 for n in counts.values())
        pending = json.loads((DATA / "prior.json").read_text()).get("pending", False)
        flush = os.environ["MODE"] == "daily" and not stage_only() and pending
        save_checks = os.environ["MODE"] == "daily" and any(DATA.glob("*.checks"))
        if save_checks and not changed and not flush:
            (DATA / "checks-only").touch()
        print(f"publish={str(changed or flush or save_checks).lower()}", file=out)
        if not changed and os.environ["MODE"] == "daily" and not flush:
            print("::warning::No new prices in this sweep. Previous snapshot retained.")


def stage_only():
    if os.getenv("GITHUB_EVENT_NAME") != "schedule" or os.getenv("MODE") != "daily":
        return os.environ.get("DH_STAGE_ONLY", "false").lower() == "true"
    # Freeze the decision across scrape and publish even when crossing midnight.
    decision = DATA / "stage-only.json"
    if not decision.exists():
        prior = json.loads((DATA / "prior.json").read_text())
        now = datetime.now(timezone.utc)
        decision.write_text(json.dumps(not publication_due(prior, now)))
    return json.loads(decision.read_text())


def publication_due(prior, now):
    if prior.get("last_signal_at"):
        return now - datetime.fromisoformat(prior["last_signal_at"]) >= timedelta(hours=12)
    # Transition from day-only manifests. Use the known batch time when available.
    if not prior.get("pending") and prior.get("batch"):
        try:
            stamp = datetime.strptime(prior["batch"][:17], "%Y-%m-%d/%H%M%S")
            return now - stamp.replace(tzinfo=timezone.utc) >= timedelta(hours=12)
        except ValueError:
            pass
    last = prior.get("last_signal_date")
    if not last and not prior.get("pending"):
        last = prior.get("batch", "")[:10]
    return not last or last < now.date().isoformat()


def flush_pending(client):
    """Signal a validated, already collected snapshot without another store sweep."""
    prepare(client)
    prior = json.loads((DATA / "prior.json").read_text())
    now = datetime.now(timezone.utc)
    if not prior.get("pending") or not publication_due(prior, now):
        print("No pending publication due.")
        return
    if prior["batch"][:10] != now.date().isoformat():
        print("Waiting for today's first sweep.")
        return
    prior.update(pending=False, last_signal_date=now.date().isoformat(), last_signal_at=now.isoformat())
    manifest = json.dumps(prior).encode()
    client.upload_blob(f"{ROOT}/ready/{prior['batch'].replace('/', '_')}.json", manifest, overwrite=True)
    client.upload_blob(LATEST, manifest, overwrite=True)
    print(f"Published {prior['batch']} from pending checkpoint")


def publish(client):
    checks = {s: json.loads((DATA / f"{s}.checks").read_text()) for s in FILES
              if (DATA / f"{s}.checks").exists()}
    if checks:
        client.upload_blob(f"{ROOT}/recent-checks.json", json.dumps(checks).encode(), overwrite=True)
    if (DATA / "checks-only").exists():
        print("Saved page outcomes only. No new observations.")
        return
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d/%H%M%S")
    batch = f"{stamp}-{os.environ['MODE']}-{os.environ['GITHUB_RUN_ID']}-{os.environ['GITHUB_RUN_ATTEMPT']}"
    meta = {s: validate(DATA / name) for s, name in FILES.items()}
    for store, name in FILES.items():
        with (DATA / name).open("rb") as fh:
            client.upload_blob(f"{ROOT}/{batch}/{store}/{name}", fh, overwrite=True)
    prior = DATA / "prior.json"
    last = json.loads(prior.read_text()) if prior.exists() else {}
    checkpoints = []
    if last.get("pending"):
        checkpoints = [*last.get("checkpoints", []), {"batch": last["batch"], "files": last["files"]}]
    last_at = last.get("last_signal_at")
    if not last_at and not last.get("pending") and last.get("batch"):
        try:
            stamp_prev = datetime.strptime(last["batch"][:17], "%Y-%m-%d/%H%M%S")
            last_at = stamp_prev.replace(tzinfo=timezone.utc).isoformat()
        except ValueError:
            pass
    last_signal = last.get("last_signal_date")
    if not last_signal and not last.get("pending"):
        last_signal = last.get("batch", "")[:10]
    if not stage_only():
        last_signal = stamp[:10]
        last_at = datetime.now(timezone.utc).isoformat()
    manifest = json.dumps({"last_signal_at": last_at, "last_signal_date": last_signal, "batch": batch, "files": meta, "pending": stage_only(),
                           "checkpoints": checkpoints}).encode()
    if stage_only():
        client.upload_blob(LATEST, manifest, overwrite=True)
        print(f"Checkpoint saved {batch}")
        return
    client.upload_blob(f"{ROOT}/ready/{batch.replace('/', '_')}.json", manifest, overwrite=True)
    client.upload_blob(LATEST, manifest, overwrite=True)
    print(f"Published {batch}")


if __name__ == "__main__":
    step = sys.argv[1]
    if step == "scrape":
        scrape()
    else:
        {"prepare": prepare, "publish": publish, "flush": flush_pending}[step](storage())
