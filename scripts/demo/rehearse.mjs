// Rehearses the demonstration in a real browser and compares every shown total with expected_totals.json, which a
// separate calculation produced. Nothing is mocked. Usage, with a demonstration running (scripts/demo/offline.sh):
//   node scripts/demo/rehearse.mjs --runs 10 [--no-network] [--lang bn] [--theme light] [--browser firefox] [--shots DIR] [--out FILE]
// --no-network refuses every request that leaves this computer, and fails the run if the page tried one.
// --documents rehearses the optional extra segment instead: a scan of the fictional Bangla bill, from upload to a sourced
// answer and a refusal. The reading service recognises the text while the audience waits; nothing is prepared.
// --climate rehearses the optional part on forecasts and unusual records: an estimate with its range, the missing bill that
// prevents one for the whole organisation, the same live bill as in the main walk, and what changes after its approval.
// --studio rehearses the optional part on measures: the base year, the catalogue, a budget, the plan the service chooses, what a
// tonne costs, one changed assumption, how savings would be measured, and the labelled document.
// --compliance rehearses the optional part on requirements and suppliers: what applies, what is missing, a request that a supplier
// answers from its own organization, a decision, and a draft package that starts with what is unresolved.
// --observatory rehearses the optional part on satellite images: a genuine stored image and its origin, a second date, what changed,
// what cannot be seen, field evidence, the steps to a credit, and a monitoring summary that is worked out again.
// --monitoring rehearses the optional part on meters: an invented factory whose readings are calculated and say so, where the electricity
// went, one impossible value and its reading, the check that finds three things to look at, and a second person who closes one.
// --video DIR records the run at a pace a person can follow, with version, data status and date on every frame (Plan C).
// To take the network away from the service and the browser as well, start both under scripts/demo/no-network.sb (macOS).
import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import playwright from '@playwright/test';
import { WORKSPACE_I18N } from '../../src/content/workspace/workspaceI18n.js';
import CLIMATE_EN from '../../src/content/ui/climate.en.js';
import CLIMATE_BN from '../../src/content/ui/climate.bn.js';
import STUDIO_EN from '../../src/content/ui/studio.en.js';
import STUDIO_BN from '../../src/content/ui/studio.bn.js';
import COMPLIANCE_EN from '../../src/content/ui/compliance.en.js';
import COMPLIANCE_BN from '../../src/content/ui/compliance.bn.js';
import OBSERVATORY_EN from '../../src/content/ui/observatory.en.js';
import OBSERVATORY_BN from '../../src/content/ui/observatory.bn.js';
import MONITORING_EN from '../../src/content/ui/monitoring.en.js';
import MONITORING_BN from '../../src/content/ui/monitoring.bn.js';
import { PILOT_PROPOSAL } from '../../src/content/marketing/pilotProposal.js';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const FIXTURE = path.join(ROOT, 'inference/esg_rag/demo_fixture');
const arg = (name, fallback) => { const i = process.argv.indexOf(`--${name}`); return i < 0 ? fallback : process.argv[i + 1]; };
const BASE = arg('base', 'http://127.0.0.1:3000');
const RUNS = Number(arg('runs', '1'));
const LANG = arg('lang', 'en');
const THEME = arg('theme', 'dark');
const BROWSER = arg('browser', 'chromium');
const SHOTS = arg('shots', null);
const VIDEO = arg('video', null);
const PACE = VIDEO ? Number(arg('pace', '4000')) : 0;
const DOCUMENTS = process.argv.includes('--documents');
const CLIMATE = process.argv.includes('--climate');
const STUDIO = process.argv.includes('--studio');
const COMPLIANCE = process.argv.includes('--compliance');
const OBSERVATORY = process.argv.includes('--observatory');
const MONITORING = process.argv.includes('--monitoring');
const NO_NETWORK = process.argv.includes('--no-network');
const COMMIT = execFileSync('git', ['rev-parse', '--short', 'HEAD'], { cwd: ROOT, encoding: 'utf8' }).trim();
const T = WORKSPACE_I18N[LANG].workspace;
const P = PILOT_PROPOSAL[LANG];
const K = LANG === 'bn' ? CLIMATE_BN : CLIMATE_EN;
const D = LANG === 'bn' ? STUDIO_BN : STUDIO_EN;
const Q = LANG === 'bn' ? COMPLIANCE_BN : COMPLIANCE_EN;
const G = LANG === 'bn' ? OBSERVATORY_BN : OBSERVATORY_EN;
const N = LANG === 'bn' ? MONITORING_BN : MONITORING_EN;
const EXPECTED = JSON.parse(fs.readFileSync(path.join(FIXTURE, 'expected_totals.json'), 'utf8')).stages;
const FIXTURE_ID = fs.readFileSync(path.join(FIXTURE, 'SHA256SUMS'), 'utf8').split('\n').find((l) => l.includes('fixture.json')).slice(0, 12);
const shown = (kg) => `${(Number(kg) / 1000).toLocaleString('en-US', { minimumFractionDigits: 3, maximumFractionDigits: 3 })} tCO₂e`;

function check(condition, message) { if (!condition) throw new Error(message); }

