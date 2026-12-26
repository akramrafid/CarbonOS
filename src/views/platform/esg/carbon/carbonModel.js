// The display logic of carbon projects, without the browser: which sign a state gets, how far a project is, and how a block of
// units is divided. It never works out whether something applies, counts or is additional: the service says that.

// Nothing gets the green tick here. An internal decision is information, and what outside bodies wrote is shown in words.
export const TONE = {
  state: { WAITING: 'waiting', ACCEPTED: 'info', RETURNED: 'danger', VOIDED: 'neutral', SUPERSEDED: 'neutral' },
  stage: { DRAFT: 'neutral', IN_PREPARATION: 'waiting', UNDER_INTERNAL_REVIEW: 'waiting', INTERNALLY_REVIEWED: 'info', WITH_OUTSIDE_REVIEWER: 'waiting', MONITORING: 'info', SUSPENDED: 'neutral', WITHDRAWN: 'danger', CLOSED: 'neutral' },
  verdict: { APPLICABLE: 'info', POTENTIALLY_APPLICABLE: 'waiting', NOT_APPLICABLE: 'danger', INSUFFICIENT_EVIDENCE: 'waiting', NOT_EVALUATED: 'neutral', REQUIRES_SPECIALIST_REVIEW: 'waiting' },
  result: { SHOWN_WITH_EVIDENCE: 'info', NOT_SHOWN: 'neutral', CONTRADICTED: 'danger', SPECIALIST_NEEDED: 'waiting', STATED_ONLY: 'waiting' },
  methodState: { ACTIVE: 'info', PROPOSED: 'waiting', INACTIVE: 'danger', NOT_YET: 'neutral' },
  'baseline.state': { NOT_EVALUATED: 'neutral', EVIDENCE_GAPS: 'waiting', REQUIRES_SPECIALIST_REVIEW: 'info' },
  'additionality.state': { NOT_EVALUATED: 'neutral', CONTRADICTED: 'danger', EVIDENCE_GAPS: 'waiting', REQUIRES_SPECIALIST_REVIEW: 'waiting', READY_FOR_OUTSIDE_REVIEW: 'info' },
  'risk.state': { NOT_ASSESSED: 'neutral', STATED_ONLY: 'waiting', WITH_EVIDENCE: 'info' },
  'risk.permanenceState': { NOT_EVALUATED: 'neutral', NO_STORAGE: 'info', REQUIRES_SPECIALIST_REVIEW: 'waiting', INSUFFICIENT_EVIDENCE: 'waiting', RISK_TOO_HIGH: 'danger', RATED_BY_OFFICIAL_TOOL: 'info' },
  level: { BLOCKS: 'danger', WARNING: 'waiting', NOTE: 'neutral' },
  outsideState: { NONE_RECORDED: 'neutral', STATEMENT_POSITIVE: 'info', STATEMENT_QUALIFIED: 'waiting', STATEMENT_NEGATIVE: 'danger' },
  grant: { INVITED: 'waiting', ACTIVE: 'info', DECLINED: 'neutral', ENDED: 'neutral' },
  conclusion: { FINDINGS_OPEN: 'waiting', COMMENTS_ONLY: 'info', NO_FURTHER_COMMENTS: 'info' },
};

export const PATH = ['DRAFT', 'IN_PREPARATION', 'UNDER_INTERNAL_REVIEW', 'INTERNALLY_REVIEWED', 'WITH_OUTSIDE_REVIEWER', 'MONITORING'];
export const CATEGORIES = ['AFFORESTATION', 'MANGROVE', 'AGRICULTURE', 'BIOCHAR', 'RENEWABLE_ENERGY', 'ENERGY_EFFICIENCY', 'METHANE', 'OTHER'];
export const STAGES = [...PATH, 'SUSPENDED', 'WITHDRAWN', 'CLOSED'];

