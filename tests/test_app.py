import json
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from tempfile import TemporaryDirectory

from homefinder.listings import read_listings
from homefinder.server import make_server, read_person
from homefinder.store import HomeStore
from tests.helpers import home

ROOT = Path(__file__).parent.parent


class ListingTests(unittest.TestCase):
    def test_the_sample_file_is_clean_and_every_photo_exists(self):
        homes, problems = read_listings(ROOT / "listings.csv")
        self.assertEqual(problems, [])
        for x in homes:
            for photo in [x.photo, *x.more_photos.split()]:
                self.assertTrue((ROOT / "web" / "photos" / photo).is_file(), photo)

    def test_a_bad_row_is_left_out_and_explained(self):
        lines = (ROOT / "listings.csv").read_text(encoding="utf-8").splitlines()
        with TemporaryDirectory() as folder:
            path = Path(folder) / "homes.csv"
            path.write_text("\n".join([lines[0], lines[1], lines[1], lines[2].replace("1875", "lots", 1)]), encoding="utf-8")
            homes, problems = read_listings(path)
        self.assertEqual(len(homes), 1)
        self.assertEqual([p[:6] for p in problems], ["Row 3:", "Row 4:"])


class StoreTests(unittest.TestCase):
    def setUp(self):
        self.store = HomeStore(":memory:")
        self.addCleanup(self.store.close)

    def test_a_price_drop_is_found_by_joining_the_first_and_latest_price(self):
        self.store.record([home(id="a", rent=2_000), home(id="b", rent=1_500)], "2026-12-01")
        self.store.record([home(id="a", rent=1_850), home(id="b", rent=1_600)], "2026-12-08")
        self.assertEqual(self.store.price_drops(), {"a": 150})

    def test_the_same_price_is_stored_once(self):
        for day in ("2026-12-01", "2026-12-02"):
            self.store.record([home()], day)
        self.assertEqual(self.store.db.execute("SELECT COUNT(*) FROM prices").fetchone()[0], 1)

    def test_saving_and_unsaving(self):
        self.store.record([home()], "2026-12-01")
        self.assertTrue(self.store.set_saved("a", True, "2026-12-01"))
        self.assertEqual(self.store.saved_ids(), {"a"})
        self.store.set_saved("a", False, "2026-12-01")
        self.assertEqual(self.store.saved_ids(), set())
        self.assertFalse(self.store.set_saved("nope", True, "2026-12-01"))


class ServerTests(unittest.TestCase):
    def setUp(self):
        self.store = HomeStore(":memory:")
        homes = [home()]
        self.store.record(homes, "2026-12-01")
        self.server = make_server(homes, self.store, port=0)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.address = f"http://127.0.0.1:{self.server.server_port}"
        self.addCleanup(self.store.close)
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)

    def ask(self, path, body=None, kind="application/json"):
        request = urllib.request.Request(self.address + path, data=body, headers={"Content-Type": kind} if body else {})
        try:
            with urllib.request.urlopen(request) as reply:
                return reply.status, reply.read()
        except urllib.error.HTTPError as error:
            with error:
                return error.code, error.read()

    def test_search_returns_a_budget_and_homes(self):
        status, body = self.ask("/api/search?salary=75000")
        answer = json.loads(body)
        self.assertEqual(status, 200)
        self.assertEqual(answer["budget"]["max_rent"], 2_083)
        self.assertEqual(answer["homes"][0]["label"], "Great fit")

    def test_saving_shows_up_in_the_next_search(self):
        self.assertEqual(self.ask("/api/save", b'{"id": "a", "saved": true}')[0], 200)
        self.assertTrue(json.loads(self.ask("/api/search")[1])["homes"][0]["saved"])

    def test_bad_requests_are_refused(self):
        self.assertEqual(self.ask("/api/save", b"not json")[0], 400)
        self.assertEqual(self.ask("/api/save", b'{"id": "zzz", "saved": true}')[0], 404)
        self.assertEqual(self.ask("/api/save", b'{"id": "a", "saved": true}', "text/plain")[0], 404)

    def test_files_outside_the_web_folder_are_not_served(self):
        self.assertEqual(self.ask("/../settings.toml")[0], 404)
        self.assertEqual(self.ask("/")[0], 200)

    def test_strange_numbers_are_kept_in_range(self):
        self.assertEqual(read_person("salary=-5").salary, 0)
        self.assertEqual(read_person("salary=abc").salary, 75_000)
        self.assertEqual(read_person("salary=1e99").salary, 1_000_000)
        self.assertEqual(read_person("salary=inf").salary, 75_000)
