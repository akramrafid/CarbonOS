'use client';

import React from 'react';
import {
  SolarCheckCircle,
  SolarCloseCircle,
  SolarArrowRight,
  SolarDanger,
  SolarFingerprint,
} from '../../ui/PremiumIcon';

const kwh = (value) => Number(value).toLocaleString('en-US');
const mono = 'tabular-nums';

function Ingest({ copy, data, digest }) {
  return (
    <div className="space-y-3">
      <div className="rounded-md border border-border-subtle bg-bg-surface p-4">
        <p className="flex items-center gap-2 text-caption font-semibold text-fg-secondary">
          <SolarFingerprint size={16} aria-hidden="true" className="text-fg-accent" />
          {copy.digestLabel}
        </p>
        <p data-demo-digest={digest.state} className={`${mono} mt-2 break-all text-[13px] leading-relaxed text-fg-primary`}>
          {digest.state === 'ready' && digest.value}
          {digest.state === 'pending' && copy.digestPending}
          {digest.state === 'unavailable' && copy.digestUnavailable}
        </p>
        <p className={`${mono} mt-2 text-caption text-fg-muted`}>{data.invoice.documentId}</p>
      </div>
      <p className="text-caption text-fg-muted">{copy.detail}</p>
    </div>
  );
}

function Preprocess({ copy }) {
  return (
    <div className="space-y-3">
      <ol className="flex flex-wrap items-center gap-2">
        {copy.steps.map((step, index) => (
          <li key={step} className="flex items-center gap-2">
            <span className="rounded-full border border-border-strong bg-bg-surface px-3 py-1.5 text-caption font-medium text-fg-primary">{step}</span>
            {index < copy.steps.length - 1 && <SolarArrowRight size={15} aria-hidden="true" className="text-fg-muted" />}
          </li>
        ))}
      </ol>
      <p className="text-caption text-fg-muted">{copy.detail}</p>
    </div>
  );
}

