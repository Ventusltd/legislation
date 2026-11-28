const {test} = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const {createHash} = require('node:crypto');
const pin = require('./adapter-pin.json');
const path = process.env.GRIDATLAS_LEGAL_ADAPTER;
if (!path) throw Error('Set GRIDATLAS_LEGAL_ADAPTER to the GridAtlas module named in adapter-pin.json');
const code = fs.readFileSync(path);
assert.equal(createHash('sha256').update(code).digest('hex'),pin.sha256);
const script = {module:{exports:{}},URL};
vm.runInNewContext(code.toString('utf8'),script);
const {evidenceUrl,render} = script.module.exports;
const fixture = require('./exercise.json');
const arrival = fixture.gridatlas_arrival;
const ref = fixture.test_only_ref;

test('synthetic Solar/BESS arrival keeps identity and drops map coordinates and unsupported legal assertions', () => {
  const url = new URL(evidenceUrl(arrival,ref));
  assert.equal(url.origin + url.pathname,'https://ventusltd.github.io/legislation/legal-evidence/');
  assert.deepEqual(Object.fromEntries(url.searchParams),fixture.expected_context);
});
test('immutable release label follows the inspected path and is absent on the moving current route', () => {
  const versioned = arrival.replace('/atlas/?','/atlas/v/202611222343/?');
  assert.equal(new URL(evidenceUrl(versioned,ref)).searchParams.get('source_release'),'202611222343');
  assert.equal(new URL(evidenceUrl(arrival+'&source_release=000000000000',ref)).searchParams.has('source_release'),false);
});
test('duplicate refs, neighbouring assets, false coordinates and non-REPD arrivals refuse', () => {
  assert.equal(evidenceUrl(arrival,'1'),null);
  for (const [key,value] of [['repd_ref','1'],['latitude','3'],['origin_type','substation']]) {
    const u = new URL(arrival); u.searchParams.append(key,value);
    assert.equal(evidenceUrl(u.href,ref),null);
  }
  for (const [key,value] of [['latitude','NaN'],['longitude','-99'],['origin_type','substation'],['origin_id','repd:1']]) {
    const u = new URL(arrival); u.searchParams.set(key,value);
    assert.equal(evidenceUrl(u.href,ref),null);
  }
  assert.equal(evidenceUrl(arrival.replace('ventusltd.github.io','example.org'),ref),null);
});
test('Vicinity adds once on the origin and drops the link when the user swipes', () => {
  let link;
  const box = {querySelector:()=>link,ownerDocument:{createElement:()=>({dataset:{},remove(){link=null;}})},
               appendChild:l=>{assert.ok(!link);link=l;}};
  const card = {isConnected:true,project:true,r:{p:{repd_ref:ref}},__vicFocus:{box,origin:true}};
  render(card,arrival);render(card,arrival);
  assert.equal(link.textContent,'Legal evidence');
  card.__vicFocus.origin=false;
  render(card,arrival);assert.equal(link,null);
});
