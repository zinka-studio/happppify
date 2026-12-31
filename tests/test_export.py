import csv
import json
import tempfile
import unittest
from pathlib import Path

from happppify import config, export, posts


class ExportTests(unittest.TestCase):
    def test_json_and_csv_hold_every_post(self):
        found = [posts.from_apify({"ownerUsername": "a", "caption": "=1+1 שלום", "likesCount": 3}),
                 posts.from_apify({"ownerUsername": "b", "caption": "x", "likesCount": 4})]
        with tempfile.TemporaryDirectory() as d:
            export.write(found, Path(d) / "2026-01-01")
            data = json.loads((Path(d) / "2026-01-01.json").read_text(encoding="utf-8"))
            with open(Path(d) / "2026-01-01.csv", encoding="utf-8-sig", newline="") as fh:
                table = list(csv.DictReader(fh))
        self.assertEqual([r["author"] for r in data], ["a", "b"])
        self.assertEqual(data[0]["caption"], "=1+1 שלום")
        self.assertEqual(table[0]["caption"], "'=1+1 שלום")

    def test_default_never_needs_apify(self):
        self.assertEqual(config.parse_sources("[accounts]\none\n").settings.source, "official")


if __name__ == "__main__":
    unittest.main()
