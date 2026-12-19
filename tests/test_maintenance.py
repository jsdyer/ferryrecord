import csv
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from ns_maintenance import histories, publish_maintenance


class MaintenanceTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((ROOT / "web/data/ns-maintenance.json").read_text(encoding="utf-8"))
        self.sources = self.data["sources"]

    def test_original_fleet_totals_and_summary_pages(self):
        series = histories(self.sources)
        self.assertEqual([(s["id"], r["page"], r["orders"], r["cad"], r["hours"])
                          for s, r in series["Fleet"]], [
            ("dz43-h7cb", 6, 220, 1252084, 8778.5),
            ("wnrs-awqj", 7, 250, 1041775, 7788.72),
            ("xgww-c63v", 8, 314, 1092743, 8678.75),
            ("5ke5-sveh", 10, 373, 1560518, 10312.5),
            ("rvxp-x68q", 8, 326, 1371864, 8885),
            ("5vub-qwez", 10, 444, 1826757, 12191),
            ("yfw5-pvz5", 10, 382, 1446222, 10261.5),
        ])
        self.assertEqual(series["Englishtown"][3][1]["page"], 9)
        self.assertEqual(series["Country Harbour"][3][1]["page"], 10)
        self.assertEqual(series["Grand Passage"][-1][1]["vessels"], ["Margaret's Justice"])
        self.assertEqual(series["Spares"][-1][1]["vessels"], ["Joe Casey", "Scotian"])

    def test_detects_gaps_duplicate_services_and_changed_totals(self):
        with self.assertRaises(ValueError):
            histories(self.sources[:-1])
        rows = self.sources[0]["rows"]
        rows.append(rows[0])
        with self.assertRaisesRegex(ValueError, "duplicate"):
            histories(self.sources)
        rows.pop()
        rows[0]["cad"] += 1
        with self.assertRaisesRegex(ValueError, "cad"):
            histories(self.sources)

    def test_static_page_links_and_qualified_download(self):
        with tempfile.TemporaryDirectory() as temp:
            stage = Path(temp)
            folder = stage / "data"
            folder.mkdir()
            (folder / "ns-maintenance.json").write_text(json.dumps(self.data))
            page = publish_maintenance(stage)
            self.assertIn('id="maintenance"', page)
            self.assertIn("time out of service", page)
            self.assertIn("719.5", page)
            self.assertIn("$1,826,757", page)
            self.assertIn('href="../data/ns-maintenance.csv"', page)
            self.assertEqual(page.count("<table>"), 9)
            with (folder / "ns-maintenance.csv").open(encoding="utf-8", newline="") as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual(len(set((r["calendar_year"], r["service"]) for r in rows)), 63)
            self.assertEqual(sum(r["scope"] == "total including spares" for r in rows), 7)
            self.assertEqual(sum(r["scope"] == "pooled spares" for r in rows), 7)
            for row in rows:
                self.assertIn(f'href="{row["pdf"]}#page={row["summary_page"]}"', page)
                self.assertEqual(bool(row["release_note"]), int(row["calendar_year"]) >= 2015)
                self.assertIn("Government of Nova Scotia", row["copyright"])
