"""Bounded replay of a fictional evidence gap against one dated XML manifestation."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sqlite3
from statistics import median
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns, process_time_ns
from xml.parsers import expat

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'engine'))
from legal import get, ingest

DATE = '2024-01-01'
DOCUMENT = 'http://www.legislation.gov.uk/ukpga/1989/29'
LOCATOR = 'schedule/4/paragraph/6'
URI = f'{DOCUMENT}/{LOCATOR}/{DATE}'
URL = f'{DOCUMENT}/{DATE}/data.xml'.replace('http:', 'https:')
XML_SHA = '9fccdeb8430d2accbc1299ae24d793270577d1e1efd1bb91eddea2f7f458cccb'
FRAGMENT_SHA = '6246a910e5cbfc52e8f1b0fa3b1b64cb0fc8c5e808ccdf72c59033516af5b88c'
CASE_SHA = '1529585a56354fe11ad3f20e0fc0b3357c6c1102d2fc05d3ca237df6146617d9'
QUESTION_SHA = '4fc31dc9081b80dec3015136e551fa6082dc428394728d170a51245b1a4db02c'
CASE = ROOT / 'case/ia6.json'
QUESTION = ROOT / '.cvaa/contracts/legal-evidence.json'
REQUIRED = ('assessed licence', 'grant', 'signed easement')


def verify(data, expected):
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError('changed source or fixture')
    return data


def full_scan(xml, target_uri):
    parser = expat.ParserCreate()
    stack, spans = [], []

    def start(_, attrs):
        stack.append(parser.CurrentByteIndex if attrs.get('DocumentURI') == target_uri else None)

    def end(_):
        start_at = stack.pop()
        if start_at is not None:
            stop_at = parser.CurrentByteIndex
            if xml[stop_at:stop_at+2] != b'</':
                raise ValueError('expected a non-empty provision')
            spans.append(xml[start_at:xml.index(b'>', stop_at) + 1])

    parser.StartElementHandler, parser.EndElementHandler = start, end
    parser.Parse(xml, True)
    if len(spans) != 1:
        raise ValueError('expected exactly one matching dated provision')
    return spans[0]


def fixtures():
    case = verify(CASE.read_bytes(), CASE_SHA)
    question = verify(QUESTION.read_bytes(), QUESTION_SHA)
    return json.loads(case)['synthetic_example'], json.loads(question), len(case) + len(question)


def unresolved(case, question, missing):
    if case['actor'] != 'Unlicensed solar developer' or question['evidence'] != {}:
        raise ValueError('unsupported project or evidence')
    if set(missing) != set(REQUIRED):
        raise ValueError('fixture does not declare the expected missing evidence')
    return {'finding': 'insufficient_evidence', 'missing_for_land_rights': sorted(missing),
            'question': question['claim']['open_questions'], 'applicability': 'unassessed'}


def full_evidence(case, question):
    inventories = [line.removeprefix('No ').removesuffix(' is supplied.')
                   for line in case['facts'] if line.startswith('No ') and line.endswith(' is supplied.')]
    absent = {term for line in inventories for term in re.split(r', | or ', line)}
    return unresolved(case, question, [term for term in REQUIRED if term in absent])


def selective_evidence(case, question):
    # Independent recogniser for the bounded negative evidence statement in this fixture.
    missing = set()
    for line in case['facts']:
        match = re.fullmatch(r'No (.+) is supplied\.', line)
        if match:
            for term in REQUIRED:
                if re.search(r'(?:^|, | or )' + re.escape(term) + r'(?=, | or |$)', match[1]):
                    missing.add(term)
    return unresolved(case, question, missing)


def measured(call):
    wall, cpu = perf_counter_ns(), process_time_ns()
    result = call()
    return result, {'wall_ns': perf_counter_ns() - wall, 'cpu_ns': process_time_ns() - cpu}


def replay(path, rounds):
    if rounds < 1:
        raise ValueError('rounds must be positive')
    with TemporaryDirectory() as tmp:
        index = Path(tmp) / 'index.sqlite'
        with sqlite3.connect(index) as db:
            def setup():
                data = verify(path.read_bytes(), XML_SHA)
                return ingest(db, data, URL, '2026-11-28')

            digest, cost = measured(setup)
            cost.update(xml_bytes_read=path.stat().st_size, sqlite_bytes=index.stat().st_size)
            def scan():
                xml = verify(path.read_bytes(), XML_SHA)
                passage = full_scan(xml, URI)
                case, question, extra = fixtures()
                return verify(passage, FRAGMENT_SHA), full_evidence(case, question), extra

            def select():
                passage, receipt = get(db, digest, LOCATOR)
                if receipt['version'] != DATE or receipt['provision_url'] != URI.replace('http:', 'https:'):
                    raise ValueError('wrong source edition')
                case, question, extra = fixtures()
                return verify(passage, FRAGMENT_SHA), selective_evidence(case, question), extra

            stats = {'full': [], 'selective': []}
            for i in range(rounds):
                results = {}
                for name, run in ([('full', scan), ('selective', select)] if i % 2 == 0
                                  else [('selective', select), ('full', scan)]):
                    results[name], times = measured(run)
                    stats[name].append(times)
                if results['full'] != results['selective']:
                    raise ValueError('evidence or source passage differs')
            passage, evidence, fixture_bytes = results['full']
    timing = {arm: {key: int(median(sample[key] for sample in samples)) for key in samples[0]}
              for arm, samples in stats.items()}
    return {'retrieved': '2026-11-28', 'source': URL, 'source_sha256': digest,
            'locator': LOCATOR, 'edition': DATE, 'passage_sha256': FRAGMENT_SHA,
            'pointer_only': {'pipeline_news_release': '202611232245', 'repd_reference': '12588'},
            'fictional_case_sha256': CASE_SHA, 'question_sha256': QUESTION_SHA, 'result': evidence,
            'full_selective_bytes_identical': True, 'independent_fixture_outputs_equal': True,
            'one_time_index_setup': cost, 'rounds_per_arm': rounds, 'median_per_query': timing,
            'logical_bytes_per_query': {'full_xml': path.stat().st_size, 'selective_xml': len(passage),
                                        'additional_fixture_and_question_bytes_each_arm': fixture_bytes},
            'network_bytes_during_offline_replay': 0, 'ai_calls_during_offline_replay': 0,
            'energy_joules': None, 'physical_storage_io_bytes': None}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('xml', type=Path)
    parser.add_argument('--rounds', type=int, default=7)
    args = parser.parse_args()
    print(json.dumps(replay(args.xml, args.rounds), indent=2))
