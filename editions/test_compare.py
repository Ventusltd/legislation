import json
from pathlib import Path
import unittest

from compare import compare, read_edition, replay


class EditionTests(unittest.TestCase):
    def test_real_historical_editions(self):
        expected = json.loads(Path(__file__).with_name("receipt.json").read_bytes())
        self.assertEqual(replay(), expected)
        self.assertEqual(expected[0]["changed_block_ranges"], [])
        self.assertEqual(len(expected[1]["changed_block_ranges"]), 3)

    def test_reject_changed_input(self):
        with self.assertRaisesRegex(ValueError, "digest"):
            read_edition(Path(__file__).with_name("manifest.json"), "0" * 64)

    def test_reject_unrelated_provisions(self):
        with self.assertRaisesRegex(ValueError, "one provision"):
            compare({"provision": "/A"}, {"provision": "/B"})
