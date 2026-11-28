'use strict';

const byId = id => document.getElementById(id);
const query = new URLSearchParams(location.search);
const catalogue = [];
const failed = [];

function element(name, text) {
  const result = document.createElement(name);
  if (text !== undefined) result.textContent = text;
  return result;
}

function officialLink(label, address) {
  const url = new URL(address);
  const official = ['gov.uk', 'parliament.uk'].some(host => url.hostname === host || url.hostname.endsWith('.' + host));
  if (url.protocol !== 'https:' || !official || url.username || url.password) return element('span', label);
  const anchor = element('a', label);
  anchor.href = url.href;
  return anchor;
}

async function getJson(path, options) {
  const response = await fetch(path, options);
  if (!response.ok) throw new Error('HTTP ' + response.status);
  return response.json();
}

const releaseRegister = 'https://globalgrid2050.com/homepage-shell/data/homepage.json';
const pipelineBase = 'https://globalgrid2050.com/uk_renewables_pipeline/';
const knownPipeline = '202611232245';

function pipelineLocation(release) {
  const url = new URL(pipelineBase + release + '/');
  const ref = query.get('repd_ref');
  if (/^[1-9]\d{0,11}$/.test(ref || '')) {
    url.searchParams.set('technology','all');
    url.searchParams.set('q',ref);
  }
  return url;
}

function showSourceEdition(knownReleases) {
  const source = (query.get('source_app') || '').toLowerCase();
  const release = query.get('source_release');
  const link = byId('source-edition');
  if (source === 'pipelinenews' && knownReleases.has(release)) {
    link.href = pipelineLocation(release).href;
    link.textContent = 'Pipeline News source edition · ' + release;
  } else if (source === 'gridatlas' && ['202611222343','202611280016'].includes(release)) {
    link.href = 'https://ventusltd.github.io/gridatlas/atlas/v/' + release + '/';
    link.textContent = 'GridAtlas source edition · ' + release;
  } else {
    return;
  }
  link.hidden = false;
}

async function releaseLinks() {
  const link = byId('pipeline');
  showSourceEdition(new Set([knownPipeline]));
  try {
    const register = await getJson(releaseRegister, {signal: AbortSignal.timeout(8000)});
    const app = register.entities.find(entity => entity.id === 'pipeline-news');
    const releases = new Set(app.releases
      .filter(item => /^\d{12}$/.test(item.id) && item.url === pipelineBase + item.id + '/')
      .map(item => item.id));
    if (!releases.has(app.operative_release_id)) throw new Error('Invalid operative release');
    link.href = pipelineLocation(app.operative_release_id).href;
    link.textContent = 'Current Pipeline News · ' + app.operative_release_id;
    showSourceEdition(releases);
  } catch {
    link.href = pipelineLocation(knownPipeline).href;
    link.textContent = 'Pipeline News · edition ' + knownPipeline;
  }
  link.hidden = false;
}

function context() {
  const fields = [
    ['Project', 'project'], ['REPD reference', 'repd_ref'], ['Source release', 'source_release'], ['Technology', 'technology'],
    ['Project status', 'status'], ['Capacity (MW)', query.has('mw') ? 'mw' : 'MW'],
    ['Jurisdiction supplied by source', 'jurisdiction'], ['Source application', 'source_app']
  ];
  if (!fields.some(([, key]) => query.get(key)?.trim())) return;
  byId('project-context').hidden = false;
  byId('example').hidden = true;
  for (const [label, key] of fields) {
    const value = query.get(key)?.trim();
    if (key === 'source_release' && !/^\d{12}$/.test(value || '')) continue;
    if (!value && key !== 'jurisdiction') continue;
    const pair = element('div');
    pair.append(element('dt',label),element('dd',value?.slice(0,300) || 'Unknown'));
    byId('context').append(pair);
  }
}