/** Each step with its place: passed, now or later. A project that is paused, withdrawn or closed stands beside the path. */
export function path(stage) {
  const at = PATH.indexOf(stage);
  return PATH.map((id, i) => ({ id, place: at < 0 ? 'later' : i < at ? 'passed' : i === at ? 'now' : 'later' }));
}

/** The next step forward, and the ways out of the path. */
export function stepsOf({ stage, steps }) {
  const ahead = steps.find((s) => PATH.indexOf(s.to) > PATH.indexOf(stage));
  return { ahead: ahead || null, others: steps.filter((s) => s !== ahead) };
}

const PLACE = [[/^(METHOD|METHOD_.*)$/, 'method'], [/^(BASELINE|ADDITIONALITY)_/, 'case'], [/^(RISK|RISKS|PERMANENCE)_/, 'risk'], [/^PERIOD_/, 'monitoring'], [/^(DESCRIPTION|PROJECT|INTEGRITY)_/, 'overview'], [/^(CORRECTIONS|INTEREST)_/, 'review'], [/^NO_OUTSIDE_/, 'outside']];
/** The part of the project where a missing thing is done. */
export const partFor = (code) => PLACE.find(([pattern]) => pattern.test(code))?.[1] || 'overview';

/** Whether the description and the assessments can be changed, and if not, why. */
export const locked = (project, can) => (!can.write ? 'readOnly' : ['WITHDRAWN', 'CLOSED'].includes(project.stage) ? 'over' : ['DRAFT', 'IN_PREPARATION'].includes(project.stage) ? null : 'fixed');

/** What evidence may do: its own reason when it does not count. */
export const fitOf = (e) => (e.counts ? 'COUNTS' : e.why_not);

const USED = ['RETIRED', 'CANCELLED', 'TRANSFERRED'];
/** A block from its first to its last number as parts that touch: what is left, waits or was used. Numbers whose entry is not in the answer are UNLISTED. */
export function divide(lot) {
  const size = lot.last_no - lot.first_no + 1;
  const known = [...lot.left.map((x) => ({ kind: 'LEFT', from: x.first_no, to: x.last_no })),
    ...lot.entries.filter((e) => USED.includes(e.kind) && ['ACCEPTED', 'WAITING'].includes(e.state)).map((e) => ({ kind: e.state === 'WAITING' ? 'WAITING' : e.kind, from: e.first_no, to: e.last_no }))].sort((a, b) => a.from - b.from);
  const out = [];
  let at = lot.first_no;
  const put = (kind, from, to) => out.push({ kind, from, to, share: (to - from + 1) / size });
  for (const part of known) {
    if (part.from > at) put('UNLISTED', at, part.from - 1);
    put(part.kind, part.from, part.to);
    at = part.to + 1;
  }
  if (at <= lot.last_no) put('UNLISTED', at, lot.last_no);
  return out;
}

/** Serial numbers as the registry writes them. */
export const serials = (lot, first = lot.first_no, last = lot.last_no) => [lot.prefix, first === last ? first : `${first}–${last}`, lot.suffix].filter((x) => x !== '').join(' ');

/** "yes", "no" or nothing. Nothing stays nothing: it is never sent as a no. */
export const yesNo = (text) => (text === 'yes' ? true : text === 'no' ? false : null);
export const asYesNo = (value) => (value === true ? 'yes' : value === false ? 'no' : '');
export const numberOr = (text) => (text === undefined || text === null || String(text).trim() === '' ? null : Number(text));

/** The bars of the sensitivity on one common line, in percent of its width. */
export function bars(rows, result) {
  const ends = rows.flatMap((r) => [Number(r.low), Number(r.high)]).concat(Number(result));
  const [min, max] = [Math.min(...ends), Math.max(...ends)];
  const at = (v) => (max === min ? 50 : ((Number(v) - min) / (max - min)) * 100);
  return { middle: at(result), rows: rows.map((r) => ({ ...r, left: Math.min(at(r.low), at(r.high)), width: Math.abs(at(r.high) - at(r.low)) })) };
}
