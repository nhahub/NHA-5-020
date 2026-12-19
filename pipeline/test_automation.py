import tempfile
import unittest
from unittest.mock import patch, Mock
from pathlib import Path
import pandas as pd
import daily_price_updater as daily
import discover_new as discovery
import landing


class PipelineTests(unittest.TestCase):
    def test_history_preserves_intraday_points_and_deduplicates_retries(self):
        from process_snapshot import merge_observations
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            batches = []
            for n in range(2):
                batch = f"2026-12-19/{n}00000-daily-7-1"
                files = {}
                for store, name in landing.FILES.items():
                    path = root/batch/store/name
                    path.parent.mkdir(parents=True)
                    path.write_text(f"sku,variant_id,asin,price_after_discount,scrape_date,scrape_time\nA,A,A,100,2026-12-19,0{n}:01:00\nB,B,B,200,,\n")
                    files[store]=landing.validate(path)
                batches.append({"batch":batch,"files":files})
            spark = Mock()
            merge_observations(spark, root, "dealhunter.live_", dict(batches[1], checkpoints=batches))
            points = spark.createDataFrame.call_args.args[0]
            self.assertEqual(len(points), 8)
            self.assertEqual(len(set(points)), 8)

    def test_merchant_price_matches_exact_variant_only(self):
        from merchant import apply_feed
        from datetime import datetime, timezone
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "dp.csv"
            path.write_text("variant_id,scrape_date,scrape_time,original_price,price_after_discount,save,discount_percent\n1,,,100,100,0,0\n2,,,100,100,0,0\n")
            feed = Path(tmp) / "prices.csv"
            feed.write_text("id,currency,price,original_price,checked_at\n1,EGP,80,100,2026-12-19T07:00:00Z\n2,EGP,90,100,2026-12-16T08:00:00Z\n")
            now = datetime(2026,12,19,8,tzinfo=timezone.utc)
            self.assertEqual(apply_feed(path, "dubaiphone", feed, now), 1)
            self.assertEqual(apply_feed(path, "dubaiphone", feed, now), 0)
            self.assertEqual(pd.read_csv(path).price_after_discount.tolist(), [80, 100])

    def test_stale_rows_first(self):
        df = pd.DataFrame({"scrape_date": ["2020-04-01", daily.now_stamp()[0], "2019-01-01", ""],
                           "scrape_time": ["04:00:00", daily.now_stamp()[1], "01:00:00", ""]})
        with patch.dict(daily.os.environ, DH_SWEEP="1"):
            self.assertEqual(daily.due_indices(df), [3, 2, 0])

    def test_checkpoint_and_daily_publication(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(landing, "DATA", Path(tmp)), patch.dict(
            daily.os.environ, DH_STAGE_ONLY="true", MODE="daily", GITHUB_RUN_ID="5", GITHUB_RUN_ATTEMPT="1"):
            for name in landing.FILES.values():
                (Path(tmp) / name).write_text("id,price\n1,2\n")
            blob = Mock()
            landing.publish(blob)
            self.assertEqual(blob.upload_blob.call_count, 5)
            self.assertTrue(daily.json.loads(blob.upload_blob.call_args.args[1])["pending"])
            blob.reset_mock()
            daily.os.environ["DH_STAGE_ONLY"] = "false"
            landing.publish(blob)
            self.assertIn("/ready/", blob.upload_blob.call_args_list[-2].args[0])
            self.assertFalse(daily.json.loads(blob.upload_blob.call_args.args[1])["pending"])

    def test_dubai_stops_on_rate_limit(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "dp.csv"
            path.write_text("product_handle,variant_id,price_after_discount\na,1,100\nb,2,200\n")
            with patch.object(daily.cffi_requests, "Session") as session, patch.object(daily.time, "sleep"):
                session.return_value.get.return_value.status_code = 429
                result = daily.update_dubaiphone(path)
                self.assertEqual(result["rows_updated"], 0)
                session.return_value.get.assert_called_once()
            self.assertEqual(pd.read_csv(path).price_after_discount.tolist(), [100, 200])

    def test_failed_store_does_not_publish_partial_data(self):
        def broken(path, limit):
            path.write_text("partial")
            raise TimeoutError

        def success(path, limit):
            path.write_text("new")
            return {"rows_updated": 1}

        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            stores = {"bad": ("a.csv", broken), "good": ("b.csv", success)}
            for name, _ in stores.values():
                (root / name).write_text("old")
            with patch.object(daily, "STORE_FILES", stores):
                result = daily.run_updates(root, list(stores))
            self.assertEqual(result["bad"]["rows_updated"], 0)
            self.assertEqual((root / "a.csv").read_text(), "old")
            self.assertEqual((root / "b.csv").read_text(), "new")

    def test_only_identical_noon_sku_and_egp(self):
        html = '<script type="application/ld+json">{"@type":"Product","sku":"X1","offers":{"price":"1250","priceCurrency":"EGP","availability":"https://schema.org/InStock"}}</script>'
        self.assertEqual(daily.noon_structured_offer(html, "X1")["price"], 1250)
        self.assertIsNone(daily.noon_structured_offer(html, "X2"))
        self.assertIsNone(daily.noon_structured_offer(html.replace("EGP", "AED"), "X1"))

    def test_known_handle_unseen_variant_and_new_product(self):
        def page(url, **kwargs):
            r = Mock(status_code=200, text='<a href="/products/phone">A</a><a href="/products/tablet">B</a>')
            if url.endswith(".js"):
                r.text = "{}"
                ids = [1, 2] if url.endswith("phone.js") else [3, 4]
                r.json.return_value = {"title":"Device","variants":[{"id":i,"price":123000,"sku":str(i)} for i in ids]}
            return r

        with tempfile.TemporaryDirectory() as folder, patch.object(discovery.cffi_requests, "Session") as session, patch.object(discovery.time, "sleep"):
            session.return_value.get.side_effect = page
            path = Path(folder) / "data.csv"
            pd.DataFrame([{"product_handle":"phone","variant_id":"1","price_after_discount":999}], columns=discovery.SHOP_32_COLS).to_csv(path,index=False)
            self.assertEqual(discovery.discover_and_enrich_dream2000(path, 1, None), 3)
            self.assertEqual(discovery.discover_and_enrich_dream2000(path, 1, None), 0)
            frame = pd.read_csv(path)
            self.assertEqual(set(frame.variant_id), {1,2,3,4})
            self.assertEqual(frame.iloc[0].price_after_discount, 999)

    def test_reject_empty_snapshot(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder) / "bad.csv"
            p.write_text("name,price\n")
            with self.assertRaises(ValueError):
                landing.validate(p)


if __name__ == "__main__":
    unittest.main()
