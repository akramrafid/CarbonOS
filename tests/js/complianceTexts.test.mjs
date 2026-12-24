// The Compliance Command Center words every code the service can send, in both languages, and every key its views name.
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, readdirSync } from 'node:fs';
import en from '../../src/content/ui/compliance.en.js';
import bn from '../../src/content/ui/compliance.bn.js';
import { WORKSPACE_I18N } from '../../src/content/workspace/workspaceI18n.js';

const read = (path) => readFileSync(new URL(`../../${path}`, import.meta.url), 'utf8');
const service = (file) => read(`inference/esg_rag/${file}`);
const all = (text, pattern) => [...new Set([...text.matchAll(pattern)].map((m) => m[1]))];
const paths = (x, at = '') => (typeof x === 'string' ? [at] : Object.entries(x).flatMap(([k, v]) => paths(v, at ? `${at}\u0000${k}` : k)));
const languages = { en, bn };
const worded = (group, codes, least) => {
  assert.ok(codes.length >= least, `${group}: only ${codes.length} codes found`);
  for (const [language, texts] of Object.entries(languages)) for (const c of codes) assert.ok(texts[group][c], `${language} ${group}.${c}`);
};

test('both languages have the same keys, and the same values to fill in', () => {
  const clean = (x) => paths({ ...x, service: {} }).sort();
  assert.deepEqual(clean(bn), clean(en));
  const at = (x, path) => path.split('\u0000').reduce((y, k) => y[k], x);
  for (const p of clean(en)) assert.deepEqual(all(at(bn, p), /{{(\w+)}}/g).sort(), all(at(en, p), /{{(\w+)}}/g).sort(), p);
});

test('every class, action, state, problem and finding of the engines has words', () => {
  const engine = service('compliance_engine.py');
  worded('class', all(engine, /say\("\w+", "([A-Z_]+)"/g), 6);
  worded('action', [...all(engine, /say\("\w+", "[A-Z_]+", "([A-Z_]+)"/g), ...all(engine.match(/ACTION = \{[\s\S]*?\n\S/)[0], /: "([A-Z_]+)"/g)], 8);
  worded('problem', [...all(service('cbam.py'), /bad\("([A-Z0-9_]+)"/g), ...all(service('footprint.py'), /bad\("([A-Z0-9_]+)"/g)], 40);
  worded('finding', all(service('supplier_checks.py'), /"([A-Z]+_?[A-Z_]{3,})"/g), 18);
  worded('detail', all(service('compliance_service.py'), /"detail": "([A-Z_]+)"/g).filter((c) => c !== 'MONTHS_MISSING'), 4);
  worded('remark', all(service('supplier_service.py').match(/remarks = \[[\s\S]*?if bad\]/)[0], /\("([A-Z_]+)"/g), 5);
  const register = JSON.parse(service('compliance_requirements.json')).requirements ?? [];
  worded('duty', [...new Set(register.map((r) => r.duty))], 6);
  worded('addressee', [...new Set(register.map((r) => r.addressee))], 5);
});

test('every refusal has a sentence in both languages', () => {
  const codes = [...all(service('compliance_service.py'), /CodedError\(\d+, "([A-Z0-9_]+)"/g), ...all(service('supplier_service.py'), /CodedError\(\d+, "([A-Z0-9_]+)"/g), ...all(service('supplier_service.py'), /_(?:commit|flush)\(db, "([A-Z0-9_]+)"/g)];
  assert.ok(codes.length >= 30);
  for (const language of Object.keys(languages)) for (const c of codes) assert.ok(WORKSPACE_I18N[language].workspace.errors[c], `${language} ${c}`);
});

test('no page adds to the shared texts: i18next would take that language for loaded and show keys after a switch', () => {
  const files = readdirSync(new URL('../../src', import.meta.url), { recursive: true }).filter((f) => /\.(js|jsx)$/.test(f));
  assert.ok(files.length > 100);
  assert.deepEqual(files.filter((f) => /addResourceBundle\([^)]*'translation'/.test(read(`src/${f}`))), ['i18n.js']);
});

test('every step in the history has words in both languages', () => {
  const steps = all(service('compliance_service.py') + service('supplier_service.py'), /"((?:supplier|compliance)\w*\.\w+)"/g);
  assert.ok(steps.length >= 10);
  for (const language of Object.keys(languages)) {
    const audit = WORKSPACE_I18N[language].workspace.audit;
    for (const step of steps) {
      const [entity, verb] = step.split('.');
      assert.ok(audit.entity[entity], `${language} ${entity}`);
      assert.ok(audit.verb[verb], `${language} ${verb}`);
    }
  }
});

test('every text the views name exists', () => {
  const folder = 'src/views/platform/esg/compliance/';
  const views = [...readdirSync(new URL(`../../${folder}`, import.meta.url)).filter((f) => f.endsWith('.jsx') && f !== 'AssuranceLadder.jsx').map((f) => read(folder + f)), read('src/views/platform/esg/ComplianceAndBoundariesPanel.jsx')].join('\n');
  const known = new Set(paths(en).map((p) => p.replaceAll('\u0000', '.').replace(/_(one|other)$/, '')));
  for (const key of all(views, /\b(?:C|heading)\('([\w.]+)'/g).filter((k) => k !== 'service')) assert.ok(known.has(key), key);
  for (const key of all(views, /\bkey: '([\w]+)', (?:type|when)/g)) assert.ok(en.form[key], `form.${key}`);
});
