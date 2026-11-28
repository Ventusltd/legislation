// Usage: node protections/screen.mjs RECEIPT CONTENT_STORE [PRIOR_RECEIPT]
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { createHash } from 'node:crypto';
import screen from './legal-evidence.mjs';

export function check(receipt, directory, prior) {
  const problems = screen({controlContracts: [{file: 'legal-evidence.json', document: receipt}]});
  if (receipt?.claim?.result !== 'supported-screening' || problems.length) return problems;
  const source = receipt.evidence;
  try {
    const digest = createHash('sha256').update(readFileSync(join(directory, source.sha256))).digest('hex');
    if (digest !== source.sha256) problems.push('source-corrupted');
  } catch {
    problems.push('source-missing');
  }
  if (prior && prior.evidence.provision === source.provision && prior.evidence.version_from === source.version_from
      && prior.evidence.source_url === source.source_url && prior.evidence.sha256 !== source.sha256)
    problems.push('historical-bytes-changed');
  return problems;
}

if (process.argv[1] && import.meta.url === (await import('node:url')).pathToFileURL(process.argv[1]).href) {
  const [path, directory, previous] = process.argv.slice(2);
  const load = name => JSON.parse(readFileSync(name, 'utf8'));
  const findings = check(load(path), directory, previous && load(previous));
  console.log(JSON.stringify({findings}));
  process.exitCode = findings.length ? 1 : 0;
}
