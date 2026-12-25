// Figures as people read them: Latin digits, grouped. The browser changes the unit (kg to tonnes) and never the amount.
// A missing value has no text here (null): the caller says in words what is missing. It is never formatted as zero.

export function toFiniteNumber(value) {
  if (value === null || value === undefined || value === '') return null;
  const number = Number(value);
  return Number.isFinite(number) ? number : null;
}

const grouped = (number, minimum, maximum) => number.toLocaleString('en-US', { minimumFractionDigits: minimum, maximumFractionDigits: maximum });

/** Quantities: up to three decimals, no padding zeros unless `decimals` asks for them. */
export function formatQuantity(value, decimals = 0) {
  const number = toFiniteNumber(value);
  return number === null ? value || '—' : grouped(number, decimals, 3);
}

/** Tonnes from the service's kilograms. Tables keep three decimals so columns line up; headlines take fewer. */
export function tonnes(kg, decimals = 3) {
  const number = toFiniteNumber(kg);
  return number === null ? null : grouped(number / 1000, decimals, decimals);
}

export const formatTonnes = (kg) => { const text = tonnes(kg); return text === null ? '—' : `${text} tCO₂e`; };

const localeOf = (language) => (language === 'bn' ? 'bn-BD-u-nu-latn' : 'en-GB');
const DAY = { day: 'numeric', month: 'short', year: 'numeric', timeZone: 'UTC' };
const range = (start, end, language, parts) => {
  const [from, to] = [start, end || start].map((d) => new Date(`${String(d).slice(0, 10)}T00:00:00Z`));
  return Number.isNaN(from.getTime() + to.getTime()) ? '—' : new Intl.DateTimeFormat(localeOf(language), parts).formatRange(from, to);
};

/** "1 – 30 Apr 2026" from two ISO days; one day when they are the same. */
export const formatDates = (start, end, language) => range(start, end, language, DAY);

/** "Apr 2026" when the two days are exactly the first and the last of whole months; otherwise the days themselves. */
export function formatMonths(start, end, language) {
  const next = new Date(`${String(end).slice(0, 10)}T00:00:00Z`);
  const whole = String(start).slice(8, 10) === '01' && !Number.isNaN(next.getTime()) && next.setUTCDate(next.getUTCDate() + 1) && next.getUTCDate() === 1;
  return range(start, end, language, whole ? { month: 'short', year: 'numeric', timeZone: 'UTC' } : DAY);
}

const TIME = { day: {}, minute: { hour: '2-digit', minute: '2-digit' }, second: { hour: '2-digit', minute: '2-digit', second: '2-digit', timeZoneName: 'short' } };

/** A moment the service recorded (UTC), in the reader's own time zone. `detail`: day, minute or second (with the zone). */
export function formatMoment(at, language, detail = 'minute') {
  const text = String(at || '');
  const date = new Date(/(Z|[+-]\d\d:?\d\d)$/.test(text) ? text : `${text}Z`);
  if (Number.isNaN(date.getTime())) return '—';
  return new Intl.DateTimeFormat(localeOf(language), { day: 'numeric', month: 'short', year: 'numeric', ...TIME[detail] }).format(date);
}
