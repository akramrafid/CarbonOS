#!/usr/bin/env node
/**
 * Reproducible Lighthouse baseline runner for CarbonOS 3.0 (Phase 01A).
 * Runs headless Chromium via Playwright's cached binary and captures
 * Desktop and Mobile (simulated Moto G Power / 4G throttling) profiles.
 */
import fs from 'node:fs';
import path from 'node:path';
import { chromium } from '@playwright/test';
import lighthouse from 'lighthouse';

const BASE_URL = process.env.QA_BASE_URL || 'http://127.0.0.1:3105';
const OUT_BASE = process.env.QA_OUT_DIR || 'docs/carbonos-v3/phase-01a';
const OUT_FILE = path.resolve(OUT_BASE, process.env.QA_OUT_FILE || 'logs/lighthouse-baseline.json');
fs.mkdirSync(path.dirname(OUT_FILE), { recursive: true });

const ROUTES = process.env.QA_ROUTES
  ? process.env.QA_ROUTES.split(',').map((r) => r.trim()).filter(Boolean)
  : ['/', '/platform/esg', '/carbon-monitoring', '/platform/marketplace'];
// Repeat each profile/route pair to report a median and range (Phase 02 asks for >= 3 runs).
const RUNS = Math.max(1, Number.parseInt(process.env.QA_RUNS || '1', 10) || 1);

function median(values) {
  const sorted = [...values].sort((a, b) => a - b);
  const mid = Math.floor(sorted.length / 2);
  return sorted.length % 2 ? sorted[mid] : (sorted[mid - 1] + sorted[mid]) / 2;
}

const PROFILES = [
  {
    name: 'desktop',
    settings: {
      formFactor: 'desktop',
      screenEmulation: { mobile: false, width: 1440, height: 900, deviceScaleFactor: 1, disabled: false },
      throttling: { rttMs: 40, throughputKbps: 10240, cpuSlowdownMultiplier: 1, requestLatencyMs: 0, downloadThroughputKbps: 0, uploadThroughputKbps: 0 },
      onlyCategories: ['performance', 'accessibility', 'best-practices', 'seo'],
    },
  },
  {
    name: 'mobile-4g',
    settings: {
      formFactor: 'mobile',
      screenEmulation: { mobile: true, width: 390, height: 844, deviceScaleFactor: 2, disabled: false },
      throttlingMethod: 'simulate',
      throttling: { rttMs: 150, throughputKbps: 1638.4, cpuSlowdownMultiplier: 4 },
      onlyCategories: ['performance', 'accessibility', 'best-practices', 'seo'],
    },
  },
];

