import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch
from urllib.error import HTTPError

import track


class TrackerTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.source = json.loads((track.HERE / "sources.json").read_bytes())[2]

    def response(self, title="Energy consultation", link="/government/test"):
        body = {"results":[{"title":title, "link":link, "content_store_document_type":"open_consultation",
                            "public_timestamp":"2026-01-02T12:00:00Z"}]}
        return 200, {"ETag":'"abc"'}, json.dumps(body).encode()

    def run_once(self, stamp, response):
        return track.run(self.root, [self.source], stamp, Mock(return_value=response))["sources"][self.source["id"]]

    def test_versions_and_reversion(self):
        a = self.run_once("a", self.response())
        self.assertTrue(a["initial"])
        b = self.run_once("b", self.response("Revised consultation"))
        c = self.run_once("c", self.response())
        self.assertEqual(b["changes"][0]["previous_window_version"], a["changes"][0]["version"])
        self.assertEqual(c["changes"][0]["version"], a["changes"][0]["version"])
        self.assertEqual(len(list((self.root/"objects").rglob("*.json"))),2)
        self.assertEqual(len(list((self.root/"receipts").glob("*.json"))),3)

    def test_conditional_and_digest(self):
        self.run_once("a", self.response())
        self.assertEqual(self.run_once("b", self.response())["state"],"same_digest")
        self.assertEqual(self.run_once("c", (304,{},b""))["state"],"not_modified")
        error = HTTPError(self.source["url"], 304, "", {}, None)
        with patch.object(track, "urlopen", side_effect=error) as opened:
            result = track.fetch(self.source["url"], {"etag":'"abc"',"body_sha256":"stored"})
            self.assertEqual(result[0], 304)
            self.assertEqual(dict(opened.call_args.args[0].header_items())["If-none-match"], '"abc"')

    def test_malformed_source_preserves_checkpoint(self):
        self.run_once("a", self.response())
        checkpoint = (self.root / "checkpoint.json").read_bytes()
        self.assertEqual(self.run_once("b", (200,{},b"<html>"))["state"],"failed")
        self.assertEqual((self.root / "checkpoint.json").read_bytes(),checkpoint)

    def test_gap_and_bad_url(self):
        self.run_once("a", self.response())
        self.assertTrue(self.run_once("b",self.response(link="/different"))["window_gap_possible"])
        self.assertEqual(self.run_once("c",self.response(link="https://example.com/item"))["state"],"failed")

    def test_budget_preserves_old_receipts(self):
        self.run_once("a", self.response())
        with patch.object(track, "MAX_ARCHIVE", 100), self.assertRaisesRegex(ValueError, "watermark"):
            self.run_once("b", self.response("Changed"))
        self.assertFalse((self.root/"receipts/b.json").exists())

    def test_atom_selects_relevant_legislation(self):
        source = json.loads((track.HERE / "sources.json").read_bytes())[0]
        body = b'<feed xmlns="http://www.w3.org/2005/Atom"><entry><id>http://www.legislation.gov.uk/id/uksi/2020/1</id><title type="xhtml"><div xmlns="http://www.w3.org/1999/xhtml"><span>Electricity Act (Commencement) Order</span> / <span>Gorchymyn</span></div></title></entry><entry><id>http://www.legislation.gov.uk/id/uksi/2020/2</id><title>Bicycles</title></entry></feed>'
        receipt = track.run(self.root, [source], "a", lambda u,p:(200,{},body))
        self.assertEqual(receipt["sources"][source["id"]]["relevant"],1)
        obj = next((self.root / "objects").rglob("*.json"))
        self.assertEqual(json.loads(obj.read_bytes())["kind"],"commencement_title_candidate")

    def test_failures_are_isolated(self):
        other = dict(self.source, id="second", url="https://www.gov.uk/api/other")
        def getter(url, previous):
            if url == self.source["url"]:
                raise OSError("temporarily unavailable")
            return self.response()
        receipt = track.run(self.root, [self.source, other], "one", getter)
        self.assertEqual(receipt["sources"][other["id"]]["state"], "observed")
        self.assertEqual(receipt["sources"][self.source["id"]]["state"], "failed")


if __name__ == "__main__":
    unittest.main()
