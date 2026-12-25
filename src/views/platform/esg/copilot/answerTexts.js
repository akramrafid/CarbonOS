// The Copilot service states what it found, or why it does not answer, as a code with its figures. The words are chosen
// here, in the reader's language. Nothing is calculated: kilograms become tonnes and dates become words, no more.
import { formatMonths, formatQuantity, formatTonnes, toFiniteNumber } from '../../../../lib/format.js';

const TEXT = 'workspace.copilotPage';
export const REFUSALS = ['absent_evidence', 'out_of_corpus', 'missing_value', 'ambiguous_question', 'unavailable_source', 'edition_conflict',
  'permission_denied', 'provider_unavailable', 'injection_blocked'];
export const FACTS = ['MONTH_NOT_RECORDED', 'TOTAL_CHANGE', 'SERIES_CHANGE', 'MORE_SERIES', 'RECORD_MISSING', 'RECORDS_ACROSS_MONTHS', 'BASIS_DIFFERS',
  'PERIOD_PROVISIONAL', 'CAUSE_NOT_RECORDED', 'PERIOD_STATE', 'PERIOD_NOT_CALCULATED', 'EVIDENCE_COUNT', 'DISCLOSURE_GAPS', 'CALCULATION_RUN'];
export const REASONS = ['NAME_NOT_IN_SOURCES', 'NAME_NOT_IN_PASSAGES', 'EDITION_NOT_IN_SOURCES', 'WORDS_NOT_IN_SOURCES', 'CELL_WITHOUT_VALUE',
  'ROW_NOT_IN_TABLE', 'SEVERAL_ROWS_MATCH', 'NO_CALCULATION', 'NO_MONTHLY_RECORDS', 'MONTH_WITHOUT_RECORD', 'ONE_PERIOD_ONLY', 'SCOPE3_NOT_BY_MONTH',
  'NO_LEDGER_RECORD', 'NOTHING_NAMED', 'NO_PASSAGE_ON_QUESTION'];
const NOTICES = [['Edition transition', 'ipccEdition'], ['GWP edition', 'gwpEdition'], ['Grid factor', 'gridFactor'], ['Regulatory supersession', 'ecrEdition'], ['Mixed corpus', 'mixedSources']];

/** "2026-04" as "Apr 2026"; the name of a reporting period stays as it is. */
export function when(value, language) {
  const month = /^(\d{4})-(\d{2})$/.exec(value || '');
  if (!month) return value;
  const last = new Date(Date.UTC(Number(month[1]), Number(month[2]), 0)).toISOString().slice(0, 10);
  return formatMonths(`${value}-01`, last, language);
}

/** A change with its sign in front, so that a decrease is not told by colour or a hyphen alone. */
function change(kg) {
  const number = toFiniteNumber(kg);
  if (number === null) return '—';
  return `${number > 0 ? '+' : number < 0 ? '−' : ''}${formatTonnes(Math.abs(number))}`;
}

/** The sentence for one finding, or null when this version does not know the code (the service's own text is shown then). */
export function claimText(t, claim, language) {
  const { code, params: p = {} } = claim;
  if (!FACTS.includes(code)) return null;
  const say = (key, more) => t(`${TEXT}.fact.${key}`, more);
  const status = (id) => t(`workspace.status.${id}`, id);
  const activity = p.activity_type && t(`workspace.activity.${p.activity_type}`, p.activity_type);
  const span = { from: when(p.from, language), to: when(p.to, language) };
  switch (code) {
    case 'MONTH_NOT_RECORDED': return say(code, { month: when(p.month, language), latest: when(p.latest, language) });
    case 'TOTAL_CHANGE': return [
      say(code, { ...span, scopes: p.scopes.join(' + '), fromAmount: formatTonnes(p.from_kg), toAmount: formatTonnes(p.to_kg), change: change(p.delta_kg) }),
      p.delta_pct != null && say('PERCENT', { percent: `${Number(p.delta_pct) > 0 ? '+' : ''}${String(p.delta_pct).replace('-', '−')} %` }),
      p.scopes.includes('2') && say('LOCATION_BASED'), !p.complete && say('NOT_LIKE_FOR_LIKE')].filter(Boolean).join(' ');
    case 'SERIES_CHANGE': return [
      say(code, { facility: p.facility, activity, fromAmount: formatTonnes(p.from_kg), toAmount: formatTonnes(p.to_kg), change: change(p.delta_kg) }),
      p.by_quantity_kg != null && say('SPLIT', { fromQuantity: formatQuantity(p.from_quantity), toQuantity: formatQuantity(p.to_quantity), unit: p.unit,
        byQuantity: change(p.by_quantity_kg), byFactor: change(p.by_factor_kg) })].filter(Boolean).join(' ');
    case 'RECORD_MISSING': return say(code, { facility: p.facility, activity, when: when(p.when, language) });
    case 'PERIOD_PROVISIONAL': return say(code, { period: p.period, status: status(p.status) });
    case 'PERIOD_STATE': return [say(code, { period: p.period, status: status(p.status), scope1: formatTonnes(p.scope1_kg), location: formatTonnes(p.scope2_location_kg) }),
      p.scope2_market_kg != null && say('MARKET', { market: formatTonnes(p.scope2_market_kg) }), p.blocking && say('BLOCKING')].filter(Boolean).join(' ');
    case 'PERIOD_NOT_CALCULATED': return say(code, { period: p.period, status: status(p.status) });
    case 'EVIDENCE_COUNT': return say(code, { count: p.total, states: Object.entries(p.by_status || {}).map(([id, n]) => `${status(id)}: ${n}`).join(', ') });
    case 'DISCLOSURE_GAPS': return say(code, { framework: String(p.framework).replaceAll('_', ' '), gaps: p.gaps, total: p.total, examples: (p.examples || []).join(', ') || '—' });
    case 'CALCULATION_RUN': return [say(code, { run: p.run, methodology: p.methodology, gwp: p.gwp_basis, scope1: formatTonnes(p.scope1_kg), location: formatTonnes(p.scope2_location_kg) }),
      p.blocking && say('BLOCKING')].filter(Boolean).join(' ');
    default: return say(code, { count: p.count });
  }
}

/** The kind of answer, as the key of its title: a refusal by its reason, a figure of the ledger, or words of a source. */
export function outcomeKey(answer) {
  if (REFUSALS.includes(answer.refusal_reason)) return `refusalTitle.${answer.refusal_reason}`;
  if (answer.insufficient_data) return 'insufficient';
  if (answer.answer_mode === 'supported_synthesis') return 'synthesis';
  return (answer.claims || []).some((claim) => claim.entailment_method === 'deterministic_tool_record') ? 'fromLedger' : 'grounded';
}

/** Why there is no answer, in words; null when only the general reason is known. */
export function reasonText(t, details, language) {
  const { code, terms, options, table, page, row, column, printed, month, latest } = details || {};
  if (!REASONS.includes(code)) return null;
  return t(`${TEXT}.reason.${code}`, {
    terms: (terms || []).join(', '), options: (options || []).length, table, page: page ?? '—', row, column, printed: printed || '—',
    month: when(month, language), latest: when(latest, language),
  });
}

/** Notices about editions come as fixed English sentences; the known ones have a translation. */
export function noticeText(t, text) {
  const known = NOTICES.find(([start]) => String(text).startsWith(start));
  return known ? t(`${TEXT}.notice.${known[1]}`) : null;
}