async function run() {
  const execPath = process.env.CHROMIUM_EXEC_PATH || undefined;
  const port = 9229;
  const browser = await chromium.launch({
    headless: true,
    executablePath: execPath,
    args: [`--remote-debugging-port=${port}`, '--no-sandbox', '--disable-dev-shm-usage'],
  });

  const results = {
    baseUrl: BASE_URL,
    executedAt: new Date().toISOString(),
    browserVersion: browser.version(),
    deviceProfiles: PROFILES.map((p) => ({ name: p.name, formFactor: p.settings.formFactor, throttling: p.settings.throttling })),
    runs: [],
  };
  // Optional: QA_PROFILES=mobile-4g runs one profile; QA_LHR_DIR keeps every full report and trace as evidence.
  const wanted = process.env.QA_PROFILES?.split(',').map((p) => p.trim());
  const lhrDir = process.env.QA_LHR_DIR ? path.resolve(process.env.QA_LHR_DIR) : null;
  if (lhrDir) fs.mkdirSync(lhrDir, { recursive: true });

  try {
    for (const profile of PROFILES.filter((p) => !wanted || wanted.includes(p.name))) {
      for (const route of ROUTES) {
        for (let runIndex = 1; runIndex <= RUNS; runIndex += 1) {
          const url = `${BASE_URL}${route}`;
          const runnerResult = await lighthouse(url, {
            port,
            output: 'json',
            logLevel: 'error',
            ...profile.settings,
          });
          const lhr = runnerResult.lhr;
          results.lighthouseVersion = lhr.lighthouseVersion;
          if (lhrDir) {
            const stem = `${profile.name}-${route.replace(/[^a-z0-9]+/gi, '_')}-${runIndex}`;
            fs.writeFileSync(path.join(lhrDir, `${stem}.lhr.json`), JSON.stringify(lhr));
            fs.writeFileSync(path.join(lhrDir, `${stem}.trace.json`), JSON.stringify(runnerResult.artifacts.Trace));
          }
          const a = lhr.audits;
          const resourceSummary = a['resource-summary']?.details?.items ?? [];
          const scriptItem = resourceSummary.find((item) => item.resourceType === 'script');
          results.runs.push({
            profile: profile.name,
            route,
            run: runIndex,
            runtimeError: lhr.runtimeError?.code ?? null,
            // Runner CPU speed: simulated TBT scales with it, so runs on different runners are not comparable alone.
            benchmarkIndex: lhr.environment?.benchmarkIndex ?? null,
            scores: {
              performance: Math.round((lhr.categories.performance?.score ?? 0) * 100),
              accessibility: Math.round((lhr.categories.accessibility?.score ?? 0) * 100),
              bestPractices: Math.round((lhr.categories['best-practices']?.score ?? 0) * 100),
              seo: Math.round((lhr.categories.seo?.score ?? 0) * 100),
            },
            metrics: {
              fcpMs: Math.round(a['first-contentful-paint']?.numericValue ?? 0),
              lcpMs: Math.round(a['largest-contentful-paint']?.numericValue ?? 0),
              tbtMs: Math.round(a['total-blocking-time']?.numericValue ?? 0),
              cls: Number((a['cumulative-layout-shift']?.numericValue ?? 0).toFixed(4)),
              speedIndexMs: Math.round(a['speed-index']?.numericValue ?? 0),
              totalByteWeightKB: Math.round((a['total-byte-weight']?.numericValue ?? 0) / 1024),
              scriptTransferKB: Math.round((scriptItem?.transferSize ?? 0) / 1024),
            },
          });
        }
      }
    }
  } finally {
    await browser.close();
  }

  const groups = new Map();
  // Runs Lighthouse aborted (runtimeError, e.g. NO_LCP) score 0 and are counted, not averaged in.
  for (const r of results.runs.filter((run) => !run.runtimeError)) {
    const key = `${r.profile} ${r.route}`;
    if (!groups.has(key)) groups.set(key, []);
    groups.get(key).push(r);
  }
  results.summary = [...groups.entries()].map(([key, runs]) => {
    const [profile, route] = key.split(' ');
    const stat = (pick) => {
      const values = runs.map(pick);
      return { median: median(values), min: Math.min(...values), max: Math.max(...values) };
    };
    return {
      profile,
      route,
      runs: runs.length,
      erroredRuns: results.runs.filter((r) => r.profile === profile && r.route === route && r.runtimeError).length,
      performance: stat((r) => r.scores.performance),
      accessibility: stat((r) => r.scores.accessibility),
      lcpMs: stat((r) => r.metrics.lcpMs),
      fcpMs: stat((r) => r.metrics.fcpMs),
      tbtMs: stat((r) => r.metrics.tbtMs),
      cls: stat((r) => r.metrics.cls),
      totalByteWeightKB: stat((r) => r.metrics.totalByteWeightKB),
      scriptTransferKB: stat((r) => r.metrics.scriptTransferKB),
    };
  });

  fs.writeFileSync(OUT_FILE, JSON.stringify(results, null, 2));
  console.log(`Saved Lighthouse baseline to ${OUT_FILE}`);
  for (const r of results.runs) {
    console.log(
      `${r.profile.padEnd(10)} ${r.route.padEnd(22)} ${r.runtimeError ? `[${r.runtimeError}] ` : ''}| Perf:${r.scores.performance} A11y:${r.scores.accessibility} BP:${r.scores.bestPractices} SEO:${r.scores.seo} | LCP:${r.metrics.lcpMs}ms TBT:${r.metrics.tbtMs}ms CLS:${r.metrics.cls} Size:${r.metrics.totalByteWeightKB}KB`
    );
  }
}

run().catch((err) => {
  console.error(err);
  process.exit(1);
});