function subjectChoice(subjects) {
  for (const subject of subjects) {
    const option = element('option',subject);
    option.value = subject;
    byId('subject').append(option);
  }
  const technology = query.get('technology') || '';
  const choices = [
    [/solar|photovoltaic/i,'solar photovoltaic development'],
    [/battery|bess/i,'battery energy storage'],
    [/offshore.*wind|wind.*offshore/i,'offshore wind'],
    [/onshore.*wind|wind.*onshore/i,'onshore wind'],
    [/data cent(?:er|re)/i,'data centre planning']
  ].filter(([regex, subject]) => regex.test(technology) && subjects.includes(subject));
  if (choices.length) {
    const box = byId('suggestion');
    box.hidden = false;
    box.append(document.createTextNode('Explore by technology '));
    for (const [, subject] of choices) {
      const button = element('button',subject);
      button.type = 'button';
      button.addEventListener('click',() => {
        byId('subject').value = subject;
        render();
      });
      box.append(button,document.createTextNode(' '));
    }
  }
}

function sourceCard(record) {
  const article = element('article');
  const heading = element('h3');
  heading.append(officialLink(record.title, record.source_url));
  const type = record.document_class ? record.document_class.replaceAll('_',' ') : 'legislation';
  const labels = [type, record.id, record.responsible_authority, record.retrieval_date && 'Retrieved ' + record.retrieval_date].filter(Boolean);
  const meta = element('p',labels.join(' · '));
  meta.className = 'meta';
  const detail = element('details');
  detail.append(element('summary','Evidence details'),element('p',record.subjects.join(' · ')));
  if (record.id) {
    detail.append(element('p','Published extent: ' + (record.extent_as_published || 'unknown') + '. Project applicability: unassessed.'));
    if (record.original_version_url) detail.append(officialLink('Original version',record.original_version_url));
    if (record.changes_url) detail.append(document.createTextNode(' · '),officialLink('Changes recorded',record.changes_url));
  } else {
    detail.append(element('p','Legal effect for this project: unassessed.'));
  }
  article.append(heading,meta,detail);
  return article;
}

function render() {
  const words = byId('query').value.trim().toLowerCase().split(/\s+/).filter(Boolean);
  const subject = byId('subject').value;
  const kind = byId('kind').value;
  const records = catalogue.filter(record => {
    if (subject && !record.subjects.includes(subject)) return false;
    if (kind && (record.document_class ? 'other' : 'legislation') !== kind) return false;
    const terms = [record.id,record.title,record.jurisdiction,...record.subjects].filter(Boolean).join(' ').toLowerCase();
    return words.every(word => terms.includes(word));
  });
  const note = failed.length ? ' Unavailable: ' + failed.join(', ') + '.' : '';
  byId('count').textContent = records.length + (records.length === 1 ? ' source' : ' sources') + note;
  byId('results').replaceChildren(...records.map(sourceCard));
  if (!records.length) byId('results').append(element('p',failed.length ? 'Some evidence could not be loaded.' : 'No sources match these filters.'));
}

async function loadCatalogue() {
  const datasets = [['legislation','../data/catalogue.json'],['regulatory references','../data/regulatory-references.json']];
  const loads = await Promise.allSettled(datasets.map(([,url]) => getJson(url)));
  loads.forEach((load,i) => {
    if (load.status === 'fulfilled') catalogue.push(...load.value);
    else failed.push(datasets[i][0]);
  });
  catalogue.sort((a,b) => a.title.localeCompare(b.title,'en-GB'));
  subjectChoice([...new Set(catalogue.flatMap(record => record.subjects))].sort());
  for (const id of ['query','subject','kind']) byId(id).addEventListener('input',render);
  render();
}

async function loadCase() {
  const region = byId('case');
  try {
    const evidence = await getJson('../case/ia6.json');
    const doc = evidence.document;
    const bill = evidence.bill;
    const links = element('nav');
    links.setAttribute('aria-label','IA6 source documents');
    links.append(officialLink('Published impact assessment',doc.url),officialLink('Bill text',bill.text),
      officialLink('Parliamentary stages',bill.stages),officialLink('Consultation response',evidence.policy.response));
    region.replaceChildren(element('p',doc.author + ' · ' + doc.type + ' · ' + doc.identity),
      element('p',bill.title + ' · ' + bill.status + ' as recorded ' + evidence.research_date + '.'),
      element('p','The assessment describes proposed reforms. Check the Parliamentary record and commencement evidence before relying on a change.'),links);
  } catch {
    region.textContent = 'The IA6 case record could not be loaded.';
  }
}

context();
releaseLinks();
loadCatalogue();
loadCase();
