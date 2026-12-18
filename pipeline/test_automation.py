import tempfile
import unittest
from unittest.mock import patch, Mock
from pathlib import Path
import pandas as pd
import daily_price_updater as daily
import discover_new as discovery
import landing


class PipelineTests(unittest.TestCase):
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
