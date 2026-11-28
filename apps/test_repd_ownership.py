"""Protect the separation between project lookup, legal collection and app-owned REPD data."""
import json
from pathlib import Path
import unittest
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]


class OwnershipTests(unittest.TestCase):
    def test_tracker_sources_are_legal_publishers(self):
        sources = json.loads((ROOT / "tracking/sources.json").read_bytes())
        for row in sources:
            url = urlparse(row["url"])
            self.assertNotIn("repd", url.geturl().lower())
            self.assertNotIn("renewable-energy-planning-database", url.geturl().lower())
            self.assertNotIn(url.hostname, {"globalgrid2050.com", "ventusltd.github.io"})

    def test_app_reference_contract_has_no_project_partition(self):
        contract = json.loads((ROOT / "apps/pipelinenews/contract.json").read_bytes())
        self.assertRegex(contract["reference"], r"^[1-9][0-9]*$")
        self.assertNotIn("projects", contract)
        self.assertEqual(urlparse(contract["manifest"]).hostname, "globalgrid2050.com")
        self.assertFalse(list((ROOT / "apps").rglob("part-*.json")))
