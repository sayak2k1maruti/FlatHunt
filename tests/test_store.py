"""Tests for scripts/store.py. Run: python3 -m unittest discover tests"""
import json, os, shutil, subprocess, sys, tempfile, unittest
from datetime import date, timedelta

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STORE = os.path.join(REPO, "scripts", "store.py")
TODAY = date.today().isoformat()


def listing(pid, **kw):
    base = {"portal_id": pid, "title": f"2 BHK {pid}", "locality": "HSR Layout", "bhk": 2, "sqft": 1200, "rent": 35000}
    base.update(kw)
    return base


class StoreTest(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        shutil.copy(os.path.join(REPO, "prefs.example.yaml"), self.root)
        self.run_dir = os.path.join(self.root, "data", "runs", TODAY)
        self.cli("init")
        os.makedirs(self.run_dir, exist_ok=True)

    def tearDown(self):
        shutil.rmtree(self.root)

    def cli(self, *args):
        out = subprocess.run([sys.executable, STORE, *args], capture_output=True, text=True,
                             env={**os.environ, "FLATHUNT_ROOT": self.root}, check=True).stdout
        try:
            return json.loads(out)
        except ValueError:
            return out.strip()

    def scout(self, portal, listings, localities=("HSR Layout",), blocked=False):
        with open(os.path.join(self.run_dir, portal + ".json"), "w") as f:
            json.dump({"portal": portal, "blocked": blocked,
                       "searches": [{"locality": l} for l in localities], "listings": listings}, f)

    def records(self):
        with open(os.path.join(self.root, "data", "listings.jsonl")) as f:
            return {r["uid"]: r for r in map(json.loads, filter(str.strip, f))}

    def test_init_copies_prefs_template(self):
        self.assertTrue(os.path.exists(os.path.join(self.root, "prefs.yaml")))

    def test_merge_parses_indian_money_formats(self):
        self.scout("nobroker", [listing("a", rent="₹32,000", deposit="1.5 L", sqft="1,050"),
                                listing("b", rent="28K")])
        self.cli("merge", self.run_dir)
        r = self.records()
        self.assertEqual(r["nobroker:a"]["rent"], 32000)
        self.assertEqual(r["nobroker:a"]["deposit"], 150000)
        self.assertEqual(r["nobroker:a"]["sqft"], 1050)
        self.assertEqual(r["nobroker:b"]["rent"], 28000)

    def test_cross_portal_duplicate_keeps_rated_primary(self):
        self.scout("nobroker", [listing("a")])
        self.scout("housing", [listing("h", locality="HSR layout", rent=35500, sqft=1210)])
        res = self.cli("merge", self.run_dir)
        self.assertEqual(res["dups"], 1)
        r = self.records()
        self.assertEqual(r["housing:h"]["dup_of"], "nobroker:a")
        self.assertIn("housing:h", r["nobroker:a"]["also_on"])

    def test_rerun_same_day_does_not_rescore(self):
        self.scout("nobroker", [listing("a")])
        self.cli("merge", self.run_dir)
        with open(os.path.join(self.run_dir, "scored_0.json"), "w") as f:
            json.dump([{"uid": "nobroker:a", "score": 70, "why": "ok"}], f)
        self.cli("apply-scores", self.run_dir)
        self.cli("export", self.run_dir)  # leaves batch_*.json in the run dir
        res = self.cli("merge", self.run_dir)  # must ignore the batch files
        self.assertEqual(res["to_score"], 0)

    def test_price_drop_marks_changed_and_rescores(self):
        self.scout("nobroker", [listing("a", rent=40000)])
        self.cli("merge", self.run_dir)
        with open(os.path.join(self.run_dir, "scored_0.json"), "w") as f:
            json.dump([{"uid": "nobroker:a", "score": 70}], f)
        self.cli("apply-scores", self.run_dir)
        self.scout("nobroker", [listing("a", rent=37000)])
        res = self.cli("merge", self.run_dir)
        self.assertEqual(res["changed"], 1)
        self.assertEqual(res["to_score"], 1)
        self.assertEqual([p[1] for p in self.records()["nobroker:a"]["rent_history"]], [40000, 37000])

    def test_unseen_listing_becomes_gone(self):
        self.scout("nobroker", [listing("a"), listing("b")])
        self.cli("merge", self.run_dir)
        path = os.path.join(self.root, "data", "listings.jsonl")
        recs = self.records()
        recs["nobroker:b"]["last_seen"] = (date.today() - timedelta(days=5)).isoformat()
        with open(path, "w") as f:
            f.writelines(json.dumps(r) + "\n" for r in recs.values())
        self.scout("nobroker", [listing("a")])
        self.assertEqual(self.cli("merge", self.run_dir)["gone"], 1)

    def test_blocked_portal_does_not_mark_gone(self):
        self.scout("nobroker", [listing("a")])
        self.cli("merge", self.run_dir)
        path = os.path.join(self.root, "data", "listings.jsonl")
        recs = self.records()
        recs["nobroker:a"]["last_seen"] = (date.today() - timedelta(days=5)).isoformat()
        with open(path, "w") as f:
            f.writelines(json.dumps(r) + "\n" for r in recs.values())
        self.scout("nobroker", [], blocked=True)
        self.assertEqual(self.cli("merge", self.run_dir)["gone"], 0)

    def test_export_hides_filtered_keeps_rejected_and_pins_versions(self):
        self.scout("nobroker", [listing("a"), listing("b"), listing("c")])
        self.cli("merge", self.run_dir)
        with open(os.path.join(self.run_dir, "scored_0.json"), "w") as f:
            json.dump([{"uid": "nobroker:a", "score": 80}, {"uid": "nobroker:b", "score": 0, "why": "Filtered: broker"},
                       {"uid": "nobroker:c", "score": 50}], f)
        self.cli("apply-scores", self.run_dir)
        ratings = os.path.join(self.root, "data", "ratings.json")
        with open(ratings, "w") as f:
            json.dump([{"id": "nobroker_c", "data": {"uid": "nobroker:c", "stars": 1, "status": "reject"}}], f)
        self.cli("apply-ratings", ratings)
        versions = os.path.join(self.run_dir, "versions.json")
        with open(versions, "w") as f:
            json.dump({"nobroker_a": 3, "stale_doc": 2}, f)
        res = self.cli("export", self.run_dir, versions)
        with open(res["batches"][0]) as f:
            writes = {w["doc_id"]: w for w in json.load(f)}
        self.assertNotIn("nobroker_b", writes)                 # filtered: hidden
        self.assertEqual(writes["nobroker_c"]["op"], "set")     # rejected: kept for the Rejected tab
        self.assertEqual(writes["nobroker_a"]["if_version"], 3)
        self.assertEqual(writes["stale_doc"]["op"], "delete")

    def test_examples_and_median(self):
        self.scout("nobroker", [listing("a", rent=30000, sqft=1000), listing("b", rent=40000, sqft=1000)])
        self.cli("merge", self.run_dir)
        m = self.cli("median", "HSR Layout", "2")
        self.assertEqual(m["n"], 2)
        self.assertEqual(m["median_rent"], 35000)


if __name__ == "__main__":
    unittest.main()
