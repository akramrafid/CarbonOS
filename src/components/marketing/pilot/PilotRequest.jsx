'use client';

import React, { useEffect, useRef, useState } from 'react';
import Link from 'next/link';
import {
  SolarCheckCircle,
  SolarCopy,
  SolarDownload,
  SolarMail,
  SolarPen,
  SolarArrowRight,
} from '../../ui/PremiumIcon';
import { useMarketingCopy } from '../useMarketingCopy';
import { Button } from '../../ui/Button';
import {
  PILOT_FIELDS,
  PILOT_LIMITS,
  PILOT_REQUIRED,
  PILOT_SEGMENTS,
  validatePilotBrief,
  buildPilotBriefText,
  buildMailtoHref,
} from '../../../lib/marketing/pilotBrief';
import { getPilotContactEmail } from '../../../lib/site';

const EMPTY = Object.fromEntries(PILOT_FIELDS.map((f) => [f, '']));
const CONTROL =
  'w-full rounded-control border bg-bg-surface px-3 py-2.5 text-ui text-fg-primary placeholder:text-fg-muted transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent';
const MULTILINE = new Set(['sites', 'goals']);
const AUTOCOMPLETE = { name: 'name', email: 'email', organisation: 'organization', role: 'organization-title' };

function Field({ field, copy, value, error, onChange }) {
  const id = `pilot-${field}`;
  const errorId = `${id}-error`;
  const required = PILOT_REQUIRED.includes(field);
  const shared = {
    id,
    name: field,
    value,
    onChange: (event) => onChange(field, event.target.value),
    required,
    maxLength: PILOT_LIMITS[field],
    'aria-invalid': error ? true : undefined,
    'aria-describedby': error ? errorId : undefined,
    className: `${CONTROL} ${error ? 'border-[color:var(--color-status-error)]' : 'border-border-strong/70'}`,
  };
  let control;
  if (field === 'segment') {
    control = (
      <select {...shared}>
        <option value="">—</option>
        {PILOT_SEGMENTS.map((s) => (
          <option key={s} value={s}>
            {copy.segments[s]}
          </option>
        ))}
      </select>
    );
  } else if (MULTILINE.has(field)) {
    control = <textarea {...shared} rows={field === 'goals' ? 4 : 2} />;
  } else {
    control = <input {...shared} type={field === 'email' ? 'email' : 'text'} autoComplete={AUTOCOMPLETE[field]} />;
  }
  return (
    <div className={`flex flex-col gap-1.5 ${MULTILINE.has(field) ? 'sm:col-span-2' : ''}`}>
      <label htmlFor={id} className="text-ui font-semibold text-fg-primary">
        {copy.fields[field]}{' '}
        <span className="font-normal text-fg-muted">({required ? copy.required : copy.optional})</span>
      </label>
      {control}
      {error && (
        <p id={errorId} className="text-caption font-medium text-[color:var(--color-status-error)]">
          {copy.errors[error]}
        </p>
      )}
    </div>
  );
}