async function rehearse(browser, run) {
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 }, baseURL: BASE, colorScheme: THEME,
    ...(VIDEO ? { recordVideo: { dir: VIDEO, size: { width: 1440, height: 900 } } } : {}) });
  await context.addCookies([{ name: 'carbonos-lang', value: LANG, url: BASE }]);
  const outside = [];
  const problems = [];
  if (NO_NETWORK) {
    await context.route((url) => !['127.0.0.1', 'localhost'].includes(url.hostname) && url.protocol.startsWith('http'), (route) => { outside.push(route.request().url()); return route.abort(); });
  }
  const page = await context.newPage();
  await page.addInitScript((theme) => { try { localStorage.setItem('carbonos-theme', theme); } catch { /* storage off */ } }, THEME);
  // WebKit reports a page that Next.js was loading in advance, and gave up when the visitor moved on, as an error.
  // Between "leave this page" and the new page, WebKit reports each request that the old page still starts as an access
  // error. Only then is that message ignored; at any other moment it fails the run.
  let leaving = false;
  const goto = page.goto.bind(page);
  page.goto = async (...to) => { leaving = true; try { return await goto(...to); } finally { leaving = false; } };
  page.on('framenavigated', (frame) => { if (frame === page.mainFrame()) leaving = false; });
  page.on('pageerror', (e) => {
    const cancelled = / due to access control checks/.test(e.message) && (leaving || /[?&]_rsc=/.test(e.message));
    if (!cancelled) problems.push(`page error: ${e.message}`);
  });
  page.on('console', (m) => { if (m.type() === 'error') problems.push(`console: ${m.text().slice(0, 200)}`); });
  // Leaving a page while it still loads cancels its requests, and WebKit reports each one as a page error.
  const open = new Set();
  page.on('request', (r) => open.add(r));
  for (const end of ['requestfinished', 'requestfailed']) page.on(end, (r) => open.delete(r));
  const settled = async () => {
    for (let quiet = 0, tries = 0; quiet < 3 && tries < 200; tries += 1) { await page.waitForTimeout(50); quiet = open.size ? 0 : quiet + 1; }
  };
  if (VIDEO) {
    const label = `${LANG === 'bn' ? 'ধারণ করা প্রদর্শনী। প্রতিষ্ঠান ও সব তথ্য কাল্পনিক।' : 'Recorded demonstration. The company and all data are fictional.'} CarbonOS ${COMMIT} · ${new Date().toLocaleDateString('en-CA')}`;
    await page.addInitScript((text) => addEventListener('load', () => setTimeout(() => {
      const bar = document.createElement('div');
      bar.textContent = text;
      bar.style.cssText = 'position:fixed;inset:auto 0 0 0;z-index:2147483647;padding:6px 16px;background:#111;color:#fff;font:600 14px sans-serif;text-align:center;pointer-events:none';
      document.documentElement.append(bar);
    }, 300)), label);
  }
  const steps = [];
  let shot = 0;
  const step = async (name, work) => {
    const start = Date.now();
    await work();
    steps.push({ name, ms: Date.now() - start });
    await settled();
    if (PACE) await page.waitForTimeout(PACE);
    if (SHOTS) await page.screenshot({ path: path.join(SHOTS, `${String(++shot).padStart(2, '0')}-${name}-${LANG}-${THEME}.png`), fullPage: true });
  };
  const persona = async (id) => {
    await page.getByRole('tablist', { name: T.demoBanner.persona }).getByRole('tab', { name: T.demoBanner[id], exact: true }).click();
    await page.locator('[data-workspace-section]').waitFor();
    await settled();
  };
  const total = (id) => page.locator(`[data-run-total="${id}"]`);
  const button = (name, scope = page) => scope.getByRole('button', { name, exact: true });

  const finish = () => {
    check(outside.length === 0, `requests left this computer: ${[...new Set(outside)].slice(0, 3).join(', ')}`);
    check(problems.length === 0, problems.slice(0, 3).join(' | '));
    return { run, pass: true, steps };
  };

  // The eight steps of the document segment (docs/carbonos-v4/p04/13_PM_DEMO_AND_OFFLINE_RELIABILITY.md).
  const documentSegment = async () => {
    const E = T.evidence, D = E.doc, C = T.copilotPage;
    const record = page.locator('[data-evidence-record]');
    const state = (name) => page.locator(`[data-evidence-record][data-evidence-status="${name}"]`);
    const ask = async (question) => {
      const form = page.locator('[data-copilot-panel] form').first();
      await form.locator('input[name="question"]').fill(question);
      await form.locator('button[type="submit"]').click();
      const answer = page.locator('[data-evidence-answer]:visible');
      await answer.getByText(question).waitFor();
      return answer;
    };
    let address;
    const BLURRED = { 'energy.kwh.total': ['158400', '158,400 kWh'], 'cost.total': ['1900800', '1,900,800 BDT'] }; // what the page says
    const read = {};
    await step('open-workspace', async () => {
      await page.goto('/platform/esg');
      await page.locator('[data-cc-total=ready]').waitFor();
      await persona('contributor');
    });
    await step('1-upload-scan', async () => {
      await page.goto('/platform/esg?section=evidence');
      await button(E.upload).first().click();
      await button(D.sampleScan).click();
      await page.getByText(T.intake.sampleReady.split('{{')[0], { exact: false }).waitFor();
      await button(D.send).click();
      await record.waitFor();
    });
    await step('2-read', async () => {
      await state('NEEDS_REVIEW').waitFor({ timeout: 60000 }); // the state of the service, after the text was recognised
      check((await record.innerText()).includes(D.scans.NOT_SCANNED), 'the record does not say that no malware scanner looked at the file');
      address = new URL(page.url());
    });
    await step('3-evidence-of-each-value', async () => {
      await button(D.openValues).click();
      await page.getByRole('link', { name: E.continueIntake }).click();
      await page.locator('[data-intake-step="check"]').waitFor();
      await page.locator('[data-page-image]').waitFor();
      // Versions of Tesseract read the blurred figures differently. A figure may be missing or wrong, but then it is marked.
      for (const [key, [, shown]] of Object.entries(BLURRED)) {
        const value = page.locator(`[data-value="${key}"]`);
        check(await value.count() === 1, `${key} is asked for twice`);
        const text = await value.innerText();
        read[key] = text.includes(shown);
        if (!text.includes(T.intake.notRead)) check(await value.locator('[data-unsure]').count() === 1, `the doubtful reading of ${key} is not marked`);
      }
      check(await page.locator('[data-missing]').count() === 0, 'a figure that stands on the page is also called missing');
    });
    await step('4-people-decide', async () => {
      for (const [key, [printed]] of Object.entries(BLURRED)) {
        if (read[key]) continue;
        const value = page.locator(`[data-value="${key}"]`);
        const change = value.getByRole('button', { name: new RegExp(`^${T.intake.change}`) });
        if (await change.count()) await change.click();
        await value.locator('input[name="value"]').fill(printed);
        await button(T.intake.save, value).click();
        await page.locator(`[data-value="${key}"][data-state="verified"]`).waitFor();
      }
      for (const waiting = page.locator('[data-value][data-state="awaiting"]'); await waiting.count();) {
        const key = await waiting.first().getAttribute('data-value');
        await waiting.first().locator('[data-confirm-value]').click();
        await page.locator(`[data-value="${key}"][data-state="verified"]`).waitFor();
      }
      await page.goto(address.pathname + address.search);
      await record.waitFor();
      check(await page.getByRole('button', { name: D.approve, exact: true, disabled: false }).count() === 0, 'the contributor could approve the own upload');
      await persona('reviewer');
      await page.goto(address.pathname + address.search);
      await button(D.approve).click();
      await state('APPROVED').waitFor();
    });
    await step('5-ledger', async () => {
      await persona('contributor');
      await page.goto(address.pathname + address.search);
      await button(D.openValues).click();
      await page.getByRole('link', { name: E.continueIntake }).click();
      await button(T.intake.toSend).click();
      await button(T.intake.previewRun).click();
      await page.locator('[data-intake-preview]').getByText('101,376 kg').waitFor();
      await button(T.intake.send).click();
      await page.locator('[data-intake-sent] [data-status="SUBMITTED"]').waitFor(); // still needs the approval of the record
    });
    await step('6-question', async () => {
      await page.goto('/platform/esg?section=copilot');
      await page.locator('[data-copilot-corpus-status]').waitFor();
      const answer = await ask(LANG === 'bn' ? 'DEMO-E-2202-2606 বিলে মোট বিদ্যুৎ ব্যবহার কত?' : 'What is the total energy on the electricity bill DEMO-E-2202-2606?');
      await answer.locator('[data-claim]').filter({ hasText: /(১৫৮,৪০০|158,400) kWh/ }).first().waitFor();
    });
    await step('7-source', async () => {
      await page.locator('[data-evidence-sources]:visible').getByRole('link', { name: C.openPage.replace('{{page}}', '1') }).first().click();
      await page.locator('[data-page-image]').waitFor();
      await state('APPROVED').waitFor();
    });
    await step('8-refusal', async () => {
      await page.goto('/platform/esg?section=copilot');
      await page.locator('[data-copilot-corpus-status]').waitFor();
      const answer = await ask(LANG === 'bn' ? 'এই বিলের কারণে শাপলা টেক্সটাইলস কি CBAM থেকে মুক্ত?' : 'Is Shapla Textiles exempt from CBAM because of this bill?');
      await answer.locator('[data-refusal="out_of_corpus"]').waitFor();
      check(await answer.locator('[data-claim], [data-evidence-sources]').count() === 0, 'the refusal shows a claim or a source');
    });
    await step('reset', async () => {
      await page.goto('/platform/esg');
      await button(T.demoBanner.reset).click();
      await button(T.demoBanner.confirm).click();
      await page.getByText(T.demoBanner.resetDone).waitFor();
    });
  };

  // The bill of June, from the file to a new calculation: the centre of the main walk and of the climate part.
  const liveBill = async () => {
    await step('upload', async () => {
      await persona('contributor');
      await page.goto('/platform/esg?section=evidence&view=intake');
      await button(T.intake.sample).click();
      await page.getByText(T.intake.sampleReady.split('{{')[0], { exact: false }).waitFor();
      await button(T.intake.upload).click();
      await page.locator('[data-intake-step="check"]').waitFor();
      await page.locator('[data-page-image]').waitFor();
    });
    await step('check-values', async () => {
      const kwh = page.locator('[data-value="energy.kwh.total"]');
      check((await kwh.innerText()).includes('158,400 kWh'), 'the bill value was not read as 158,400 kWh'); // D-04
      const values = page.locator('[data-value]');
      const count = await values.count();
      for (let i = 0; i < count; i += 1) {
        const row = values.nth(i);
        await row.locator('[data-confirm-value]').click();
        await page.locator(`[data-value="${await row.getAttribute('data-value')}"][data-state="verified"]`).waitFor();
      }
      await button(T.intake.toSend).click();
    });
    await step('send', async () => {
      await button(T.intake.previewRun).click();
      await page.locator('[data-intake-preview]').getByText('101,376 kg').waitFor();
      await button(T.intake.send).click();
      await page.locator('[data-intake-sent] [data-status="SUBMITTED"]').waitFor();
    });
    await step('own-record', async () => {
      await page.getByRole('link', { name: T.intake.openLedger }).click();
      await page.locator('[data-status="SUBMITTED"]').first().waitFor();
      check(await page.getByRole('button', { name: new RegExp(`^${T.ledgerPage.approve}`) }).count() === 0, 'the contributor was offered approval'); // D-05
    });
    await step('approve', async () => {
      await persona('reviewer');
      const row = page.getByRole('row').filter({ hasText: '158,400' });
      await row.getByRole('button', { name: new RegExp(`^${T.ledgerPage.approve}`) }).click();
      await page.getByText(T.ledgerPage.done.approve).waitFor();
    });
    await step('calculate', async () => {
      await persona('contributor');
      await page.goto('/platform/esg?section=periods');
      await total('scope1').waitFor();
      await button(T.reports.run).click();
      const want = EXPECTED.fy2526_after_live_bill;
      await total('scope2-location').filter({ hasText: shown(want.scope2_location_kg) }).waitFor(); // D-06
      check((await total('scope1').innerText()).includes(shown(want.scope1_kg)), 'Scope 1 differs from the separate calculation');
    });
  };

  // The optional climate part (docs/carbonos-v4/p05/11_PM_DEMONSTRATION_AND_OFFLINE_MODE.md).
  const climateSegment = async () => {
    const forecast = (state) => page.locator(`[data-forecast="${state}"][aria-busy="false"]`);
    const missingJune = page.locator('[data-alert="MISSING_MONTH"]').filter({ hasText: T.activity.electricity });
    const checkNow = async () => { await button(K.alerts.check).click(); await page.locator('[data-timeline]').waitFor(); await settled(); };
    await step('open-workspace', async () => {
      await page.goto('/platform/esg');
      await page.locator('[data-cc-total=ready]').waitFor();
      await persona('contributor');
    });
    await step('1-estimate', async () => {
      await page.goto('/platform/esg?section=climate');
      await forecast('FORECAST').waitFor();
      check((await page.locator('[data-estimate-range]').innerText()).includes('276'), 'the estimate has no range');
      check((await page.locator('[data-limits]').innerText()).includes(K.limit.NOT_TESTED_ON_BANGLADESHI_FACTORIES), 'the page does not say that no factory in Bangladesh was tested');
    });
    await step('2-method', async () => {
      await button(K.method).click();
      await page.locator('[data-method-drawer]').getByText(K.drawer.FICTIONAL_DEMONSTRATION).waitFor();
    });
    await step('3-no-estimate-for-everything', async () => {
      await page.keyboard.press('Escape');
      await button(K.showWhole).click();
      await forecast('DECLINED').locator('[data-reason="TOO_FEW_MONTHS_IN_PART"]').waitFor();
      check(await page.locator('[data-estimate-value]').count() === 0, 'a refused forecast shows an estimate');
    });
    await step('4-unusual-records', async () => {
      await page.goto('/platform/esg?section=climate&view=alerts');
      await checkNow();
      check(await page.locator('[data-alert]').count() === 3, 'the check did not give the three expected flags');
    });
    await step('5-one-flag', async () => {
      await missingJune.getByRole('button').first().click();
      await page.locator('[data-alert-why]').waitFor();
    });
    await page.keyboard.press('Escape');
    await liveBill();
    await step('6-estimate-for-everything', async () => {
      await page.goto('/platform/esg?section=climate');
      await forecast('FORECAST').waitFor();
      check(await page.locator('[data-suggested]').count() === 0, 'the whole organisation still has no estimate of its own');
    });
    await step('7-flag-answered', async () => {
      await page.goto('/platform/esg?section=climate&view=alerts');
      await checkNow();
      await missingJune.getByText(K.alerts.gone).waitFor();
    });
    await step('reset', async () => {
      await page.goto('/platform/esg');
      await button(T.demoBanner.reset).click();
      await button(T.demoBanner.confirm).click();
      await page.getByText(T.demoBanner.resetDone).waitFor();
    });
  };

  // The optional part on measures (docs/carbonos-v4/p06/14_EXECUTIVE_DEMONSTRATION.md).
  const studioSegment = async () => {
    const hero = (id) => page.locator(`[data-hero="${id}"]`).innerText();
    const ready = async () => { await page.locator('[data-plan-fresh="true"]').waitFor(); await settled(); };
    const view = async (id) => { await page.getByRole('tab', { name: D.views[id], exact: true }).last().click(); await page.locator(`[data-studio-view="${id}"]`).waitFor(); };
    const budget = async (amount) => { await page.locator('[data-budget-slider]').fill(String(amount)); await ready(); };
    await step('1-base-year', async () => {
      await page.goto('/platform/esg?section=decarbonization');
      await ready();
      check((await page.locator('[data-base-year="LOCKED"]').innerText()).includes('8,268.0'), 'the base year is not the locked one');
      check((await page.locator('[data-illustrative="cost"]').innerText()) === D.illustrativeCost, 'the costs are not marked as illustrative');
      check((await page.locator('[data-illustrative="engineering"]').innerText()) === D.illustrativeEngineering, 'the savings are not marked as illustrative');
    });
    await step('2-catalogue', async () => {
      await button(D.measures.add).click();
      check(await page.locator('[data-library-entry]').count() === 23, 'the catalogue is not complete');
      await page.locator('[data-library-entry] summary').first().click();
    });
    await step('3-choose-measures', async () => {
      await page.keyboard.press('Escape');
      const box = page.locator('[data-measure="sp-led"] input');
      await box.uncheck();
      await page.locator('[data-measure="sp-led"]:not([data-chosen])').waitFor();
      await ready();
      await box.check();
      await page.locator('[data-measure="sp-led"][data-chosen]').waitFor();
      await ready();
    });
    await step('4-budget', async () => { // the figures were confirmed by the second program (06_INDEPENDENT_OPTIMIZER_VERIFICATION.md)
      check(/15\.4/.test(await hero('change')) && /59\.95/.test(await hero('capex')), 'the plan for 60 million differs from the confirmed one');
      await budget(90000000);
      check(/20\.1/.test(await hero('change')) && /89\.55/.test(await hero('capex')), 'the plan for 90 million differs from the confirmed one');
    });
    await step('5-compare-plans', async () => { await budget(60000000); check(await page.locator('[data-in-plan]').count() === 12, 'the plan has not twelve measures'); });
    await step('6-cost-curve', async () => { await view('curve'); await page.locator('[data-cost-curve]').waitFor(); });
    await step('7-years-and-money', async () => { await view('years'); await page.locator('[data-cash]').waitFor(); });
    await step('8-one-assumption', async () => {
      const before = await hero('npv');
      await page.locator('[data-pane="basis"]').getByRole('button', { name: D.basis.change, exact: true }).click();
      await page.locator('[data-assumption="discount_pct"] input[type="number"]').fill('12');
      await button(D.edit.apply).click();
      await page.waitForFunction((old) => document.querySelector('[data-hero="npv"]')?.innerText !== old, before);
      await ready();
      await view('whatif');
      await page.locator('[data-whatif]').waitFor();
    });
    await step('9-how-savings-are-measured', async () => {
      await view('portfolio');
      await page.locator('[data-mv-plan] summary').click();
      check((await page.locator('[data-mv-plan]').innerText()).includes(D.portfolio.proofNote), 'the page does not say that nothing was measured');
    });
    await step('10-document', async () => {
      await view('versions');
      await page.locator('input[name="name"]').fill(LANG === 'bn' ? 'কারখানার পরিকল্পনা' : 'Plan for the factories');
      await button(D.versions.save).click();
      await page.locator('[data-version="1"]').waitFor();
      await button(D.versions.document).click();
      const paper = page.locator('[data-report-document="plan"]');
      await paper.locator('[data-document-figure="change"]').waitFor();
      check((await paper.innerText()).includes(D.planning), 'the document is not marked as a planning document');
    });
    await step('reset', async () => {
      await page.goto('/platform/esg');
      await button(T.demoBanner.reset).click();
      await button(T.demoBanner.confirm).click();
      await page.getByText(T.demoBanner.resetDone).waitFor();
    });
  };

  // The optional part on requirements and suppliers (docs/carbonos-v4/p07/17_PM_DEMONSTRATION.md).
  // The ten steps of the satellite segment (docs/carbonos-v4/p08/18_PM_EXECUTIVE_DEMONSTRATION.md).
  // The eight steps of the part on meters (docs/carbonos-v4/p09/17_SIMULATION_AND_DEMONSTRATION.md).
  const monitoringSegment = async () => {
    const view = page.locator('[data-monitoring-view]');
    const tab = (id) => page.getByRole('tab', { name: id === 'incidents' ? new RegExp(`^${N.view.incidents}`) : N.view[id], exact: id !== 'incidents' }).click();
    const drawer = page.locator('dialog[open]');
    await step('1-nothing-yet', async () => {
      await page.goto('/platform/esg?section=monitoring');
      await page.locator('[data-nothing-yet]').waitFor();
      await persona('contributor');
    });
    await step('2-the-invented-factory', async () => {
      const answer = page.waitForResponse((r) => r.url().includes('/meters/balance') && r.ok());
      await page.locator('[data-load-simulation]').click();
      const [main] = (await (await answer).json()).items;
      await view.locator('[data-flow]').waitFor();
      check((await page.locator('[data-simulated-notice]').innerText()).includes(N.simulated), 'the page does not say that the factory is simulated');
      check(await page.locator('[data-site-amount]').first().getAttribute('data-site-amount') === main.amount, 'the amount is not the one of the service');
    });
    await step('3-one-instant', async () => {
      await page.waitForFunction(() => document.querySelectorAll('[data-strip-row] [data-curve]').length === 7);
      await view.locator('input[type="range"]').focus();
      await page.keyboard.press('Home');
      check(/kW/.test(await view.locator('[data-strip-value]').first().innerText()), 'the slider reads no value');
      check(await view.locator('[data-strip-row="SIM-MAIN"] [data-gap]').count() > 0, 'the gap is not drawn as a gap');
    });
    await step('4-one-meter', async () => {
      await view.locator('[data-flow] button').filter({ hasText: 'Sewing line A' }).click();
      await view.locator('[data-finding="IMPOSSIBLE"]').getByRole('button').click();
      await button(N.qualityPart.readings, view).click();
      await drawer.locator('[data-raw-value]', { hasText: '999999999.000' }).waitFor();
    });
    await step('5-the-check', async () => {
      await page.keyboard.press('Escape');
      await tab('incidents');
      await page.locator('[data-check]').click();
      await page.waitForFunction(() => document.querySelectorAll('[data-incident]').length === 3);
    });
    await step('6-why', async () => {
      await page.locator('[data-incident="AFTER_HOURS"]').getByRole('button').click();
      await drawer.locator('[data-around] [data-band="AFTER_HOURS"]').first().waitFor();
      check(await drawer.locator('[data-act="resolve"]').count() === 0, 'the person who set up the meter is offered to close the incident');
      await page.keyboard.press('Escape');
    });
    await step('7-a-second-person', async () => {
      await persona('reviewer');
      await page.locator('[data-incident="AFTER_HOURS"]').getByRole('button').click();
      await drawer.locator('textarea').fill('The night shift finished an urgent order.');
      await drawer.getByLabel(N.incident.outcome, { exact: true }).selectOption('EXPECTED');
      await drawer.locator('[data-act="resolve"]').click();
      await drawer.locator('[data-incident-state="RESOLVED"]').waitFor();
      await page.keyboard.press('Escape');
    });
    await step('8-not-in-the-ledger', async () => {
      await tab('compare');
      await view.locator('[data-balance-row="rest"]').waitFor();
      await view.locator('[data-ledger-rule]').waitFor();
    });
    await step('reset', async () => {
      await button(T.demoBanner.reset).click();
      await button(T.demoBanner.confirm).click();
      await page.locator('[data-nothing-yet]').waitFor();
    });
  };

  const observatorySegment = async () => {
    const hub = page.locator('[data-workspace-section="observatory"]');
    const open = (name) => hub.getByRole('tab', { name, exact: true }).click();
    const layer = (kind) => page.locator(`[data-layer-shown^="${kind}"]`).waitFor();
    const drawer = page.locator('dialog[open]');
    await step('1-genuine-image', async () => {
      await page.goto('/platform/esg?section=observatory');
      await layer('picture');
      check((await hub.locator('[data-observatory-notice]').innerText()).includes(G.demo), 'the page does not say what is fictional and what is genuine');
      await persona('contributor');
      await layer('picture');
    });
    await step('2-its-origin', async () => {
      await button(G.showEvidence, hub).click();
      check((await drawer.innerText()).includes('S2A_45QYE_20260209_1_L2A'), 'the image does not name its scene');
      await button(G.scene.check, drawer).click();
      await drawer.locator('[data-check="SAME"]').waitFor();
    });
    await step('3-the-area', async () => {
      await page.keyboard.press('Escape');
      check((await hub.locator('[data-site]').innerText()).includes('1,648'), 'the area is not the one of the service');
    });
    await step('4-second-date', async () => { await open(G.mode.compare); await layer('compare'); });
    await step('5-what-changed', async () => {
      await open(G.mode.change);
      await layer('change');
      const again = page.waitForResponse((r) => r.url().includes('confirm_id=') && r.url().includes('/change?') && r.ok());
      await hub.getByLabel(G.change.confirm).selectOption({ index: 1 });
      const { hectares, status: state } = await (await again).json();
      check(state === 'CALCULATED' && Math.abs(Object.values(hectares).reduce((a, b) => a + b, 0) - 1648) < 1, 'the classes do not add up to the site');
      await hub.locator('[data-class="NOT_CONFIRMED"]').waitFor();
      await button(G.change.save, hub).click();
      await button(G.view.evidence, hub).waitFor();
    });
    await step('6-what-cannot-be-seen', async () => {
      await open(G.mode.picture);
      await hub.getByRole('slider', { name: G.time.label }).focus();
      await page.keyboard.press('End');
      await page.keyboard.press('ArrowLeft');
      await page.keyboard.press('ArrowLeft');
      await hub.locator('[data-shown-date="2024-07-14"]').waitFor();
      check((await hub.locator('[data-time-line]').innerText()).includes(G.time.failed), 'the cloudy date is not marked');
      await hub.getByLabel(G.layer.label, { exact: true }).selectOption('quality');
      await page.locator('[data-layer-shown*="name=quality"]').waitFor();
    });
    await step('7-field-evidence', async () => {
      await open(G.view.field);
      await hub.locator('[data-missing-evidence] [data-need]').first().waitFor();
      check(await hub.locator('[data-missing-evidence] [data-need]').count() > 5, 'the missing evidence is not listed');
    });
    await step('8-green-is-not-carbon', async () => {
      await open(G.view.evidence);
      await hub.locator('[data-gate="NOT_CREDITABLE"]').waitFor();
      await hub.locator('[data-step="TESTED_BIOMASS_MODEL"][data-step-state="MISSING"], [data-step-state="MISSING"]').first().waitFor();
    });
    await step('9-summary', async () => {
      await button(G.report.make, hub).click();
      await hub.locator('[data-report="1"]').getByRole('button').first().click();
      await button(G.check.action, drawer).click();
      await drawer.locator('[data-check="SAME"]').waitFor();
      await page.keyboard.press('Escape');
    });
    await step('10-what-is-needed', async () => {
      await hub.locator('[data-gate]').scrollIntoViewIfNeeded();
      check(await hub.locator('[data-step]').count() === 13, 'the list of steps is not complete');
    });
  };

  const complianceSegment = async () => {
    const hub = page.locator('[data-workspace-section="compliance"]');
    const go = async (group, id) => {
      await hub.getByRole('tab', { name: Q.group[group], exact: true }).click();
      await hub.getByRole('tab', { name: Q.view[id], exact: true }).click();
      await page.locator(`[data-compliance-view="${id}"]`).waitFor();
      await settled();
    };
    const row = page.locator('[data-requirement="gri-102-7"]');
    const openRow = async () => { await row.getByRole('button').click(); await page.locator('dialog[open]').waitFor(); };
    const entry = page.locator('dialog [data-need^="entry:"]').first();
    await step('1-command-center', async () => {
      await page.goto('/platform/esg?section=compliance');
      await page.locator('[data-framework]').first().waitFor();
      check((await hub.innerText()).includes(Q.notice), 'the page does not say what it is not');
      check(await page.locator('[data-framework="gri-climate-2016"]').getAttribute('data-timing') === 'ENDED', 'a replaced standard counts as current');
      await persona('contributor');
    });
    await step('2-framework', async () => {
      await page.locator('[data-framework="gri-climate-2025"]').getByRole('button').click();
      await row.waitFor();
    });
    await step('3-evidence', async () => {
      await go('readiness', 'evidence');
      check(await page.locator('[data-need="ledger:gases"]').getAttribute('data-need-state') === 'BLOCKED', 'the split by gas is not marked as impossible');
    });
    await step('4-missing', async () => {
      await go('readiness', 'requirements');
      check(await row.getAttribute('data-row-class') === 'PARTLY_SUPPORTED', 'the requirement on Scope 3 is not partly supported');
      await openRow();
      check(await entry.getAttribute('data-need-state') === 'MISSING', 'the entry is not missing');
    });
    await step('5-request', async () => {
      await page.keyboard.press('Escape');
      await go('suppliers', 'network');
      await page.locator('[data-link-status="ACTIVE"]').getByRole('button').first().click();
      const form = page.locator('[data-request-form]');
      await button(Q.example, form).click();
      await page.waitForFunction(() => document.querySelector('[data-request-form] textarea')?.value);
      await button(Q.request.send, form).click();
      await page.locator('[data-request-detail]').waitFor();
    });
    await step('6-supplier-answers', async () => {
      await persona('supplier');
      await page.locator('[data-share-form] select').selectOption({ label: 'meghna-dyes-statement-2025-26.pdf' });
      await button(Q.share.send, page.locator('[data-share-form]')).click();
      await page.locator('[data-share]').waitFor();
      await button(Q.example).click();
      await page.waitForFunction(() => [...document.querySelectorAll('[data-answer-form] input')].some((i) => i.value === '42000'));
      await button(Q.answer.send).click();
      await page.locator('[data-state="SUBMITTED"]').first().waitFor();
    });
    await step('7-decision', async () => {
      await persona('reviewer');
      await page.locator('[data-finding="CLAIM_NOT_VERIFIED"]').first().waitFor();
      const form = page.locator('[data-decision-form]');
      await form.locator('textarea').fill(LANG === 'bn' ? 'পরিমাণ বিবৃতির সঙ্গে মেলে' : 'Quantities match the statement');
      await button(Q.decide.send, form).click();
      await page.locator('[data-decision="ACCEPTED"]').waitFor();
    });
    await step('8-readiness', async () => {
      await persona('contributor');
      await page.locator('[data-line="1"]').getByRole('button').click();
      await page.locator('[data-proposed="1"]').waitFor();
      await go('readiness', 'requirements');
      await openRow();
      await page.locator('[data-entry-form] textarea').first().fill(LANG === 'bn' ? 'কাল্পনিক: বিভাগ 6 ও 7 বাদ, কারণ তথ্য এখনো সংগ্রহ হয়নি।' : 'Fictional: categories 6 and 7 are left out, because no data were collected yet.');
      await button(Q.entry.save).click();
      await page.locator('dialog [data-need^="entry:"][data-need-state="UNREVIEWED"]').first().waitFor();
      await page.keyboard.press('Escape');
      await persona('reviewer');
      await openRow();
      await page.locator('[data-review-form] input').fill(LANG === 'bn' ? 'রেকর্ডের সঙ্গে মিলিয়ে দেখা হয়েছে' : 'Compared with the records');
      await button(Q.review.send).click();
      await page.locator('dialog [data-need^="entry:"][data-need-state="MET"]').first().waitFor();
      check(await page.locator('dialog [data-need="ledger:base_year"]').getAttribute('data-need-state') === 'MISSING', 'the missing base year disappeared');
    });
    await step('9-package', async () => {
      await page.keyboard.press('Escape');
      await persona('contributor');
      await go('reports', 'packages');
      await page.locator('[data-package-form] select').selectOption('gri-climate-2025');
      await button(Q.package.make).click();
      await page.locator('[data-package-status="DRAFT_WITH_OPEN_POINTS"]').waitFor();
    });
    await step('10-what-stays-open', async () => {
      const paper = page.locator('[data-report-document="compliance"]');
      check(await paper.locator('[data-unresolved]').count() >= 5, 'the package hides open points');
      check((await paper.innerText()).includes(Q.notice), 'the package does not say what it is not');
      check((await paper.innerText()).includes(Q.service['FICTIONAL DEMONSTRATION DATA. The company, its suppliers and every figure are invented.']), 'the package is not marked as fictional');
      await go('readiness', 'worklist');
      await page.locator('[data-requirement]').first().waitFor();
    });
    await step('reset', async () => {
      await page.goto('/platform/esg');
      await button(T.demoBanner.reset).click();
      await button(T.demoBanner.confirm).click();
      await page.getByText(T.demoBanner.resetDone).waitFor();
    });
  };

  try {
    if (MONITORING) { await monitoringSegment(); return finish(); }
    if (OBSERVATORY) { await observatorySegment(); return finish(); }
    if (COMPLIANCE) { await complianceSegment(); return finish(); }
    if (STUDIO) { await studioSegment(); return finish(); }
    if (CLIMATE) { await climateSegment(); return finish(); }
    if (DOCUMENTS) { await documentSegment(); return finish(); }
    await step('home', async () => {
      await page.goto('/', { waitUntil: 'domcontentloaded' });
      await page.locator('h1').first().waitFor();
    });
    await step('challenge', async () => {
      await page.goto('/bangladesh-pilot');
      check(await page.locator('#challenge a[href^="https://"]').count() === P.challenge.facts.length, 'a fact has no source');
    });
    await step('workspace', async () => {
      await page.goto('/platform/esg');
      const want = EXPECTED.fy2526_start;
      const [s1, s2, s3] = [want.scope1_kg, want.scope2_location_kg, want.scope3_kg].map(Number);
      const text = ((s1 + s2 + s3) / 1000).toLocaleString('en-US', { maximumFractionDigits: 3 });
      await page.locator('[data-cc-total=ready]').filter({ hasText: text.split('.')[0] }).waitFor();
      check(await page.locator('[data-demo-runtime]').count() > 0, 'the demonstration banner is missing');
      await page.locator('[data-coverage="missing"][data-month="2026-02"]').waitFor(); // D-03
    });
    await liveBill();
    await step('report', async () => {
      await button(T.reports.view).first().click();
      const report = page.locator('[data-report-document="open"]');
      await report.getByRole('button', { name: new RegExp(T.activity.electricity) }).last().waitFor();
      check((await report.innerText()).includes(T.report.demo), 'the report is not marked as a demonstration');
    });
    await step('evidence', async () => { // D-07
      await page.locator('[data-report-document]').getByRole('button', { name: T.report.openRecord.replace('{{facility}}', 'Shapla Dyeing Unit (fictional)').replace('{{activity}}', T.activity.electricity).replace('{{from}}', '2026-06-01') }).click();
      const record = page.locator('[data-ledger-record]');
      await record.getByText(T.person.contributor).first().waitFor();
      await record.getByText(T.person.reviewer).first().waitFor();
      await record.locator('[data-lineage-formula]').first().waitFor();
      await record.getByRole('link', { name: T.ledgerPage.openBill }).click();
      await page.locator('[data-document-review]').getByText('electricity-dyeing-2026-06-bn.pdf').waitFor();
      await page.locator('[data-document-review] [data-page-image]').waitFor();
    });
    await step('project-file', async () => { // D-13
      await page.goto('/bangladesh-pilot#project-file');
      const field = (key) => page.locator(`[data-project-field="${key}"]`).innerText();
      check((await field('status')) === P.project.status[1], 'the project is not waiting for a verifier');
      check((await field('serial')) === P.project.serial[1], 'the project shows a serial number');
    });
    await step('proposal', async () => { // D-14
      check((await page.locator('[data-proposal]').innerText()) === P.proposal, 'the pilot is not marked as a proposal');
      await page.locator('#proposal').scrollIntoViewIfNeeded();
    });
    await step('reset', async () => { // D-15
      await page.goto('/platform/esg');
      await button(T.demoBanner.reset).click();
      await button(T.demoBanner.confirm).click();
      await page.getByText(T.demoBanner.resetDone).waitFor();
    });
    return finish();
  } catch (e) {
    if (SHOTS) await page.screenshot({ path: path.join(SHOTS, `failed-${run}-${LANG}.png`), fullPage: true }).catch(() => {});
    return { run, pass: false, error: String(e.message).split('\n').slice(0, 4).join(' '), problems: problems.slice(0, 5), steps };
  } finally {
    await context.close();
  }
}

