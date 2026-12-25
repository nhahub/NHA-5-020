"""Pull opt-in CSV exports under a separate merchant data agreement."""
import csv
import os
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

import requests

from landing import DATA, FILES
from merchant import apply_feed, append_catalog

DOMAINS = {"amazon": ("amazon.eg",), "noon": ("noon.com", "noon.partners"),
           "dubaiphone": ("dubaiphone.net", "dubaiphone.com")}
LIMIT = 48 * 1024 * 1024


def download(store, url, target):
    parsed = urlsplit(url)
    host = parsed.hostname or ""
    if (parsed.scheme != "https" or parsed.port not in (443, None) or parsed.username is not None
            or parsed.fragment or chr(92) in url or any(c.isspace() for c in url)
            or not any(host == d or host.endswith("." + d) for d in DOMAINS[store])):
        raise ValueError("Unapproved endpoint")
    deadline = time.monotonic() + 90
    with requests.get(url, headers={"Accept": "text/csv"}, stream=True,
                      timeout=(5, 20), allow_redirects=False) as response:
        if response.status_code != 200:
            raise ValueError("Unexpected status")
        with target.open("wb") as out:
            for block in response.iter_content(65536):
                if time.monotonic() > deadline or out.tell() + len(block) > LIMIT:
                    raise ValueError("Feed exceeded limits")
                out.write(block)


def stage(store, mode, url, folder, now):
    daily = mode == "daily"
    suffix = ".feed" if daily else ".catalog.feed"
    target = folder / (store + suffix)
    source = folder / FILES[store]
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        raw = Path(tmp) / "incoming.csv"
        download(store, url, raw)
        with raw.open(encoding="utf-8-sig", newline="") as stream:
            reader = csv.reader(stream, strict=True)
            header = next(reader, [])
            if daily and header != ["id", "currency", "price", "original_price", "checked_at"]:
                raise ValueError("Invalid header")
            if not header or any(len(row) != len(header) for row in reader):
                raise ValueError("Malformed feed")
        # Validate against a disposable copy. Never overwrite the Azure feed on failure.
        check = Path(tmp) / "test.csv"
        check.write_bytes(source.read_bytes())
        update = apply_feed if daily else append_catalog
        if target.exists() and daily:
            update(check, store, target, now)
        count = update(check, store, raw, now)
        if count:
            raw.replace(folder / (store + ".remote" + suffix))
        return count


def main():
    mode = os.environ["MODE"]
    if mode not in ("daily", "weekly"):
        raise ValueError("Invalid mode")
    selected = os.getenv("STORES", "all").lower().replace(" ", "").split(",")
    for store in DOMAINS:
        if "all" not in selected and store not in selected:
            continue
        url = os.getenv("DH_" + store.upper() + "_URL")
        if not url:
            print(f"{store}: no partner URL configured")
            continue
        try:
            n = stage(store, mode, url, DATA, datetime.now(timezone.utc))
            print(f"{store}: {n} new verified partner rows")
            if not n and mode == "daily":
                print(f"::warning::{store} feed contains no newer matched prices")
        except (OSError, ValueError, csv.Error, KeyError, requests.RequestException):
            # Exception strings can include signed URLs.
            print(f"::warning::{store} partner feed unavailable or rejected. Retaining other sources.")


if __name__ == "__main__":
    main()
