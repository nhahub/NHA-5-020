"""Read only the validated Deal Hunter Gold archive using production OIDC."""
import gzip
import io
import json
import os
import re
import threading
import time
import zipfile

import requests
from flask import Flask, Response, abort, request

app = Flask(__name__)
TENANT = "0bc92751-071a-4e2c-a48b-633206fef374"
CLIENT = "d1d66be5-a40f-47dd-8475-285fd00f1c10"
URL = "https://dealhunter.blob.core.windows.net/dealhunter/bronze/site/site.zip"
lock = threading.Lock()
snapshot = None
expires = 0


def read_archive():
    token = request.headers.get("x-vercel-oidc-token") or os.environ["VERCEL_OIDC_TOKEN"]
    exchange = requests.post("https://oidc.vercel.com/~token", timeout=8,
                             json={"token": token, "aud": "api://AzureADTokenExchange"})
    exchange.raise_for_status()
    auth = requests.post(f"https://login.microsoftonline.com/{TENANT}/oauth2/v2.0/token",
                         timeout=8, data={
        "client_id": CLIENT, "scope": "https://storage.azure.com/.default",
        "grant_type": "client_credentials",
        "client_assertion_type": "urn:ietf:params:oauth:client-assertion-type:jwt-bearer",
        "client_assertion": exchange.json()["token"],
    })
    if not auth.ok:
        app.logger.error("Azure identity error %s", auth.json().get("error_codes"))
    auth.raise_for_status()
    blob = requests.get(URL, timeout=15, headers={
        "Authorization": "Bearer " + auth.json()["access_token"], "x-ms-version": "2023-11-03",
    })
    blob.raise_for_status()
    archive = zipfile.ZipFile(io.BytesIO(blob.content))
    meta = json.loads(archive.read("meta.json"))
    if not meta["total_offers"] or not meta["total_products"]:
        raise ValueError("Empty Gold export")
    # Gold stores the calendar date, not the exact time, of each observation.
    counts = {}
    series = json.loads(archive.read("history/price_history.json"))
    enriched = {}
    dates = {}
    for category in meta["categories"]:
        subset = {}
        for offer in json.loads(archive.read("offers/" + category["slug"] + ".json")):
            if offer["full_id"] in series:
                subset[offer["full_id"]] = series[offer["full_id"]]
            store = counts.setdefault(offer["store"], {"total": 0, "checked": 0})
            store["total"] += 1
            checked = (offer.get("scrape_date") or "")[:10]
            dates[offer["full_id"]] = checked
            if checked == meta["generated_at_utc"][:10] and (offer.get("effective_price") or 0) > 0:
                store["checked"] += 1
        enriched["history/" + category["slug"] + ".json"] = json.dumps(subset, separators=(",", ":")).encode()
    meta["coverage"] = counts
    deals = json.loads(archive.read("hot_deals.json"))
    for deal in deals:
        deal["checked"] = dates.get(deal["full_id"])
    return archive, {**enriched, "meta.json": json.dumps(meta).encode(), "hot_deals.json": json.dumps(deals).encode()}


@app.get("/", defaults={"path": ""})
@app.get("/<path:path>")
def data(path):
    global snapshot, expires
    name = request.args.get("file", path.removeprefix("data/"))
    if not re.fullmatch(r"(?:[a-z_]+/)?[a-z_0-9]+\.json", name):
        abort(404)
    with lock:
        if time.monotonic() >= expires:
            try:
                snapshot = read_archive()
                expires = time.monotonic() + 300
            except Exception:
                app.logger.exception("Cannot refresh Gold archive")
                if snapshot is None:
                    abort(503)
                expires = time.monotonic() + 30
        archive, enriched = snapshot
    try:
        body = enriched[name] if name in enriched else archive.read(name)
    except KeyError:
        abort(404)
    headers = {"Cache-Control": "public, max-age=60, s-maxage=300", "Vary": "Accept-Encoding"}
    if request.accept_encodings["gzip"]:
        body = gzip.compress(body, compresslevel=4)
        headers["Content-Encoding"] = "gzip"
    return Response(body, headers=headers, mimetype="application/json")
