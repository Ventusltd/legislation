import assert from 'node:assert/strict';
import { test } from 'node:test';
import { readFileSync, writeFileSync, rmSync, mkdtempSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { join } from 'node:path';
import { tmpdir } from 'node:os';
import { check } from './screen.mjs';

const source = fileURLToPath(new URL('./fixtures/', import.meta.url));
const fixture = name => JSON.parse(readFileSync(join(source, name)));
const fresh = () => fixture('healthy.json');

test('synthetic support is internally consistent', () => assert.deepEqual(check(fresh(), source), []));
test('documented uncertainty stays unresolved', () => {
  const receipt = fresh();
  receipt.claim = {result: 'unresolved', open_questions: ['Territorial commencement evidence is absent.']};
  receipt.evidence = {};
  assert.deepEqual(check(receipt, source), []);
});
for (const [part, key, replacement, expected] of fixture('diseases.json')) {
  test(`${expected} rejects ${part}.${key} = ${JSON.stringify(replacement)}`, () => {
    const receipt = fresh();
    receipt[part][key] = replacement;
    assert.ok(check(receipt, source).includes(expected));
  });
}
test('unknown source bytes and damaged bytes fail independently', () => {
  const directory = mkdtempSync(join(tmpdir(), 'legal-screen-'));
  try {
    const receipt = fresh();
    assert.deepEqual(check(receipt, directory), ['source-missing']);
    writeFileSync(join(directory, receipt.evidence.sha256), 'damaged');
    assert.deepEqual(check(receipt, directory), ['source-corrupted']);
  } finally { rmSync(directory, {recursive: true, force: true}); }
});
test('unchanged historical identity with replacement bytes fails', () => {
  const old = fresh();
  old.evidence.sha256 = 'a'.repeat(64);
  assert.deepEqual(check(fresh(), source, old), ['historical-bytes-changed']);
});
