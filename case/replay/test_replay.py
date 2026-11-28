"""Offline regressions; the full historical Act is fetched only for benchmark replay."""
import copy
import json
from pathlib import Path
import unittest
from unittest.mock import patch
from tempfile import TemporaryDirectory

import replay


class ReplayTests(unittest.TestCase):
    def test_canonical_fixture_without_expected_answers(self):
        case, question, _ = replay.fixtures()
        for derived in ('result', 'reason', 'unknowns'):
            del case[derived]
        full = replay.full_evidence(case, question)
        self.assertEqual(full, replay.selective_evidence(case, question))
        self.assertEqual(full['finding'], 'insufficient_evidence')
        self.assertEqual(full['missing_for_land_rights'], ['assessed licence', 'grant', 'signed easement'])

    def test_changed_evidence_refused_by_each_arm(self):
        case, question, _ = replay.fixtures()
        changed = copy.deepcopy(case)
        changed['facts'][1] = changed['facts'][1].replace('signed easement, ', '')
        for read in (replay.full_evidence, replay.selective_evidence):
            with self.assertRaises(ValueError):
                read(changed, question)
            with self.assertRaises(ValueError):
                read(case, {**question, 'evidence': {'signed easement': 'new'}})

    def test_changed_artifact_refused_before_cache_use(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp, 'changed.json')
            path.write_bytes(replay.CASE.read_bytes() + b' ')
            with patch.object(replay, 'CASE', path), self.assertRaises(ValueError):
                replay.fixtures()

    def test_missing_and_ambiguous_dated_provision(self):
        item = b'<p DocumentURI="one">first</p>'
        self.assertEqual(item, replay.full_scan(b'<a>' + item + b'</a>', 'one'))
        for payload in (b'<a/>', b'<a>' + 2 * item + b'</a>'):
            with self.assertRaises(ValueError):
                replay.full_scan(payload, 'one')

    def test_wrong_edition_or_bytes_rejected(self):
        with self.assertRaises(ValueError):
            replay.verify(b'other edition', replay.XML_SHA)
        with self.assertRaises(ValueError):
            replay.verify(b'changed passage', replay.FRAGMENT_SHA)
        with self.assertRaises(ValueError):
            replay.full_scan(b'<p DocumentURI="one">first</p>', 'other')

    def test_receipt_scope(self):
        receipt = json.loads(Path(replay.__file__).with_name('receipt.json').read_text())
        self.assertEqual(receipt['pointer_only'], {'pipeline_news_release': '202611232245', 'repd_reference': '12588'})
        self.assertEqual(receipt['result']['applicability'], 'unassessed')
        self.assertEqual(receipt['source_sha256'], replay.XML_SHA)
        self.assertEqual(receipt['passage_sha256'], replay.FRAGMENT_SHA)


if __name__ == '__main__':
    unittest.main()
