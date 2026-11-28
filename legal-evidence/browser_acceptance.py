"""Browser acceptance for the static legal evidence reader (requires Playwright + Chromium)."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import json
import os
from threading import Thread
from urllib.parse import urlencode

from playwright.sync_api import expect, sync_playwright


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def main():
    root = Path(__file__).resolve().parents[1]
    statute_count = len(json.loads((root / "data/catalogue.json").read_text()))
    external_count = len(json.loads((root / "data/regulatory-references.json").read_text()))
    total = statute_count + external_count
    handler = partial(Quiet, directory=root)
    with ThreadingHTTPServer(('127.0.0.1', 0), handler) as server, sync_playwright() as playwright:
        Thread(target=server.serve_forever, daemon=True).start()
        browser = playwright.chromium.launch(executable_path=os.environ.get('LEGISLATION_CHROMIUM'), headless=True)
        address = f'http://127.0.0.1:{server.server_port}/legal-evidence/'
        page = browser.new_page(viewport={'width':390,'height':844})
        register_url = 'https://globalgrid2050.com/homepage-shell/data/homepage.json'
        old = '202611232245'
        new = '202611280048'
        releases = [dict(id=r,url=f'https://globalgrid2050.com/uk_renewables_pipeline/{r}/') for r in (old,new)]
        registry = dict(entities=[dict(id='pipeline-news',operative_release_id=new,releases=releases)])
        page.route(register_url, lambda route: route.fulfill(json=registry,
                   headers={'access-control-allow-origin':'*'}))
        errors = []
        page.on('pageerror', lambda err: errors.append(str(err)))
        payload = '<img src=x onerror=alert(1)>'
        page.goto(address + '?' + urlencode(dict(project=payload, repd_ref='REF-42',technology='Solar PV',
                  status='Planning submitted',source_app='PipelineNews',mw='49.9')))
        expect(page.locator('#context')).to_contain_text('Unknown')
        expect(page.locator('#context')).to_contain_text(payload)
        expect(page.locator('#context img')).to_have_count(0)
        expect(page.locator('#context')).to_contain_text('49.9')
        expect(page.locator('#count')).to_have_text(f'{total} sources')
        expect(page.get_by_role('link',name='Published impact assessment')).to_have_attribute('href',
            'https://publications.parliament.uk/pa/bills/cbill/59-02/0176/IA6Electricitynetworkinfrastructure-consentslandaccessandrights.pdf')
        page.get_by_role('button',name='solar photovoltaic development').click()
        assert page.locator('article').count() > 0
        assert page.locator('article').count() < total
        page.locator('#subject').select_option('')
        page.locator('#query').fill('ukpga/1989/29')
        expect(page.locator('article')).to_have_count(1)
        expect(page.get_by_role('link',name='Electricity Act 1989')).to_have_attribute('href','https://www.legislation.gov.uk/ukpga/1989/29')
        page.get_by_text('Evidence details').click()
        expect(page.get_by_role('link',name='Changes recorded')).to_be_visible()
        page.locator('#query').fill('')
        page.locator('#kind').select_option('other')
        expect(page.locator('article')).to_have_count(external_count)
        page.locator('#query').fill('zzzzz')
        expect(page.locator('#results')).to_contain_text('No sources match')
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        page.goto(address + '?source_app=GridAtlas&jurisdiction=Wales&repd_ref=9873&source_release=202611222343')
        expect(page.locator('#context')).to_contain_text('202611222343')
        expect(page.locator('#pipeline')).to_have_attribute('href', f'https://globalgrid2050.com/uk_renewables_pipeline/{new}/?technology=all&q=9873')
        expect(page.locator('#source-edition')).to_have_attribute('href','https://ventusltd.github.io/gridatlas/atlas/v/202611222343/')
        expect(page.get_by_role('link',name='Read the project review')).to_have_attribute('href','../research/repd-top-100-2026-11-28/')
        expect(page.get_by_role('link',name='Download all 100 records (CSV)')).to_have_attribute('href','../research/repd-top-100-2026-11-28/project-review.csv')
        expect(page.get_by_role('link',name='Archived HM Treasury Data Centre Covenant')).to_have_attribute('href','../research/repd-top-100-2026-11-28/data-centre-covenant.html')
        expect(page.locator('#context')).to_contain_text('Wales')
        page.goto(address + f'?source_app=pipelinenews&repd_ref=9873&source_release={old}')
        expect(page.locator('#source-edition')).to_have_attribute('href', f'https://globalgrid2050.com/uk_renewables_pipeline/{old}/?technology=all&q=9873')
        page.goto(address + '?source_app=pipelinenews&source_release=209901010000')
        expect(page.locator('#source-edition')).to_be_hidden()
        pending = []
        page.route(register_url, lambda route: pending.append(route))
        page.goto(address + f'?source_app=pipelinenews&repd_ref=9873&source_release={new}')
        expect(page.locator('#context')).to_contain_text(new)
        expect(page.locator('#pipeline')).to_be_hidden()
        assert page.locator('#pipeline').get_attribute('href') is None
        assert len(pending) == 1
        pending.pop().fulfill(json=registry, headers={'access-control-allow-origin':'*'})
        expect(page.locator('#pipeline')).to_be_visible()
        expect(page.locator('#pipeline')).to_have_attribute('href', f'https://globalgrid2050.com/uk_renewables_pipeline/{new}/?technology=all&q=9873')
        page.route(register_url,lambda route: route.abort())
        page.route('**/data/catalogue.json', lambda route: route.fulfill(status=503,body='unavailable'))
        page.goto(address)
        expect(page.locator('#project-context')).to_be_hidden()
        expect(page.locator('#count')).to_contain_text(f'{external_count} sources Unavailable: legislation')
        expect(page.locator('#case')).to_contain_text('impact assessment')
        expect(page.locator('#pipeline')).to_have_text('Pipeline News · edition 202611232245')
        expect(page.locator('#pipeline')).to_be_visible()
        expect(page.locator('#pipeline')).to_have_attribute('href', f'https://globalgrid2050.com/uk_renewables_pipeline/{old}/')
        assert errors == [], errors
        browser.close()
        server.shutdown()
    print('PASS: catalogue, named links, source context, mobile layout, filtering, partial failure and safe rendering')


if __name__ == '__main__':
    main()