function BriefResult({ copy, brief, contactEmail, onEdit }) {
  const headingRef = useRef(null);
  const [copyState, setCopyState] = useState('idle');

  useEffect(() => headingRef.current?.focus(), []);

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(brief);
      setCopyState('copied');
    } catch {
      setCopyState('failed');
    }
  };

  const handleDownload = () => {
    const url = URL.createObjectURL(new Blob([brief], { type: 'text/plain;charset=utf-8' }));
    const link = document.createElement('a');
    link.href = url;
    link.download = 'carbonos-pilot-brief.txt';
    link.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="flex flex-col gap-5" data-pilot-result>
      <h2 ref={headingRef} tabIndex={-1} className="font-display text-2xl font-bold text-fg-primary focus:outline-none">
        {copy.resultTitle}
      </h2>
      <p className="text-ui leading-relaxed text-fg-secondary">{copy.resultBody}</p>
      <label htmlFor="pilot-brief-text" className="sr-only">
        {copy.briefLabel}
      </label>
      <textarea
        id="pilot-brief-text"
        readOnly
        value={brief}
        rows={12}
        className={`${CONTROL} border-border-strong/70 font-mono text-caption leading-relaxed`}
      />
      <div className="flex flex-wrap gap-2">
        <Button variant="secondary" leftIcon={<SolarCopy size={16} aria-hidden="true" />} onClick={handleCopy}>
          {copy.copy}
        </Button>
        <Button variant="secondary" leftIcon={<SolarDownload size={16} aria-hidden="true" />} onClick={handleDownload}>
          {copy.download}
        </Button>
        {contactEmail && (
          <a
            href={buildMailtoHref(contactEmail, 'CarbonOS pilot brief', brief)}
            className="inline-flex min-h-[44px] items-center gap-2 rounded-control border border-border-strong px-4 text-ui font-semibold text-fg-primary hover:bg-fg-primary/5 focus-ring-standard"
          >
            <SolarMail size={16} aria-hidden="true" />
            {copy.email}
          </a>
        )}
        <Button variant="ghost" leftIcon={<SolarPen size={16} aria-hidden="true" />} onClick={onEdit}>
          {copy.edit}
        </Button>
      </div>
      <p aria-live="polite" className="min-h-[1.25rem] text-caption text-fg-secondary">
        {copyState === 'copied' && copy.copied}
        {copyState === 'failed' && copy.copyFailed}
      </p>
    </div>
  );
}

