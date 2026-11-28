"""Exact byte-range retrieval for publisher-identified CLML provisions. Python >=3.11."""
import argparse
from datetime import date
import gzip
import hashlib
import json
from pathlib import Path
import re
import sqlite3
import sys
from urllib.parse import urlsplit
from xml.parsers import expat

ROOT = Path(__file__).resolve().parents[1]
MODERN_ID = r'/id/[a-z]+/[0-9]{4}/[0-9]+'
REGNAL_ID = r'/id/ukpga/(?:Geo5|Eliz2)/[1-9][0-9]?(?:-[1-9][0-9]?)?/[1-9][0-9]*'
METADATA = 'http://www.legislation.gov.uk/namespaces/metadata Metadata'
ATOM_LINK = 'http://www.w3.org/2005/Atom link'
SCHEMA = """
CREATE TABLE IF NOT EXISTS snapshots(digest TEXT UNIQUE NOT NULL, instrument TEXT NOT NULL,
 version TEXT NOT NULL, source_url TEXT NOT NULL, xml BLOB NOT NULL);
CREATE TABLE IF NOT EXISTS observations(digest TEXT, retrieved TEXT, PRIMARY KEY(digest,retrieved));
CREATE TABLE IF NOT EXISTS provisions(digest TEXT, locator TEXT, source_url TEXT NOT NULL,
 start INTEGER NOT NULL, size INTEGER NOT NULL, sha256 TEXT NOT NULL,
 PRIMARY KEY(digest,locator));
CREATE VIRTUAL TABLE IF NOT EXISTS terms USING fts5(digest UNINDEXED,locator UNINDEXED,body);
"""


def sha(data):
    return hashlib.sha256(data).hexdigest()


def official_path(url):
    parts = urlsplit(url)
    if parts.scheme not in ('http', 'https') or parts.netloc != 'www.legislation.gov.uk' or parts.query or parts.fragment:
        raise ValueError(f'unsupported official identifier: {url}')
    return parts.path


def tag_end(data, start):
    quoted = None
    for offset in range(start + 1, len(data)):
        b = data[offset]
        if b == quoted:
            quoted = None
        elif quoted is None:
            if b in (34, 39):
                quoted = b
            elif b == 62:
                return offset + 1
    raise ValueError('unterminated element')


def locate(data, source_url):
    parser = expat.ParserCreate(namespace_separator=' ')
    stack = []
    rows = []
    owners = []
    terms = []
    instrument = version = None
    source_path = official_path(source_url)
    self_links = []
    in_metadata = False

    def start_element(name, attrs):
        nonlocal instrument, version, in_metadata
        if len(stack) == 1 and name == METADATA:
            in_metadata = True
        if in_metadata and len(stack) == 2 and name == ATOM_LINK and attrs.get('rel') == 'self':
            self_links.append(official_path(attrs['href']))
        if not stack:
            if name != 'http://www.legislation.gov.uk/namespaces/legislation Legislation':
                raise ValueError('expected UK legislation XML')
            identity = official_path(attrs['IdURI'])
            if not (re.fullmatch(MODERN_ID, identity) or re.fullmatch(REGNAL_ID, identity)):
                raise ValueError('unsupported instrument identity')
            instrument = identity.removeprefix('/id/')
            document = official_path(attrs['DocumentURI'])
            if source_path != document + '/data.xml':
                raise ValueError('source and XML manifestation disagree')
            version = document.removeprefix('/' + instrument).lstrip('/') or 'revised-undated'
            if document != '/' + instrument and document != '/' + instrument + '/' + version:
                raise ValueError('source document identity mismatch')
            if version not in ('enacted','made','revised-undated'):
                if date.fromisoformat(version).isoformat() != version:
                    raise ValueError('dated manifestation must use YYYY-MM-DD')
        identity = attrs.get('IdURI')
        record = None
        if identity and attrs.get('DocumentURI'):
            path = official_path(identity)
            prefix = '/id/' + instrument
            if path == prefix or path.startswith(prefix + '/'):
                locator = path[len(prefix):].lstrip('/')
                url = attrs['DocumentURI']
                destination = official_path(url)
                expected = path.removeprefix('/id')
                if version != 'revised-undated':
                    expected += '/' + version
                if destination != expected:
                    raise ValueError('provision source path disagrees with its version or identity')
                begin = parser.CurrentByteIndex
                end = tag_end(data, begin)
                record = locator, url.replace('http://', 'https://', 1), begin, end
                owners.append((locator, []))
        stack.append(record)

    def end_element(name):
        nonlocal in_metadata
        if len(stack) == 2 and name == METADATA:
            in_metadata = False
        record = stack.pop()
        if record:
            owner, chunks = owners.pop()
            words = ' '.join(''.join(chunks).split())
            if words and owner:
                terms.append((owner, words))
            locator, url, begin, end = record
            if data[end-2:end] != b'/>':
                end = tag_end(data, parser.CurrentByteIndex)
            rows.append((locator, url, begin, end-begin, sha(memoryview(data)[begin:end])))

    def reject_doctype(*_args):
        raise ValueError('DTD unsupported')

    def characters(value):
        if owners:
            owners[-1][1].append(value)

    parser.CharacterDataHandler = characters
    parser.StartElementHandler = start_element
    parser.EndElementHandler = end_element
    parser.StartDoctypeDeclHandler = reject_doctype
    parser.Parse(data, True)
    if self_links != [source_path]:
        raise ValueError('publisher self link does not identify the supplied complete XML manifestation')
    return instrument, version, rows, terms


