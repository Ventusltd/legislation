"""Check the Bill 176 section index and, optionally, the PDF identity."""
import argparse
import hashlib
import json
from pathlib import Path
from urllib.request import Request, urlopen

HERE = Path(__file__).resolve().parent
TAGS = {"REPD", "grid-connection", "land-access", "storage", "community-benefit", "data"}
FIRST_BODY_PAGE, LAST_BODY_PAGE, LAST_PAGE, OFFSET = 15, 250, 342, 14


def identity(data):
    header = b"blob " + str(len(data)).encode() + b"\0"
    return {
        "bytes": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
        "git_blob_sha1": hashlib.sha1(header + data).hexdigest(),
    }


def verify_identity(data, expected):
    actual = identity(data)
    if any(expected[key] != value for key, value in actual.items()):
        raise ValueError(f"PDF identity mismatch: {actual}")
    return actual


def check_record(record):
    sections = record["sections"]
    if record["bill"]["status"] != "proposed" or record["bill"]["assent_date"] is not None:
        raise ValueError("Bill status must stay proposed until enactment is evidenced")
    numbered = [s["section"] for s in sections if isinstance(s["section"], int)]
    if numbered != sorted(set(numbered)):
        raise ValueError("Section numbers must be unique and ascending")
    for s in sections:
        label = s["section"]
        if not set(s["relevance"]) <= TAGS or not s["relevance"]:
            raise ValueError(f"Unknown or missing relevance tag: {label}")
        if len(s["summary"].split()) > 60:
            raise ValueError(f"Summary over 60 words: {label}")
        if not s["pdf_page"] <= s["pdf_page_end"] <= LAST_PAGE:
            raise ValueError(f"Bad page range: {label}")
        if s["printed_page"] != s["pdf_page"] - OFFSET or s["printed_page_end"] != s["pdf_page_end"] - OFFSET:
            raise ValueError(f"Printed page does not follow the page offset: {label}")
        if isinstance(label, int) and not FIRST_BODY_PAGE <= s["pdf_page"] <= LAST_BODY_PAGE:
            raise ValueError(f"Section outside the Bill body pages: {label}")
        if not s["commencement"].startswith(("On the day", "Two months", "By commencement")):
            raise ValueError(f"Commencement not traced to section 185: {label}")
    return len(sections)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf", type=Path, help="local copy of the introduced Bill PDF")
    parser.add_argument("--online", action="store_true", help="compare with the Parliament-hosted PDF")
    args = parser.parse_args()
    record = json.loads((HERE / "bill-176.json").read_text(encoding="utf-8"))
    doc = record["document"]
    result = {"sections": check_record(record)}
    local = None
    if args.pdf:
        local = args.pdf.read_bytes()
        result["local"] = verify_identity(local, doc)
    if args.online:
        request = Request(doc["url"], headers={"User-Agent": "Ventus-Legislation-Bill176/1"})
        with urlopen(request, timeout=60) as response:
            official = response.read(doc["bytes"] + 1)
        result["official"] = verify_identity(official, doc)
        if local is not None and official != local:
            raise ValueError("Official and local bytes differ")
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