/** /pilot: honest pilot request. Builds a brief locally; sends nothing; mailto only if the owner configured an address. */
export default function PilotRequest() {
  const { pilot: copy } = useMarketingCopy();
  const [values, setValues] = useState(EMPTY);
  const [errors, setErrors] = useState({});
  const [brief, setBrief] = useState(null);
  const returnToFormRef = useRef(false);
  const summaryRef = useRef(null);
  const formHeadingRef = useRef(null);

  // After "Edit answers" the result view unmounts; move focus to the form instead of letting it fall to <body>.
  useEffect(() => {
    if (!brief && returnToFormRef.current) {
      returnToFormRef.current = false;
      formHeadingRef.current?.focus();
    }
  }, [brief]);
  const contactEmail = getPilotContactEmail();

  const handleChange = (field, value) => {
    setValues((prev) => ({ ...prev, [field]: value }));
    if (errors[field]) setErrors((prev) => ({ ...prev, [field]: undefined }));
  };

  const handleSubmit = (event) => {
    event.preventDefault();
    const found = validatePilotBrief(values);
    setErrors(found);
    if (Object.keys(found).length > 0) {
      requestAnimationFrame(() => summaryRef.current?.focus());
      return;
    }
    setBrief(buildPilotBriefText(values, copy, new Date().toISOString().slice(0, 10)));
  };

  const errorFields = PILOT_FIELDS.filter((f) => errors[f]);

  return (
    <div className="mx-auto grid w-full max-w-7xl grid-cols-1 gap-12 px-5 py-12 sm:px-8 sm:py-16 lg:grid-cols-12">
      <div className="flex flex-col gap-8 lg:col-span-5">
        <div className="flex flex-col gap-4">
          <p className="text-caption font-semibold text-fg-accent">{copy.eyebrow}</p>
          <h1 className="font-display text-[length:var(--type-h1)] font-extrabold leading-tight tracking-tight text-fg-primary">{copy.title}</h1>
          <p className="text-base leading-relaxed text-fg-secondary">{copy.lead}</p>
        </div>
        <section aria-labelledby="pilot-scope">
          <h2 id="pilot-scope" className="font-display text-lg font-bold text-fg-primary">{copy.scopeTitle}</h2>
          <ul className="mt-3 grid gap-2">
            {copy.scope.map((item) => (
              <li key={item} className="flex items-start gap-2.5 text-ui text-fg-secondary">
                <SolarCheckCircle size={18} aria-hidden="true" className="mt-0.5 shrink-0 text-fg-accent" />
                {item}
              </li>
            ))}
          </ul>
        </section>
        <section aria-labelledby="pilot-not" className="border-l-2 border-border-strong pl-4">
          <h2 id="pilot-not" className="text-ui font-bold text-fg-primary">{copy.notTitle}</h2>
          <ul className="mt-2 grid gap-1 text-ui text-fg-secondary">
            {copy.not.map((item) => <li key={item}>{item}</li>)}
          </ul>
        </section>
        <section id="contact" aria-labelledby="pilot-contact" className="scroll-mt-24">
          <h2 id="pilot-contact" className="text-ui font-bold text-fg-primary">{copy.contactTitle}</h2>
          {contactEmail ? (
            <p className="mt-2 text-ui text-fg-secondary">
              {copy.contactConfigured}{' '}
              <span className="font-mono text-fg-primary">{contactEmail}</span>
            </p>
          ) : (
            <p className="mt-2 text-ui leading-relaxed text-fg-secondary" data-pilot-contact="unconfigured">{copy.contactUnconfigured}</p>
          )}
        </section>
        <nav aria-labelledby="pilot-explore">
          <h2 id="pilot-explore" className="text-ui font-bold text-fg-primary">{copy.exploreTitle}</h2>
          <ul className="mt-2 grid gap-1">
            {copy.explore.map((link) => (
              <li key={link.href}>
                <Link href={link.href} className="group inline-flex min-h-[44px] items-center gap-2 text-ui font-semibold text-fg-accent focus-ring-standard">
                  {link.label}
                  <SolarArrowRight size={16} aria-hidden="true" className="transition-transform group-hover:translate-x-0.5" />
                </Link>
              </li>
            ))}
          </ul>
        </nav>
      </div>

      <div className="lg:col-span-7">
        <div className="rounded-surface border border-border-subtle bg-bg-surface p-6 shadow-[0_24px_60px_-40px_rgb(0_0_0/0.5)] sm:p-8">
          {brief ? (
            <BriefResult
              copy={copy}
              brief={brief}
              contactEmail={contactEmail}
              onEdit={() => {
                returnToFormRef.current = true;
                setBrief(null);
              }}
            />
          ) : (
            <form noValidate onSubmit={handleSubmit} aria-labelledby="pilot-form-title" className="flex flex-col gap-6">
              <h2 id="pilot-form-title" ref={formHeadingRef} tabIndex={-1} className="font-display text-2xl font-bold text-fg-primary focus:outline-none">
                {copy.formTitle}
              </h2>
              {errorFields.length > 0 && (
                <div ref={summaryRef} tabIndex={-1} role="alert" className="rounded-md border border-[color:var(--color-status-error)] p-4 text-ui focus:outline-none">
                  <p className="font-semibold text-fg-primary">{copy.errors.summary}</p>
                  <ul className="mt-2 list-disc pl-5">
                    {errorFields.map((f) => (
                      <li key={f}>
                        <a href={`#pilot-${f}`} className="text-[color:var(--color-status-error)] underline">{copy.errors[errors[f]] ?? copy.fields[f]}</a>
                      </li>
                    ))}
                  </ul>
                </div>
              )}
              <div className="grid grid-cols-1 gap-5 sm:grid-cols-2">
                {PILOT_FIELDS.map((field) => (
                  <Field key={field} field={field} copy={copy} value={values[field]} error={errors[field]} onChange={handleChange} />
                ))}
              </div>
              <p className="text-caption leading-relaxed text-fg-muted">{copy.privacy}</p>
              <div>
                <Button type="submit" variant="primary" size="lg">
                  {copy.submit}
                </Button>
              </div>
            </form>
          )}
        </div>
      </div>
    </div>
  );
}
