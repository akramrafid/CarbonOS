/**
 * Pilot brief: validation and plain-text assembly for /pilot. Runs only in the browser tab; nothing is transmitted.
 */
export const PILOT_FIELDS = ['name', 'email', 'organisation', 'role', 'segment', 'sites', 'period', 'goals'];
export const PILOT_REQUIRED = ['name', 'email', 'organisation', 'goals'];
export const PILOT_SEGMENTS = ['rmg', 'manufacturing', 'developer', 'agriculture', 'other'];
export const PILOT_LIMITS = { name: 120, email: 254, organisation: 160, role: 120, segment: 32, sites: 600, period: 120, goals: 1500 };

const EMAIL_PATTERN = /^[^\s@<>()[\]\\,;:"]+@[^\s@<>()[\]\\,;:"]+\.[a-z]{2,}$/i;
// Control characters except newline and tab.
const CONTROL_CHARS = /[\u0000-\u0008\u000B\u000C\u000E-\u001F\u007F]/g;
const MAILTO_BODY_LIMIT = 1800;

export function normalisePilotBrief(values) {
  return Object.fromEntries(
    PILOT_FIELDS.map((field) => [field, String(values?.[field] ?? '').replace(/\r\n?/g, '\n').replace(CONTROL_CHARS, '').trim()]),
  );
}

/** Returns { field: errorKey } for invalid fields; an empty object means valid. */
export function validatePilotBrief(values) {
  const clean = normalisePilotBrief(values);
  const errors = {};
  for (const field of PILOT_REQUIRED) {
    if (!clean[field]) errors[field] = field;
  }
  if (clean.email && !EMAIL_PATTERN.test(clean.email)) errors.email = 'email';
  if (clean.segment && !PILOT_SEGMENTS.includes(clean.segment)) errors.segment = 'segment';
  for (const field of PILOT_FIELDS) {
    if (clean[field].length > PILOT_LIMITS[field]) errors[field] = 'tooLong';
  }
  return errors;
}

/** Plain-text brief (never rendered as HTML). `copy` is the localised pilot copy; `date` is YYYY-MM-DD. */
export function buildPilotBriefText(values, copy, date) {
  const clean = normalisePilotBrief(values);
  const answer = (field) => {
    if (field === 'segment') return clean.segment ? copy.segments[clean.segment] ?? clean.segment : '—';
    return clean[field] || '—';
  };
  return [
    'CarbonOS pilot brief',
    `Prepared: ${date}`,
    '',
    ...PILOT_FIELDS.map((field) => `${copy.fields[field]}: ${answer(field)}`),
    '',
    'This brief was prepared in the browser and has not been sent by the website.',
  ].join('\n');
}

const LONE_SURROGATE = /[\uD800-\uDBFF](?![\uDC00-\uDFFF])|(?<![\uD800-\uDBFF])[\uDC00-\uDFFF]/g;

/**
 * mailto: link whose encoded body stays under ~1.8 KB, a size mail clients reliably accept.
 * Truncates on code points, never inside a surrogate pair (encodeURIComponent throws on a lone surrogate).
 */
export function buildMailtoHref(email, subject, body) {
  const chars = Array.from(String(body).replace(LONE_SURROGATE, '\uFFFD'));
  let count = chars.length;
  while (count > 0 && encodeURIComponent(chars.slice(0, count).join('')).length > MAILTO_BODY_LIMIT) {
    count = Math.floor(count * 0.9);
  }
  const text = chars.slice(0, count).join('');
  const encodedBody = encodeURIComponent(count === chars.length ? text : `${text.trimEnd()}\n…`);
  return `mailto:${encodeURIComponent(email)}?subject=${encodeURIComponent(subject)}&body=${encodedBody}`;
}
