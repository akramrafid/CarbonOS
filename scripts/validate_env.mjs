#!/usr/bin/env node
/**
 * Environment validation script for CarbonOS 3.0.
 * Checks for forbidden client-exposed secret prefixes, deprecated Vite variables,
 * and minimum secret strength when running in production mode.
 */
import fs from 'node:fs';

const mode = process.argv.includes('--strict') ? 'strict' : 'dev';
const errors = [];
const warnings = [];

const FORBIDDEN_PUBLIC_PATTERNS = [/SECRET/i, /KEY$/i, /PASSWORD/i, /TOKEN$/i];
for (const key of Object.keys(process.env)) {
  if (key.startsWith('NEXT_PUBLIC_') && FORBIDDEN_PUBLIC_PATTERNS.some((re) => re.test(key))) {
    errors.push(`Forbidden secret-like public env var detected: ${key}`);
  }
  if (key.startsWith('VITE_')) {
    warnings.push(`Deprecated Vite env var detected in environment: ${key} (migrate to NEXT_PUBLIC_* or server-only vars)`);
  }
}

if (mode === 'strict' || process.env.ESG_ENV === 'production') {
  const jwt = process.env.ESG_AUTH_JWT_SECRET || '';
  if (!jwt && !process.env.ESG_AUTH_JWKS_URL) {
    errors.push('Production mode requires ESG_AUTH_JWT_SECRET (>=32 chars) or ESG_AUTH_JWKS_URL.');
  } else if (jwt && jwt.length < 32) {
    errors.push('ESG_AUTH_JWT_SECRET must be at least 32 characters long.');
  }
}

for (const exampleFile of ['.env.example', 'inference/.env.example', 'backend/.env.example']) {
  if (!fs.existsSync(exampleFile)) {
    errors.push(`Missing environment template: ${exampleFile}`);
  }
}

if (warnings.length) {
  console.warn('[env:check] Warnings:');
  for (const w of warnings) console.warn(`  - ${w}`);
}

if (errors.length) {
  console.error('[env:check] FAILED:');
  for (const e of errors) console.error(`  - ${e}`);
  process.exit(1);
}

console.log(`[env:check] PASSED (mode=${mode}, templates verified, 0 forbidden NEXT_PUBLIC_* secrets).`);
