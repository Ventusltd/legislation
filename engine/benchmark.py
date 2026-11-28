"""Replay the Electricity Act 1989 whole-source vs selective retrieval experiment."""
from argparse import ArgumentParser
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from time import process_time_ns
import tracemalloc

from xml.parsers import expat

from legal import get, ingest, sha, tag_end

URL = 'https://www.legislation.gov.uk/ukpga/1989/29/enacted/data.xml'
EXPECTED = '24c7ab3c6fe208103c7a902679ffaf2735aa9fe8a0cb3c64b26ae27b8f1c1711'
LOCATOR = 'schedule/4/paragraph/6'


def measure(fn):
    tracemalloc.start()
    start = process_time_ns()
    result = fn()
    cpu = process_time_ns() - start
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return result, dict(cpu_ns=cpu, python_peak_allocated_bytes=peak)


def scan(path):
    data = path.read_bytes()
    if sha(data) != EXPECTED:
        raise ValueError('upstream manifestation differs from the measured specimen')
    parser = expat.ParserCreate()
    found = []
    depth = 0
    selected = None
    target = 'http://www.legislation.gov.uk/id/ukpga/1989/29/' + LOCATOR

    def start(_name, attrs):
        nonlocal depth, selected
        depth += 1
        if attrs.get('IdURI') == target:
            selected = depth, parser.CurrentByteIndex

    def end(_name):
        nonlocal depth, selected
        if selected and selected[0] == depth:
            found.append(data[selected[1]:tag_end(data, parser.CurrentByteIndex)])
            selected = None
        depth -= 1

    parser.StartElementHandler = start
    parser.EndElementHandler = end
    parser.Parse(data, True)
    if len(found) != 1:
        raise ValueError('absent or ambiguous provision')
    return found[0]


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('xml',type=Path)
    parser.add_argument('retrieved',help='actual retrieval date, ISO format')
    args = parser.parse_args()
    with TemporaryDirectory() as tmp:
        path = Path(tmp)/'store.sqlite'
        with sqlite3.connect(path) as db:
            data, full = measure(lambda: scan(args.xml))
            digest, build = measure(lambda: ingest(db,args.xml.read_bytes(),URL,args.retrieved))
            (fragment,receipt), selective = measure(lambda: get(db,digest,LOCATOR))
            if data != fragment or fragment != Path(__file__).with_name('wayleave-enacted.fragment.xml').read_bytes():
                raise ValueError('known-answer comparison failed')
            count = db.execute('SELECT count(*) FROM provisions').fetchone()[0]
        print(json.dumps(dict(receipt=receipt,source_bytes=args.xml.stat().st_size,provision_count=count,
                              sqlite_bytes=path.stat().st_size,full_reparse=full,build=build,
                              selective=selective,comparison='byte-identical to full scan and checked-in excerpt',
                              network_bytes_during_benchmark=0,ai_calls_during_benchmark=0),indent=2))


if __name__=='__main__':
    main()
