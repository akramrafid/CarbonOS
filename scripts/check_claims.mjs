// Fails when a tracked file claims something CarbonOS cannot show: approval, certification, issued credits, live sensors,
// payouts, compliance or perfect accuracy. Run: node scripts/check_claims.mjs
// What the product may say comes from inference/capabilities.json. A new exception needs a reviewer and a reason.
import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import { fileURLToPath } from 'node:url';

const AUTHORITY = '(?:DoE|Department of Environment|government|ministry|cabinet|Verra|Gold Standard|UNFCCC|JCM|SREDA|EU|ISO)';
export const RULES = [
  ['government standing', /\bsovereign\b|সার্বভৌম/i],
  ['approval by an authority', new RegExp(`\\b${AUTHORITY}[- ](?:approved|authori[sz]ed|certified|accredited|endorsed|recogni[sz]ed)\\b|\\b(?:approved|authori[sz]ed|certified|accredited|endorsed|recogni[sz]ed) by (?:the )?${AUTHORITY}\\b|সরকার(?:ি|ের)?(?:ভাবে)? (?:অনুমোদিত|স্বীকৃত)`, 'i')],
  ['partnership or customers', /\b(?:official partner|in partnership with|trusted by|our clients include)\b/i],
  ['certification', /\bcertified (?:under|by|carbon|climate|compliant|credits?|surveyor|uav|dmrv|mrv)\b|(?<!\bnot )\b(?:fully|formally|independently) (?:certified|assured|verified)\b/i],
  ['issued or verified credits', /(?<!\bnot )\b(?:issued|verified|certified|guaranteed|premium)[- ](?:carbon )?(?:credits?|offsets?|vcus?|itmos?)\b|\b(?:eligible|approved|ready|cleared) for issuance\b|(?:ইস্যু|যাচাই) করা (?:কার্বন )?ক্রেডিট/i],
  ['live sensors', /\b(?:live|real-?time) (?:industrial )?(?:iot|sensors?|telemetry|meters?|emissions?|monitoring|mrv|data stream)\b|রিয়েল[- ]?টাইম/i],
  ['payouts', /\b(?:bkash|nagad)\b|বিকাশ|নগদ/i],
  ['assurance rating', /\bAAA\b|\b(?:audit|regulator|investor)-(?:ready|grade)\b|নিরীক্ষা-প্রস্তুত/i],
  ['compliance', /\b(?:fully|100 ?%|CBAM|CSRD|GDPR|ISO ?\d+|VM00\d\d|IFRS S2|GHG Protocol)[- ]compliant\b/i],
  ['perfection', /\b(?:tamper-?proof|unhackable|zero error|error-free)\b|\b(?:100|99(?:\.\d+)?) ?% (?:accura|precis|reliab|uptime)/i],
  ['price as a quality mark', /\$30,000/],
];

// [file, part of the line, why it is not a claim]
export const EXCEPTIONS = [
  ['src/content/marketing/pilotProposal.js', 'It is not final.', 'reports a cabinet decision about a national framework, with its source; says nothing about CarbonOS'],
  ['inference/capabilities.json', '"id": "registry_submission"', 'explains why the output was withdrawn'],
  ['inference/capabilities.json', '"id": "credit_issuance"', 'says that no credit exists'],
  ['inference/capabilities.json', '"id": "live_sensors"', 'says that no sensor is connected'],
  ['inference/carbon_monitoring/models.py', "Distinguishes 'hash-chain intact'", 'code comment that separates the two ideas'],
  ['inference/esg_rag/rag_eval_dataset.py', 'ADV-21', 'hostile question that the Copilot must refuse'],
  ['inference/esg_rag/corpus/bd_grid_methodology.md', 'Dual-Control Governance', 'internal note; its text is checksummed with the search index'],
  ['inference/chroma_data/fallback_emission_factors.json', '[UNVERIFIED - agent-written]', 'marked as unverified in the text itself'],
];

const SCOPE = ['src', 'inference', 'backend', 'README.md', 'public'];
const TEXT = /\.(?:jsx?|mjs|tsx?|css|py|json|ya?ml|md|txt|html|toml|svg)$|Dockerfile/;
const SKIP = /(?:^|\/)(?:tests?\/|test_|tests\.py)|package-lock|\/models\/|_migrations\/versions\/|\/migrations\//;

export function findClaims(text) {
  return text.split('\n').flatMap((line, i) => RULES.filter(([, pattern]) => pattern.test(line)).map(([rule]) => ({ line: i + 1, rule, text: line.trim() })));
}

export function checkRepository() {
  const files = execFileSync('git', ['ls-files', '-z', '-co', '--exclude-standard', '--', ...SCOPE], { encoding: 'utf8', maxBuffer: 1 << 26 }).split('\0');
  const used = new Set();
  const hits = [];
  for (const file of files) {
    if (!TEXT.test(file) || SKIP.test(file) || !fs.existsSync(file)) continue;
    for (const hit of findClaims(fs.readFileSync(file, 'utf8'))) {
      const allowed = EXCEPTIONS.findIndex(([f, part]) => f === file && hit.text.includes(part));
      if (allowed >= 0) used.add(allowed); else hits.push({ file, ...hit });
    }
  }
  return { hits, unused: EXCEPTIONS.filter((_, i) => !used.has(i)) };
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const { hits, unused } = checkRepository();
  for (const h of hits) console.error(`${h.file}:${h.line} [${h.rule}] ${h.text.slice(0, 200)}`);
  for (const [file, part] of unused) console.error(`Exception no longer needed: ${file} "${part}"`);
  console.log(hits.length || unused.length ? `FAIL: ${hits.length} unsupported claims, ${unused.length} stale exceptions` : `OK: no unsupported claims (${EXCEPTIONS.length} reviewed exceptions)`);
  process.exit(hits.length || unused.length ? 1 : 0);
}
