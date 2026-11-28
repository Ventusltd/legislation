"""Replay one canonical partition, select one project identity and discard its fields."""
from hashlib import sha256
import json
from pathlib import Path
from urllib.parse import urlencode, urljoin
from urllib.request import urlopen


def verified_json(url, digest):
    with urlopen(url, timeout=30) as response:
        body = response.read(4_000_001)
    if len(body) > 4_000_000 or sha256(body).hexdigest() != digest:
        raise ValueError(f"Canonical source size or digest changed: {url}")
    return json.loads(body)


def replay():
    spec = json.loads(Path(__file__).with_name("contract.json").read_text())
    manifest = verified_json(spec["manifest"], spec["manifest_sha256"])
    partition, = [p for p in manifest["project_partitions"] if p["path"] == spec["reference_partition"]]
    if partition["sha256"] != spec["partition_sha256"]:
        raise ValueError("Unexpected partition digest")
    data = verified_json(urljoin(spec["edition_url"], partition["path"]), partition["sha256"])
    row, = [p for p in data["projects"] if p["repd_ref"] == spec["reference"]]
    if data["schema"] != spec["partition_schema"] or row["gg_project_id"] != "GG2050-REPD-" + row["repd_ref"]:
        raise ValueError("Unexpected source schema or record identity")
    if not set(spec["date_fields"]).issubset(row):
        raise ValueError("Project date fields changed")
    return spec["edition_url"] + "?" + urlencode({"technology": "all", "q": row["repd_ref"]})


if __name__ == "__main__":
    print(replay())
