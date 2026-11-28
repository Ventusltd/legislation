"""Verify every preserved introduction against its record without network access."""
import hashlib
import json
from pathlib import Path
import xml.etree.ElementTree as ET
import zipfile

DATA = Path(__file__).resolve().parent


def verify():
    records = json.loads((DATA / 'catalogue.json').read_text())
    if not records:
        raise ValueError('Empty instrument catalogue')
    ids = [row['id'] for row in records]
    if len(set(ids)) != len(ids):
        raise ValueError('Duplicate instrument identifier')
    with zipfile.ZipFile(DATA / 'introductions-20261128.zip') as archive:
        members = [row['snapshot_sha256'] + '.xml' for row in records]
        if sorted(archive.namelist()) != sorted(members):
            raise ValueError('Archive and catalogue membership differ')
        for row, name in zip(records, members):
            data = archive.read(name)
            root = ET.fromstring(data)
            title = root.findtext('.//{http://purl.org/dc/elements/1.1/}title')
            if (len(data) != row['snapshot_bytes']
                    or hashlib.sha256(data).hexdigest() != row['snapshot_sha256']
                    or root.get('IdURI') != row['external_id']
                    or row['external_id'].split('/id/')[-1] != row['id']
                    or ' '.join(title.split()) != row['title']):
                raise ValueError(f'Archive evidence mismatch for {row["id"]}')
    return len(records)


if __name__ == '__main__':
    print(f'{verify()} instrument snapshots verified.')
