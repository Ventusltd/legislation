"""Observe official listing metadata. Source documents and legal status are separate evidence."""
import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import socket
import sys
import tempfile
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin, urlsplit
from urllib.request import Request, urlopen
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent
MAX_RESPONSE = 1_048_576
MAX_ARCHIVE = 64 * 1024 * 1024
ATOM = "{http://www.w3.org/2005/Atom}"
SUBJECT = re.compile(
    r"electric|energy|wind farm|solar|batter|substation|wayleave|easement|"
    r"infrastructure|planning|environment|water|telecommunication|procurement|"
    r"subsid|compulsory purchase|construction|health and safety|data cent", re.I
)


def encode(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode()


def put(path, data, immutable=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    if immutable and path.exists():
        if path.read_bytes() != data:
            raise ValueError(f"immutable object mismatch: {path.name}")
        return
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        tmp.write(data)
    os.replace(tmp.name, path)


def legal_link(url, host):
    parsed = urlsplit(url)
    if parsed.scheme not in ("http", "https") or parsed.netloc not in {host, host.removeprefix("www.")}:
        raise ValueError("non-authoritative listing link")
    return url


def parse(source, body):
    host = urlsplit(source["url"]).netloc
    rows = []
    if source["parser"] == "atom":
        root = ET.fromstring(body)
        if root.tag != ATOM + "feed":
            raise ValueError("unexpected feed type")
        for entry in root.findall(ATOM + "entry"):
            links = [el.get("href") for el in entry.findall(ATOM + "link")
                     if el.get("rel", "alternate") == "alternate" and el.get("href")]
            identity = entry.findtext(ATOM + "id")
            element = entry.find(ATOM + "title")
            title = " ".join("".join(element.itertext()).split()) if element is not None else None
            if not identity or not title:
                raise ValueError("missing Atom id or title")
            instrument = entry.findtext("{http://purl.org/dc/elements/1.1/}identifier")
            locator = legal_link(urljoin(source["url"], links[0] if links else instrument or identity), host)
            kind = source["category"]
            if kind == "legislation_publication":
                if "commencement" in title.lower():
                    kind = "commencement_title_candidate"
                elif "amendment" in title.lower():
                    kind = "amendment_title_candidate"
            rows.append({"identity":identity,"title":title,"url":locator,"kind":kind,
                         "publisher_timestamp":entry.findtext(ATOM + "updated") or entry.findtext(ATOM + "published")})
    else:
        payload = json.loads(body)
        if not isinstance(payload.get("results"), list):
            raise ValueError("unexpected search response")
        for item in payload["results"]:
            if not item.get("link") or not item.get("title"):
                raise ValueError("missing GOV.UK title or link")
            url = legal_link(urljoin(source["url"], item["link"]), host)
            rows.append({"identity":url,"title":item["title"],"url":url,
                         "kind":item.get("content_store_document_type") or source["category"],
                         "publisher_timestamp":item.get("public_timestamp")})
    if len(rows) > 250:
        raise ValueError("listing exceeds entry limit")
    return rows


def fetch(url, previous):
    headers = {"User-Agent":"Ventus-Legislation/1.0 (+https://github.com/Ventusltd/legislation)"}
    for key, header in [("etag","If-None-Match"), ("modified","If-Modified-Since")]:
        if previous.get(key):
            headers[header] = previous[key]
    for attempt in range(2):
        try:
            with urlopen(Request(url, headers=headers), timeout=12) as response:
                if urlsplit(response.geturl()).netloc != urlsplit(url).netloc:
                    raise ValueError("unexpected feed redirect")
                body = response.read(MAX_RESPONSE + 1)
                if len(body) > MAX_RESPONSE:
                    raise ValueError("response exceeds byte budget")
                return 200, response.headers, body
        except HTTPError as exc:
            if exc.code == 304 and previous.get("body_sha256"):
                return 304, {}, b""
            if exc.code not in (500, 502, 503, 504) or attempt == 1 or exc.headers.get("Retry-After"):
                raise
        except (URLError, socket.timeout):
            if attempt == 1:
                raise
        time.sleep(1)


def observe(root, source, previous, getter=fetch):
    if previous.get("url") != source["url"]:
        previous = {}
    code, headers, body = getter(source["url"], previous)
    if code == 304:
        return previous, {"state":"not_modified","response_bytes":0}
    digest = sha256(body).hexdigest()
    current = {**previous, "url":source["url"], "etag":headers.get("ETag"),
               "modified":headers.get("Last-Modified"), "body_sha256":digest}
    if previous.get("body_sha256") == digest:
        return current, {"state":"same_digest","response_bytes":len(body)}
    rows = parse(source, body)
    ids = [sha256(item["identity"].encode()).hexdigest() for item in rows]
    overlap = set(ids).intersection(previous.get("window", []))
    changes = []
    current_versions = {}
    for identity, row in zip(ids, rows):
        if source["filter_subject"] and not SUBJECT.search(row["title"]):
            continue
        data = encode({"source":source["id"], **row})
        version = sha256(data).hexdigest()
        current_versions[identity] = version
        path = root / "objects" / version[:2] / (version + ".json")
        if previous.get("versions", {}).get(identity) != version:
            put(path, data, immutable=True)
            changes.append({"id":identity,"previous_window_version":previous.get("versions",{}).get(identity),
                            "version":version})
    current.update(window=ids, versions=current_versions)
    return current, {"state":"observed","listing_sha256":digest,"response_bytes":len(body),
                     "listed":len(rows),"relevant":len(current_versions),"initial":not previous,
                     "window_gap_possible":bool(previous.get("window")) and not overlap,"changes":changes}


def run(root, sources, stamp, getter=fetch):
    checkpoint = root / "checkpoint.json"
    old = json.loads(checkpoint.read_bytes()) if checkpoint.exists() else {}
    new = dict(old)
    results = {}
    archive_bytes = sum(p.stat().st_size for p in root.rglob("*.json"))
    # Reserve the full bounded attempt before writing any new object.
    reserve = (len(sources) * MAX_RESPONSE * 4) + MAX_RESPONSE
    if archive_bytes + reserve > MAX_ARCHIVE:
        raise ValueError("journal storage watermark reached; retain history and review capacity")
    for source in sources:
        key = source["id"]
        try:
            new[key], results[key] = observe(root, source, old.get(key, {}), getter)
        except (OSError, ValueError, KeyError, ET.ParseError) as exc:
            results[key] = {"state":"failed","error":str(exc)[:200]}
    receipt = {"observed_at":stamp,"sources":results,"evidence_kind":"listing_metadata"}
    name = stamp.replace(":", "-")
    put(root / "receipts" / (name + ".json"), encode(receipt), immutable=True)
    put(checkpoint, encode(new))
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    args = parser.parse_args()
    sources = json.loads((HERE / "sources.json").read_bytes())
    stamp = datetime.now(timezone.utc).isoformat(timespec="microseconds")
    receipt = run(args.archive, sources, stamp)
    print(json.dumps({k:v["state"] for k,v in receipt["sources"].items()}, sort_keys=True))
    return int(any(v["state"] == "failed" for v in receipt["sources"].values()))


if __name__ == "__main__":
    sys.exit(main())
