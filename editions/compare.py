"""Compare exact publisher editions of one addressed CLML provision."""
from datetime import date
import hashlib
import json
from pathlib import Path
from urllib.parse import urlsplit
import xml.etree.ElementTree as ET

DC = "{http://purl.org/dc/elements/1.1/}"
CLML = "{http://www.legislation.gov.uk/namespaces/legislation}"


def digest(body):
    return hashlib.sha256(body).hexdigest()


def read_edition(path, expected):
    raw = path.read_bytes()
    if digest(raw) != expected:
        raise ValueError("Edition digest mismatch")
    root = ET.fromstring(raw)
    identifier = root.findtext(".//" + DC + "identifier")
    if not identifier:
        raise ValueError("Missing publisher identifier")
    uri = urlsplit(identifier)
    if uri.hostname != "www.legislation.gov.uk" or uri.query or uri.fragment:
        raise ValueError("Unrecognised publisher identifier")
    provision, edition = uri.path.rsplit("/", 1)
    if edition not in ("enacted", "made"):
        date.fromisoformat(edition)
    nodes = [n for n in root.iter() if n.get("DocumentURI") == identifier and n.get("IdURI")]
    if len(nodes) != 1 or urlsplit(nodes[0].get("IdURI")).path != "/id" + provision:
        raise ValueError("Edition lacks a unique matching provision")
    # Keep inline amendments and editorial marks as supplied by the publisher.
    lines = [" ".join("".join(n.itertext()).split()) for n in nodes[0].iter(CLML + "Text")]
    if not lines:
        raise ValueError("Empty provision")
    return {"provision": provision, "edition": edition, "url": identifier.replace("http:", "https:", 1),
            "sha256": expected, "text_blocks": lines}


def compare(before, after):
    import difflib
    if before["provision"] != after["provision"] or before["edition"] == after["edition"]:
        raise ValueError("Comparison requires one provision and distinct editions")
    a, b = before["text_blocks"], after["text_blocks"]
    changes = [{"operation": op, "old_blocks": [i, j], "new_blocks": [k, m]}
               for op, i, j, k, m in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes() if op != "equal"]
    return {"provision": before["provision"], "editions": [before["edition"], after["edition"]],
            "source_sha256": [before["sha256"], after["sha256"]], "changed_block_ranges": changes,
            "block_numbering": "zero-based, end-exclusive", "applicability": "requires separate legal evidence"}


def replay(source_directory=None):
    base = Path(__file__).resolve().parent
    manifest = json.loads((base / "manifest.json").read_text())
    editions = []
    for row in manifest["snapshots"]:
        projection = row["projection"]
        if source_directory is not None:
            raw = read_edition(source_directory / (projection["edition"] + ".xml"), row["sha256"])
            raw["text_blocks"] = [digest(line.encode()) for line in raw["text_blocks"]]
            if raw != projection:
                raise ValueError("Projection differs from publisher evidence")
        editions.append(projection)
    return [compare(a, b) for a, b in zip(editions, editions[1:])]


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-directory", type=Path)
    print(json.dumps(replay(parser.parse_args().source_directory), indent=2))
