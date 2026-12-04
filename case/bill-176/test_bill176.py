import copy
import json
import unittest
from pathlib import Path

import verify_bill176 as v

RECORD = json.loads((Path(__file__).resolve().parent / "bill-176.json").read_text(encoding="utf-8"))


class Bill176Index(unittest.TestCase):
    def test_record_is_consistent(self):
        self.assertEqual(v.check_record(RECORD), len(RECORD["sections"]))

    def test_network_chapter_is_indexed(self):
        numbers = {s["section"] for s in RECORD["sections"]}
        self.assertTrue({136, 137, 138, 139, 140, 141, 142, 143, 144, 145} <= numbers)

    def test_enacted_status_is_refused(self):
        record = copy.deepcopy(RECORD)
        record["bill"]["status"] = "enacted"
        with self.assertRaises(ValueError):
            v.check_record(record)

    def test_unknown_tag_is_refused(self):
        record = copy.deepcopy(RECORD)
        record["sections"][0]["relevance"] = ["speculative"]
        with self.assertRaises(ValueError):
            v.check_record(record)

    def test_page_offset_is_enforced(self):
        record = copy.deepcopy(RECORD)
        record["sections"][0]["printed_page"] += 1
        with self.assertRaises(ValueError):
            v.check_record(record)

    def test_identity_mismatch_is_refused(self):
        with self.assertRaises(ValueError):
            v.verify_identity(b"not the bill", RECORD["document"])


if __name__ == "__main__":
    unittest.main()
