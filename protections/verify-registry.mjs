// Replay the admitted legal vaccine in CVAA's own data-only worker.
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { spawnSync } from 'node:child_process';

const [registry, contractPath] = process.argv.slice(2);
const vaccine = '202611280012-legal-evidence-screening.md';
const read = path => readFileSync(path, 'utf8');
const lock = JSON.parse(read(join(registry, 'vaccines.lock')));
const document = read(join(registry, 'vaccines', vaccine)).replaceAll('\r\n', '\n');
const sha256 = text => createHash('sha256').update(text).digest('hex');
assert.equal(sha256(document), lock[vaccine], 'admitted antibody digest');
const code = document.match(/```js\n([\s\S]*?)\n```/)?.[1];
assert.ok(code, 'admitted antibody has an executable body');
const receipt = read(contractPath);
const check = document => {
  const contract = { file: 'legal-evidence.json', document, error: null };
  const child = spawnSync(process.execPath, [join(registry, 'tools', 'antibody-runner.mjs')], {
    env: {}, timeout: 5000, encoding: 'utf8',
    input: JSON.stringify({code, ctx: {controlContracts: [contract]}})
  });
  assert.equal(child.status, 0, child.error?.message || child.stderr);
  const result = JSON.parse(child.stdout);
  assert.equal(result.ok, true, result.e);
  assert.ok(!result.skip, 'actual contract evaluated');
  return result.r;
};
assert.deepEqual(check(JSON.parse(receipt)), [], 'live consumer receipt');
assert.deepEqual(check({schema: 'invalid'}), ['invalid-receipt'], 'adverse control');
console.log(JSON.stringify({vaccine, vaccine_sha256: lock[vaccine], contract: contractPath,
  receipt_sha256: sha256(receipt), findings: [], adverse_control: 'invalid-receipt'}));
