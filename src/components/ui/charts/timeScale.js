// The arithmetic of a time chart: where the axis starts, which steps it has, and where a line is interrupted.

/** A readable axis: round steps, and from zero unless every value lies far above it. */
export function axis(values) {
  const known = values.filter((v) => Number.isFinite(v));
  if (!known.length) return null;
  const high = Math.max(...known);
  const low = Math.min(...known);
  const from = low >= 0 && low < high * 0.5 ? 0 : low;
  const span = high - from || Math.abs(high) || 1;
  const power = 10 ** Math.floor(Math.log10(span / 4));
  const step = [1, 2, 2.5, 5, 10].map((m) => m * power).find((s) => span / s <= 4.0001);
  const start = Math.floor(from / step) * step;
  const count = Math.max(1, Math.ceil((high - start) / step - 1e-9));
  return { min: start, max: start + count * step, ticks: Array.from({ length: count + 1 }, (_, i) => start + i * step) };
}

/** Unbroken pieces of a line: a missing month interrupts it, because nobody knows the value there. */
export function pieces(rows, key) {
  const out = [];
  rows.forEach((row, i) => {
    if (!Number.isFinite(row[key])) return;
    const last = out.at(-1);
    if (last && last.at(-1)[0] === i - 1) last.push([i, row[key]]); else out.push([[i, row[key]]]);
  });
  return out;
}