if (SHOTS) fs.mkdirSync(SHOTS, { recursive: true });
const browser = await playwright[BROWSER].launch(BROWSER === 'chromium' && process.env.CHROMIUM_EXEC_PATH ? { executablePath: process.env.CHROMIUM_EXEC_PATH } : {});
const status = await (await fetch(`${process.env.DEMO_API || 'http://127.0.0.1:8100'}/api/esg/demo/status`)).json();
const results = [];
for (let run = 1; run <= RUNS; run += 1) {
  const started = new Date();
  const result = await rehearse(browser, run);
  results.push({ ...result, started: started.toISOString(), seconds: (Date.now() - started) / 1000 });
  console.log(`${result.pass ? 'PASS' : 'FAIL'} run ${run} ${((Date.now() - started) / 1000).toFixed(1)} s ${result.error || ''}`);
}
await browser.close();
const record = {
  commit: COMMIT,
  uncommitted_changes: execFileSync('git', ['status', '--porcelain', '--', 'src', 'inference', 'scripts'], { cwd: ROOT, encoding: 'utf8' }).trim() !== '',
  fixture: FIXTURE_ID, dataset: status.dataset, runtime: status.runtime, network: NO_NETWORK ? 'refused' : 'allowed', presenter: 'automated browser, not a person',
  segment: MONITORING ? 'monitoring' : OBSERVATORY ? 'observatory' : COMPLIANCE ? 'compliance' : STUDIO ? 'studio' : CLIMATE ? 'climate' : DOCUMENTS ? 'documents' : 'main', browser: `${BROWSER} ${browser.version()}`, language: LANG, theme: THEME, passed: results.filter((r) => r.pass).length, runs: results,
};
if (arg('out', null)) fs.writeFileSync(arg('out'), `${JSON.stringify(record, null, 2)}\n`);
process.exit(results.every((r) => r.pass) ? 0 : 1);