def ingest(db, data, url, retrieved):
    day = date.fromisoformat(retrieved).isoformat()
    digest = sha(data)
    db.executescript(SCHEMA)
    with db:
        db.execute('BEGIN IMMEDIATE')
        previous = db.execute('SELECT source_url FROM snapshots WHERE digest=?', (digest,)).fetchone()
        if previous and previous[0] != url:
            raise ValueError('source differs from registered manifestation')
        if not previous:
            instrument, version, rows, terms = locate(data, url)
            db.execute('INSERT INTO snapshots VALUES(?,?,?,?,?)', (digest, instrument, version, url, data))
            db.executemany('INSERT INTO provisions VALUES(?,?,?,?,?,?)', ((digest, *row) for row in rows))
            db.executemany('INSERT INTO terms VALUES(?,?,?)', ((digest, *term) for term in terms))
        db.execute('INSERT OR IGNORE INTO observations VALUES(?,?)', (digest, day))
    return digest


def get(db, digest, locator):
    row = db.execute("""SELECT s.rowid,s.instrument,s.version,s.source_url,p.source_url,p.start,p.size,p.sha256
        FROM provisions p JOIN snapshots s ON p.digest=s.digest WHERE p.digest=? AND p.locator=?""",
        (digest, locator)).fetchone()
    if row is None:
        raise LookupError('exact provision and source digest absent')
    rowid, instrument, version, source, uri, start, size, expected = row
    with db.blobopen('snapshots','xml',rowid,readonly=True) as stream:
        stream.seek(start)
        data = stream.read(size)
    if sha(data) != expected:
        raise ValueError('provision digest mismatch')
    days = [x[0] for x in db.execute('SELECT retrieved FROM observations WHERE digest=? ORDER BY retrieved',(digest,))]
    receipt = dict(instrument=instrument, version=version, locator=locator, document_url=source,
                   provision_url=uri, document_sha256=digest, provision_sha256=expected,
                   retrieved_dates=days, byte_offset=start, logical_bytes=size, applicability='unassessed')
    return data, receipt


def search(records, query, jurisdiction=None, status=None, dated=None):
    results = []
    for record in records:
        if jurisdiction and jurisdiction.casefold() not in json.dumps(record['jurisdiction']).casefold():
            continue
        if status and status.casefold() != str(record['status']).casefold():
            continue
        if dated and dated not in [str(value) for key,value in record.items() if 'date' in key or key=='year']:
            continue
        exact = query.casefold() in (record['id'].casefold(), record['title'].casefold())
        haystack = json.dumps(record, ensure_ascii=False).casefold()
        if exact or all(word in haystack for word in query.casefold().split()):
            results.append(dict(match='exact_reference' if exact else 'keyword', record=record))
    return sorted(results, key=lambda result:(result['match'],result['record']['id']))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='cmd', required=True)
    find = sub.add_parser('search')
    find.add_argument('query')
    find.add_argument('--catalogue',type=Path,default=ROOT/'data/catalogue.json')
    for name in ('jurisdiction','status','date'):
        find.add_argument('--'+name)
    capture = sub.add_parser('ingest')
    capture.add_argument('db')
    capture.add_argument('xml',type=Path)
    capture.add_argument('source_url')
    capture.add_argument('retrieved_date')
    lookup = sub.add_parser('terms',help='find literal words within captured provisions')
    lookup.add_argument('db')
    lookup.add_argument('document_sha256')
    lookup.add_argument('query')
    example = sub.add_parser('bootstrap', help='index the bundled enacted Electricity Act archive')
    example.add_argument('db')
    read = sub.add_parser('get')
    read.add_argument('db')
    read.add_argument('document_sha256')
    read.add_argument('locator')
    read.add_argument('--xml',action='store_true',help='write exact XML fragment bytes to stdout')
    args = parser.parse_args()
    if args.cmd == 'search':
        print(json.dumps(search(json.loads(args.catalogue.read_text()),args.query,args.jurisdiction,args.status,args.date),indent=2))
        return
    if args.cmd == 'bootstrap':
        folder = Path(__file__).resolve().parent
        known = json.loads((folder/'benchmark-receipt.json').read_text())['receipt']
        with gzip.open(folder/'electricity-1989-enacted.xml.gz', 'rb') as source:
            data = source.read()
        if sha(data) != known['document_sha256']:
            raise ValueError('archive digest mismatch')
        with sqlite3.connect(args.db) as db:
            print(ingest(db, data, known['document_url'], known['retrieved_dates'][0]))
        return
    if args.cmd == 'ingest':
        with sqlite3.connect(args.db) as db:
            print(ingest(db,args.xml.read_bytes(),args.source_url,args.retrieved_date))
        return
    with sqlite3.connect(Path(args.db).resolve().as_uri()+'?mode=ro',uri=True) as db:
        if args.cmd == 'terms':
            words = args.query.split()
            if not words:
                parser.error('a search term is required')
            literal = ' AND '.join('"'+word.replace('"','""')+'"' for word in words)
            matches = db.execute("""SELECT locator,snippet(terms,2,'[',']','…',14)
                FROM terms WHERE digest=? AND terms MATCH ? ORDER BY rank,locator LIMIT 50""",
                (args.document_sha256,literal))
            print(json.dumps([dict(match='keyword',locator=k,context=v) for k,v in matches],indent=2))
            return
        data, receipt = get(db,args.document_sha256,args.locator)
    if args.xml:
        sys.stdout.buffer.write(data)
    else:
        print(json.dumps(receipt,indent=2))


if __name__ == '__main__':
    main()
