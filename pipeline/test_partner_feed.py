import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import MagicMock, patch

from landing import FILES
from merchant import apply_feed, append_catalog
from partner_feed import stage


class PartnerFeedTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.now = datetime(2026, 12, 25, 1, tzinfo=timezone.utc)
        self.url = "https://feeds.noon.com/test.csv"
        self.path = self.root / FILES["noon"]
        self.path.write_text("source,sku,name,category,link,scrape_date,scrape_time,price_after_discount,original_price,save,discount_percent,price_source\n"
                             "Noon,N1,Tablet,Tablets,https://www.noon.com/egypt-en/N1/p/,2026-12-23,00:30:00,110,110,0,0,api\n")
        self.feed = b"id,currency,price,original_price,checked_at\nN1,EGP,90,100,2026-12-25T00:30:00Z\n"
        self.http = patch("partner_feed.requests.get")
        self.get = self.http.start()
        self.addCleanup(self.http.stop)
        self.response = MagicMock(status_code=200)
        self.response.iter_content.return_value = [self.feed]
        self.get.return_value.__enter__.return_value = self.response

    def test_price_download_and_application(self):
        before = self.path.read_bytes()
        self.assertEqual(stage("noon","daily",self.url,self.root,self.now), 1)
        self.assertEqual(self.path.read_bytes(),before)
        self.assertFalse(self.get.call_args.kwargs["allow_redirects"])
        f = self.root / "noon.remote.feed"
        self.assertEqual(apply_feed(self.path,"noon",f,self.now),1)
        self.assertEqual(apply_feed(self.path,"noon",f,self.now),0)
        self.assertIn("90.0",self.path.read_text())

    def test_azure_price_wins_when_newer(self):
        (self.root/"noon.feed").write_bytes(self.feed.replace(b"00:30",b"00:45"))
        self.assertEqual(stage("noon","daily",self.url,self.root,self.now),0)
        self.assertFalse((self.root/"noon.remote.feed").exists())

    def test_reject_malformed_or_stale(self):
        for data in (b"<html>", self.feed.replace(b"EGP",b"AED"),self.feed.replace(b"12-25",b"12-21"),
                     self.feed.replace(b"N1,",b"N2,"), self.feed.replace(b"N1,EGP",b"N1")):
            self.response.iter_content.return_value = [data]
            try:
                self.assertEqual(stage("noon","daily",self.url,self.root,self.now),0)
            except ValueError:
                pass
            self.assertFalse((self.root/"noon.remote.feed").exists())

    def test_reject_redirects_and_wrong_domains(self):
        for url in ["http://noon.com/x", "https://noon.com.example.org/x", "https://127.0.0.1", "https://noon.com@noon.com/x"]:
            with self.assertRaises(ValueError):
                stage("noon","daily",url,self.root,self.now)
        self.get.assert_not_called()
        for code in (302,403,429):
            self.response.status_code = code
            with self.assertRaises(ValueError):
                stage("noon","daily",self.url,self.root,self.now)
        self.assertEqual(self.get.call_count,3)

    def test_weekly_catalog(self):
        header = self.path.read_text().splitlines()[0]
        self.response.iter_content.return_value = [(header+",currency\nNoon,N2,Tablet Blue,Tablets,https://www.noon.com/egypt-en/N2/p/,2026-12-25,00:30:00,150,150,0,0,merchant,EGP\n").encode()]
        self.assertEqual(stage("noon","weekly",self.url,self.root,self.now),1)
        f = self.root / "noon.remote.catalog.feed"
        self.assertEqual(append_catalog(self.path,"noon",f,self.now),1)
        self.assertEqual(append_catalog(self.path,"noon",f,self.now),0)
