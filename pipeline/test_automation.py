import tempfile
import unittest
from unittest.mock import patch, Mock
from pathlib import Path
import pandas as pd
import daily_price_updater as daily
import discover_new as discovery
import landing


class PipelineTests(unittest.TestCase):
    def test_sweep_keeps_checks_and_rotates_on_retry(self):
        from azure.core.exceptions import ResourceNotFoundError
        import json
        with tempfile.TemporaryDirectory() as temp, patch.dict(daily.os.environ, MODE="daily", STORES="dubaiphone",
              DH_SWEEP="1", DH_STAGE_ONLY="true", GITHUB_RUN_ID="1234", GITHUB_RUN_ATTEMPT="1",
              GITHUB_STEP_SUMMARY=temp+"/summary", GITHUB_OUTPUT=temp+"/out"):
            root = Path(temp)
            files = {}
            batch = "2026-12-18/040000-daily-111-1"
            initial = root / "raw.csv"
            initial.write_text("product_handle,sku,variant_id,price_after_discount,scrape_date,scrape_time\nphone,DP-A,1,1550,2020-01-01,10:00:00\nlaptop,DP-B,2,5000,2020-01-02,10:00:00\n")
            manifest = {"batch":batch, "files":{}}
            for store, name in landing.FILES.items():
                manifest["files"][store] = landing.validate(initial)
                files[f"{landing.ROOT}/{batch}/{store}/{name}"] = initial.read_bytes()
            files[landing.LATEST] = json.dumps(manifest).encode()
            def download(name):
                if name not in files:
                    raise ResourceNotFoundError()
                return Mock(readall=lambda:files[name])
            def upload(name, blob, **kw):
                files[name] = blob if isinstance(blob,bytes) else blob.read()
            client = Mock()
            client.download_blob.side_effect = download
            client.upload_blob.side_effect = upload
            page = '<script type="application/ld+json">{"@type":"Product","sku":"DP-A","offers":{"price":1200,"priceCurrency":"EGP","availability":"https://schema.org/InStock"}}</script>'
            with patch.object(landing, "DATA", root/"first"), patch.object(daily.cffi_requests,"Session") as session, patch.object(daily.time,"sleep"):
                session.return_value.get.side_effect = [Mock(status_code=200,text=page),Mock(status_code=429,headers={"Retry-After":"1800"})]
                landing.prepare(client)
                landing.scrape()
                landing.publish(client)
                self.assertIn("dubaiphone | 1 | 1 | 0 | 0", (root/"summary").read_text())
                self.assertTrue(json.loads(files[landing.LATEST])['pending'])
            with patch.object(landing,"DATA",root/"next"), patch.object(daily.cffi_requests,"Session") as session:
                landing.prepare(client)
                landing.scrape()
                landing.publish(client)
                session.assert_not_called()
                self.assertEqual(landing.prices(landing.DATA/landing.FILES['dubaiphone'])[0][2],1200)
                self.assertFalse(any("/ready/" in k for k in files))

    def test_price_queue_reserves_rechecks(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(daily.os.environ,DH_SWEEP="1"):
            book=daily.Attempts(Path(tmp),"noon")
            df=pd.DataFrame({"price_after_discount":[None, None, 3, 4, 5, 6, 7]})
            tasks=[(i,str(i),"") for i in range(7)]
            result=daily.price_queue(book,tasks,df)
            self.assertEqual([item[0] for item in result],[2,3,4,5,0,6,1])
            book.note("2","not_found")
            self.assertNotIn(tasks[2],daily.price_queue(book,tasks,df))

    def test_noon_single_canonical_request_and_no_false_timestamp(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(daily.cffi_requests,"Session") as session, patch.object(daily.time,"sleep"):
            path=Path(tmp)/"sample.csv"
            path.write_text("sku,link,scrape_date,scrape_time,price_after_discount\nAB,https://www.noon.com/egypt-en/AB/p/,2026-11-25,10:00:00,3000\n")
            session.return_value.get.side_effect=[Mock(status_code=404),Mock(status_code=410)]
            self.assertEqual(daily.update_noon(path)["outcomes"]["not_found"],1)
            self.assertEqual(session.return_value.get.call_count,2)
            blocked=Mock(status_code=200)
            blocked.json.return_value={"product":{"sku":"AB","price":3000,"is_buyable":False}}
            session.return_value.get.side_effect=[blocked]
            self.assertEqual(daily.update_noon(path)["outcomes"]["unavailable"],1)
            self.assertEqual(pd.read_csv(path).scrape_date[0],"2026-11-25")

    def test_flush_preserves_history_and_does_not_signal_twice(self):
        import json
        from datetime import datetime, timezone
        now=datetime(2026,12,25,3,tzinfo=timezone.utc)
        with tempfile.TemporaryDirectory() as tmp, patch.object(landing,"DATA",Path(tmp)), patch.object(landing,"prepare"), patch.object(landing,"datetime", wraps=datetime) as clock:
            clock.now.return_value=now
            prior={"batch":"2026-12-25/014510-daily-1-1","pending":True,"checkpoints":[{"batch":"old"}]}
            path=Path(tmp)/"prior.json"
            path.write_text(json.dumps(prior))
            client=Mock()
            landing.flush_pending(client)
            self.assertEqual(client.upload_blob.call_count,2)
            self.assertIn("/ready/",client.upload_blob.call_args_list[0].args[0])
            published=json.loads(client.upload_blob.call_args.args[1])
            self.assertEqual(published["checkpoints"],prior["checkpoints"])
            self.assertFalse(published["pending"])
            self.assertFalse(landing.publication_due(published,now))
            path.write_text(json.dumps(published))
            landing.flush_pending(client)
            self.assertEqual(client.upload_blob.call_count,2)
            self.assertTrue(landing.publication_due(dict(published,pending=True),now.replace(day=26,hour=15)))
            self.assertTrue(landing.publication_due(published,now.replace(day=26,hour=1)))

    def test_publish_interval_survives_midnight_and_checkpoints(self):
        from datetime import datetime, timezone
        now=datetime(2026,12,25,6,tzinfo=timezone.utc)
        for prior in ({"last_signal_at":"2026-12-24T18:00:00+00:00","pending":True,"batch":"2026-12-25/010000-daily-1-1"},
                      {"batch":"2026-12-24/180000-daily-1-1"}):
            self.assertFalse(landing.publication_due(prior,now.replace(hour=5,minute=59)))
            self.assertTrue(landing.publication_due(prior,now))

    def test_queue_remembers_checks_across_runners(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(daily.os.environ,DH_SWEEP="1"):
            book=daily.Attempts(Path(tmp),"amazon")
            book.note("A","blocked")
            book.note("B","unavailable")
            book.note("C","skipped")
            book.finish("amazon",3)
            next_run=daily.Attempts(Path(tmp),"amazon")
            self.assertEqual(next_run.queue(["A","B","C"],str),["C","A"])
            next_run.pause(Mock(headers={"Retry-After":"3600"}))
            self.assertEqual(next_run.queue(["A","B","C"],str),[])

    def test_no_observation_when_only_check_state_changes(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(landing,"DATA",Path(tmp)):
            (Path(tmp)/"amazon.checks").write_text("{}")
            (Path(tmp)/"checks-only").touch()
            client=Mock()
            landing.publish(client)
            client.upload_blob.assert_called_once()
            self.assertTrue(client.upload_blob.call_args.args[0].endswith("recent-checks.json"))

    def test_dubai_product_group_requires_exact_sku(self):
        item={"@type":"Product", "sku":"DP-100-2", "offers":{"price":"3456","priceCurrency":"EGP","availability":"https://schema.org/InStock"}}
        page='<script type="application/ld+json">'+daily.json.dumps({"@type":"ProductGroup","hasVariant":[item]})+'</script>'
        ids={"DP-100-2":"2","DP-100-3":"3"}
        data=daily.dubai_structured_variants(page,ids)
        self.assertEqual(data["variantResolution"]["variantPriceMap"],{"DP-100-2":3456})
        self.assertIsNone(daily.dubai_structured_variants(page.replace("EGP","AED"),ids))
        self.assertIsNone(daily.dubai_structured_variants(page,{"DP-100-3":"3"}))

    def test_counts_separate_fresh_same_new_and_changed(self):
        a=[("a","1",None),("a","1",10),("a","1",15),("a","1",20)]
        b=[("a","2",17),("a","2",10),("a","2",12),("a","1",20)]
        self.assertEqual(landing.price_changes(a,b),(3,1,1))

    def test_unavailable_does_not_refresh_amazon_price(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(daily.cffi_requests,"Session") as sess, patch.object(daily.time,"sleep"):
            path=Path(tmp)/"amazon.csv"
            pd.DataFrame([dict(asin="B000000001",category="Laptops",price_after_discount=7000,scrape_date="2026-11-01")]).to_csv(path,index=False)
            html='<h1 id="productTitle">Example laptop</h1>' + (' ' * 4000) + '<input id="ASIN" value="B000000001"><div id="availability"><span>Currently unavailable.</span></div>'
            sess.return_value.get.return_value=Mock(status_code=200,text=html)
            result=daily.update_amazon(path,workers=1)
            self.assertEqual(result["outcomes"]["unavailable"],1)
            self.assertEqual(result["rows_updated"],0)
            self.assertEqual(pd.read_csv(path).iloc[0].scrape_date,"2026-11-01")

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

    def test_discovery_isolates_timeout_and_respects_rate_limit(self):
        session = Mock()
        session.get.side_effect = [TimeoutError(), Mock(status_code=200, text="OK"), Mock(status_code=429)]
        client = discovery.DiscoverySession("noon", session)
        self.assertEqual(client.get("category").status_code, 599)
        self.assertEqual(client.get("second").status_code, 200)
        self.assertEqual(client.get("third").status_code, 429)
        self.assertTrue(client.stopped)
        client.get("fourth")
        self.assertEqual(session.get.call_count, 3)
        self.assertEqual(discovery.page_json(Mock(**{"json.side_effect": ValueError()})), {})

    def test_noon_discovery_never_substitutes_the_first_variant(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(discovery.cffi_requests,"Session") as session, patch.object(discovery.time,"sleep"), patch.object(discovery,"NOON_TARGETS",[{"category":"Tablets","subcategory":"","url":"https://www.noon.com/egypt-en/tablets/"}]):
            path=Path(tmp)/"noon.csv"
            pd.DataFrame(columns=discovery.NOON_29_COLS).to_csv(path,index=False)
            def response(data):
                return Mock(status_code=200,text="{}",**{"json.return_value":data})
            session.return_value.get.side_effect=[
                response({"hits":[{"sku":"A"},{"sku":"B"}]}),
                response({"product":{"sku":"WRONG","title":"Other","variants":[{"sku":"WRONG","price":123}]}}),
                response({"product":{"sku":"B","title":"Tablet","variants":[{"sku":"B","price":456}]}})]
            self.assertEqual(discovery.discover_and_enrich_noon(path,1,None),1)
            row=pd.read_csv(path).iloc[0]
            self.assertEqual((row.sku,row.price_after_discount),("B",456))

    def test_dubai_reused_id_does_not_change_two_offers(self):
        from merchant import apply_feed
        from datetime import datetime, timezone
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"offers.csv"
            path.write_text("variant_id,sku,scrape_date,scrape_time,price_after_discount,original_price,save,discount_percent\n42,DP-42,,,100,100,0,0\n42,DP-1-42,,,200,200,0,0\n")
            feed=Path(tmp)/"feed.csv"
            data="id,currency,price,original_price,checked_at\n42,EGP,90,100,2026-12-25T01:00:00Z\n"
            now=datetime(2026,12,25,2,tzinfo=timezone.utc)
            feed.write_text(data)
            with self.assertRaises(ValueError):
                apply_feed(path,"dubaiphone",feed,now)
            feed.write_text(data.replace("42,EGP","DP-42,EGP"))
            self.assertEqual(apply_feed(path,"dubaiphone",feed,now),1)
            self.assertEqual(pd.read_csv(path).price_after_discount.tolist(),[90,200])

    def test_catalog_adds_once_and_rejects_wrong_merchant(self):
        from merchant import append_catalog
        from datetime import datetime, timezone
        with tempfile.TemporaryDirectory() as tmp:
            now=datetime(2026,12,25,2,tzinfo=timezone.utc)
            path=Path(tmp)/"offers.csv"
            feed=Path(tmp)/"catalog.csv"
            source=dict(source="Dubai Phone",sku="DP-1",product_handle="phone",variant_id="1")
            pd.DataFrame([source],columns=discovery.SHOP_32_COLS).to_csv(path,index=False)
            row=dict(source,sku="DP-1-2",variant_id="2",link="https://www.dubaiphone.net/en/shop/phone?variant=2",
                     category="Mobile Phones", name="Example",price_after_discount=100,scrape_date="2026-12-25",
                     scrape_time="01:30:00",currency="EGP")
            def write(item):
                pd.DataFrame([item],columns=discovery.SHOP_32_COLS+["currency"]).to_csv(feed,index=False)
            write(row)
            self.assertEqual(append_catalog(path,"dubaiphone",feed,now),1)
            self.assertEqual(append_catalog(path,"dubaiphone",feed,now),0)
            before=path.read_bytes()
            write(dict(row,sku="DP-1-3",variant_id="3",link="https://example.com/"))
            with self.assertRaises(ValueError):
                append_catalog(path,"dubaiphone",feed,now)
            self.assertEqual(path.read_bytes(),before)

    def test_noon_sibling_requires_independent_weekly_confirmation(self):
        from datetime import datetime, timezone
        with tempfile.TemporaryDirectory() as tmp, patch.object(discovery.cffi_requests,"Session") as session, patch.object(discovery.time,"sleep"), patch.object(discovery,"NOON_TARGETS",[]), patch.dict(daily.os.environ,DH_SWEEP="1"):
            root=Path(tmp)
            path=root/"noon.csv"
            row=dict(source="Noon",sku="A12345",parent_sku="A12345",category="Tablets",name="Tablet",link="https://www.noon.com/egypt-en/A12345/p/",price_after_discount=100,scrape_date="2020-01-01",scrape_time="00:00:00",availability="In Stock",price_source="api_v3")
            pd.DataFrame([row],columns=discovery.NOON_29_COLS).to_csv(path,index=False)
            def page(product):
                return Mock(status_code=200,text="{}",**{"json.return_value":{"product":product}})
            session.return_value.get.side_effect=[
                page({"sku":"A12345","price":120,"is_buyable":True,"groups":[{"options":[{"sku":"B12345"}]}]}),
                page({"sku":"B12345","price":240,"title":"Tablet Blue","is_buyable":True})]
            daily.update_noon(path)
            self.assertEqual(len(pd.read_csv(path)),1)
            (root/"noon.hints").write_bytes((root/"noon.checks").read_bytes())
            self.assertEqual(discovery.discover_and_enrich_noon(path,None,None),1)
            data=pd.read_csv(path)
            self.assertEqual(data.price_after_discount.tolist(),[120,240])
            self.assertEqual(data.parent_sku.tolist(),["A12345","A12345"])

    def test_reject_empty_snapshot(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder) / "bad.csv"
            p.write_text("name,price\n")
            with self.assertRaises(ValueError):
                landing.validate(p)


if __name__ == "__main__":
    unittest.main()
