import json
from pathlib import Path
import sqlite3
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
from legal import get, ingest, search, sha

BASE = 'https://www.legislation.gov.uk'
ID = 'ukpga/1989/29'
URL = f'{BASE}/{ID}/enacted/data.xml'
DATE = '2026-11-28'
CHILD = f'<P2 IdURI="{BASE}/id/{ID}/section/1/1" DocumentURI="{BASE}/{ID}/section/1/1/enacted"/>'
SECTION = f'<P1 IdURI="{BASE}/id/{ID}/section/1" DocumentURI="{BASE}/{ID}/section/1/enacted"><Text test=">">A £1 fixture.</Text>{CHILD}</P1>'
META = f'<m:Metadata xmlns:m="http://www.legislation.gov.uk/namespaces/metadata"><a:link xmlns:a="http://www.w3.org/2005/Atom" rel="self" href="{URL}"/></m:Metadata>'
XML = f'<Legislation xmlns="http://www.legislation.gov.uk/namespaces/legislation" DocumentURI="{URL[:-9]}" IdURI="{BASE}/id/{ID}">{META}{SECTION}</Legislation>'.encode()


class Retrieval(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(':memory:')
        self.addCleanup(self.db.close)
        self.digest = ingest(self.db,XML,URL,DATE)

    def test_exact_multibyte_nested_and_empty(self):
        for locator, expected in [('section/1',SECTION),('section/1/1',CHILD),('',XML.decode())]:
            data, receipt = get(self.db,self.digest,locator)
            self.assertEqual(data,expected.encode())
            self.assertEqual(receipt['provision_sha256'],sha(data))
            self.assertEqual(receipt['applicability'],'unassessed')

    def test_unknown_does_not_return_parent(self):
        with self.assertRaises(LookupError):
            get(self.db,self.digest,'section/1/2')

    def test_digest_pinned_through_reimport(self):
        ingest(self.db,XML,URL,'2026-11-29')
        altered = ingest(self.db,XML.replace(b'fixture',b'example'),URL,DATE)
        self.assertNotEqual(altered,self.digest)
        old, receipt = get(self.db,self.digest,'section/1')
        self.assertEqual(receipt['retrieved_dates'],[DATE,'2026-11-29'])
        self.assertEqual(old,SECTION.encode())

    def test_source_mismatch_and_duplicate_identity_atomic(self):
        for data,url in [(XML,URL.replace('enacted','2020-01-01')),
                         (XML.replace(SECTION.encode(),SECTION.encode()*2),URL),
                         (b'<!DOCTYPE Legislation>'+XML,URL)]:
            with self.assertRaises((sqlite3.IntegrityError,ValueError)):
                ingest(self.db,data,url,DATE)
        self.assertEqual(self.db.execute('SELECT count(*) FROM snapshots').fetchone()[0],1)

    def test_catalogue_identifiers_and_dated_snapshots(self):
        catalogue = Path(__file__).resolve().parents[1] / 'data/catalogue.json'
        for record in json.loads(catalogue.read_text()):
            with self.subTest(instrument=record['id']):
                url = URL.replace(ID,record['id']).replace('enacted','2024-01-01')
                xml = XML.replace(ID.encode(),record['id'].encode()).replace(b'enacted',b'2024-01-01')
                digest = ingest(self.db,xml,url,DATE)
                _, receipt = get(self.db,digest,'section/1')
                self.assertEqual((receipt['instrument'],receipt['version']),(record['id'],'2024-01-01'))

    def test_regnal_refuses_false_identity_and_partial_document(self):
        for identity in ['ukpga/Geo5/15-16/20/section/1','ukpga/Wrong/15-16/20','uksi/Geo5/15-16/20']:
            with self.subTest(identity=identity), self.assertRaises(ValueError):
                ingest(self.db, XML.replace(ID.encode(),identity.encode()), URL.replace(ID,identity), DATE)
        partial = XML.replace(URL.encode(), URL.replace('/enacted/data.xml','/introduction/enacted/data.xml').encode())
        for xml in [partial, XML.replace(META.encode(), b'')]:
            with self.assertRaisesRegex(ValueError, 'self link'):
                ingest(self.db, xml, URL, DATE)

    def test_corruption(self):
        self.db.execute('UPDATE snapshots SET xml=?',(XML.replace(b'fixture',b'failure'),))
        with self.assertRaises(ValueError):
            get(self.db,self.digest,'section/1')

    def test_indexed_terms(self):
        rows=self.db.execute("SELECT locator FROM terms WHERE terms MATCH ?",('"fixture"',)).fetchall()
        self.assertEqual(rows,[('section/1',)])

    def test_search(self):
        base=dict(id=ID,title='Electricity Act 1989',subjects=['wayleaves'],jurisdiction='unknown',
                  status='unassessed',enactment_date='1989-07-27',source_url=URL)
        self.assertEqual(search([base],ID)[0]['match'],'exact_reference')
        self.assertEqual(search([base],'wayleaves',dated='1989-07-27')[0]['match'],'keyword')
        self.assertEqual(search([base],'Electricity',jurisdiction='NI'),[])
        self.assertEqual(search([base],'Electricity',status='in force'),[])

    def test_golden_excerpt(self):
        root=Path(__file__).parent
        expected=json.loads((root/'benchmark-receipt.json').read_text())['receipt']
        self.assertEqual(expected['provision_sha256'],sha((root/'wayleave-enacted.fragment.xml').read_bytes()))