function Extract({ copy, fields, data }) {
  const { invoice } = data;
  const rows = [
    ['account', invoice.account],
    ['period', `${invoice.periodStart} → ${invoice.periodEnd}`],
    ['previous', `${kwh(invoice.previousReadingKwh)} kWh`],
    ['current', `${kwh(invoice.currentReadingKwh)} kWh`],
    ['units', `${kwh(invoice.unitsKwh)} kWh`],
  ];
  return (
    <div className="space-y-3">
      <div className="overflow-x-auto rounded-md border border-border-subtle bg-bg-surface">
        <table className="w-full min-w-[26rem] text-left text-caption">
          <thead className="border-b border-border-subtle text-fg-muted">
            <tr>{copy.columns.map((c) => <th key={c} scope="col" className="px-3 py-2 font-semibold">{c}</th>)}</tr>
          </thead>
          <tbody>
            {rows.map(([key, value]) => (
              <tr key={key} className="border-b border-border-subtle last:border-0">
                <th scope="row" className="px-3 py-2 font-medium text-fg-secondary">{fields[key]}</th>
                <td className={`${mono} px-3 py-2 text-fg-primary`}>{value}</td>
                <td className="px-3 py-2 text-fg-muted">{copy.source}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="text-caption text-fg-muted">{copy.detail}</p>
    </div>
  );
}

function Evidence({ copy, fields, data }) {
  return (
    <div className="space-y-3">
      <ul className="space-y-2">
        {['units', 'period'].map((key) => {
          const b = data.fieldBoxes[key];
          return (
            <li key={key} className="rounded-md border border-border-subtle bg-bg-surface px-3 py-2 text-caption">
              <span className="font-semibold text-fg-primary">{fields[key]}</span>
              <span className={`${mono} ml-2 text-fg-muted`}>
                {`p.1 · [${b.left}%, ${b.top}%] → [${b.left + b.width}%, ${b.top + b.height}%]`}
              </span>
            </li>
          );
        })}
      </ul>
      <p className="text-caption text-fg-muted">{copy.detail}</p>
    </div>
  );
}

function Review({ copy, data }) {
  const { invoice } = data;
  const consistent = Number(invoice.currentReadingKwh) - Number(invoice.previousReadingKwh) === Number(invoice.unitsKwh);
  const checks = [consistent, invoice.periodStart.slice(0, 7) === invoice.periodEnd.slice(0, 7), data.activity.inBoundary];
  return (
    <div className="space-y-3">
      <ul className="space-y-2">
        {copy.checklist.map((item, index) => {
          const Icon = checks[index] ? SolarCheckCircle : SolarCloseCircle;
          return (
            <li key={item} className="flex items-start gap-2.5 text-ui text-fg-primary">
              <Icon size={16} aria-hidden="true" className={`mt-0.5 shrink-0 ${checks[index] ? 'text-fg-accent' : 'text-[color:var(--color-status-error)]'}`} />
              <span>{item}</span>
            </li>
          );
        })}
      </ul>
      <p className="inline-flex items-center gap-2 rounded-full border border-accent/40 bg-accent/10 px-3 py-1 text-caption font-semibold text-fg-accent">
        <SolarCheckCircle size={15} aria-hidden="true" />
        {copy.statusLabel}
      </p>
      <p className="text-caption text-fg-muted">{copy.separation}</p>
    </div>
  );
}

function FactorStage({ copy, data }) {
  const { factor } = data;
  const values = [
    `${factor.id} · v${factor.version}`,
    `${factor.value} kgCO₂e/${factor.unit}`,
    `electricity · location · ${factor.kind}`,
    factor.region,
    factor.gwpBasis,
    factor.source,
  ];
  return (
    <div className="space-y-3">
      <dl className="grid grid-cols-[minmax(6rem,auto)_1fr] gap-x-4 gap-y-1.5 rounded-md border border-border-subtle bg-bg-surface p-4 text-caption">
        {copy.rows.map((label, index) => (
          <React.Fragment key={label}>
            <dt className="text-fg-muted">{label}</dt>
            <dd className={`${mono} break-words text-fg-primary`}>{values[index]}</dd>
          </React.Fragment>
        ))}
      </dl>
      <p role="note" className="flex items-start gap-2.5 rounded-md border border-status-warning/60 bg-status-warning/10 p-3 text-caption leading-relaxed text-fg-primary">
        <SolarDanger size={18} aria-hidden="true" className="mt-0.5 shrink-0 text-[color:var(--color-status-warning)]" />
        <span>{copy.placeholderWarning}</span>
      </p>
    </div>
  );
}

function Calculate({ copy, data }) {
  const line = data.lines[0];
  return (
    <div className="space-y-4">
      <p className={`${mono} rounded-md border border-border-subtle bg-bg-surface p-4 text-[13px] leading-relaxed text-fg-primary`}>
        {line.formula}
      </p>
      <p className="flex flex-wrap items-baseline gap-x-3 gap-y-1">
        <span className={`${mono} font-display text-4xl font-bold text-fg-primary`}>{line.emissionsTonnes}</span>
        <span className="text-ui font-semibold text-fg-secondary">tCO₂e</span>
        <span className="text-caption text-fg-muted">{copy.resultLabel}</span>
      </p>
      <p className="text-caption text-fg-muted">{copy.detail}</p>
    </div>
  );
}

function Ledger({ copy, data }) {
  const lineage = [data.activity.id, `${data.factor.id}@v${data.factor.version}`, data.methodologyVersion, data.invoice.documentId];
  return (
    <div className="space-y-3">
      <div className="overflow-x-auto rounded-md border border-border-subtle bg-bg-surface">
        <table className="w-full min-w-[26rem] text-left text-caption">
          <thead className="border-b border-border-subtle text-fg-muted">
            <tr>{copy.columns.map((c) => <th key={c} scope="col" className="px-3 py-2 font-semibold">{c}</th>)}</tr>
          </thead>
          <tbody>
            {data.lines.map((line) => (
              <tr key={line.method} className="border-b border-border-subtle last:border-0">
                <th scope="row" className="px-3 py-2 font-medium text-fg-primary">{copy.methods[line.method]}</th>
                <td className={`${mono} px-3 py-2 text-fg-secondary`}>{data.factor.id}</td>
                <td className={`${mono} px-3 py-2 text-fg-primary`}>{line.emissionsKg}</td>
                <td className={`${mono} px-3 py-2 font-semibold text-fg-primary`}>{line.emissionsTonnes}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="rounded-md border border-border-strong/60 p-3 text-caption leading-relaxed text-fg-secondary">
        <span className="mr-2 rounded-sm bg-fg-primary/10 px-1.5 py-0.5 font-mono text-caption font-semibold text-fg-primary">
          {copy.disclosureLabel} · {data.disclosures[0].code}
        </span>
        {copy.disclosure}
      </p>
      <p className="text-caption text-fg-muted">
        <span className="font-semibold text-fg-secondary">{copy.lineageLabel}: </span>
        <span className={mono}>{lineage.join(' → ')}</span>
      </p>
    </div>
  );
}

function Report({ copy }) {
  return (
    <div className="space-y-3">
      <ul className="space-y-2">
        {copy.mappings.map((m) => (
          <li key={m.ref} className="flex flex-col gap-1 rounded-md border border-border-subtle bg-bg-surface px-3 py-2 sm:flex-row sm:items-center sm:gap-3">
            <span className={`${mono} shrink-0 text-caption font-semibold text-fg-accent`}>{m.ref}</span>
            <span className="text-caption text-fg-primary">{m.title}</span>
          </li>
        ))}
      </ul>
      <p className="text-caption leading-relaxed text-fg-muted">{copy.mappingNote}</p>
    </div>
  );
}

const STAGE_VIEWS = {
  ingest: Ingest,
  preprocess: Preprocess,
  extract: Extract,
  evidence: Evidence,
  review: Review,
  factor: FactorStage,
  calculate: Calculate,
  ledger: Ledger,
  report: Report,
};

/** Stage-specific evidence widget for the bill-to-carbon demonstration. */
export default function DemoStageDetail({ stageId, copy, fields, data, digest }) {
  const View = STAGE_VIEWS[stageId];
  return <View copy={copy} fields={fields} data={data} digest={digest} />;
}
