import json
from pathlib import Path
import unittest


class RegisterTest(unittest.TestCase):
    def test_all_reviewed_repositories_have_pinned_readmes(self):
        rows = json.loads(Path(__file__).with_name("repositories.json").read_bytes())
        self.assertEqual(len({r["repository"] for r in rows}), 10)
        for row in rows:
            self.assertRegex(row["reviewed_commit"], "^[0-9a-f]{40}$")
            self.assertTrue(row["readme"].endswith("/" + row["reviewed_commit"] + "/README.md"))
