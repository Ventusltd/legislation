"""Verify the original repository PDF and optionally compare Parliament's bytes."""
import argparse
import hashlib
import json
from pathlib import Path
from urllib.request import Request, urlopen

HERE = Path(__file__).resolve().parent


def identity(data):
    header = b"blob " + str(len(data)).encode() + b"\0"
    return {
        "bytes": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
        "git_blob_sha1": hashlib.sha1(header + data).hexdigest(),
    }


def verify(data, expected):
    actual = identity(data)
    if any(expected[key] != value for key, value in actual.items()):
        raise ValueError(f"PDF identity mismatch: {actual}")
    return actual


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repository", type=Path, default=HERE.parent)
    parser.add_argument("--online", action="store_true")
    args = parser.parse_args()
    doc = json.loads((HERE / "ia6.json").read_text())["document"]
    local = (args.repository / doc["repository_file"]).read_bytes()
    result = {"repository": verify(local, doc)}
    if args.online:
        request = Request(doc["url"], headers={"User-Agent": "Ventus-Legislation-IA6/1"})
        with urlopen(request, timeout=30) as response:
            official = response.read(doc["bytes"] + 1)
        result["official"] = verify(official, doc)
        if official != local:
            raise ValueError("Official and repository bytes differ")
        result["identical"] = True
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
