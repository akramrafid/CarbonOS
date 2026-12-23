'use client';

import React from 'react';
import { useTranslation } from 'react-i18next';
import { getCapability } from '../../config/capabilities';

const TONE = {
  VERIFIED: 'border-accent/40 text-accent',
  IMPLEMENTED_UNVERIFIED: 'border-status-info/40 text-status-info',
  DEMONSTRATION: 'border-status-warning/40 text-status-warning',
  EXPERIMENTAL: 'border-status-warning/40 text-status-warning',
  BLOCKED: 'border-status-danger/40 text-status-danger',
  UNAVAILABLE: 'border-border-strong text-fg-secondary',
};

/** Status of one capability from inference/capabilities.json; `withNote` adds its plain-language limitation. */
export function CapabilityStatus({ id, withNote = false, className = '' }) {
  const { i18n } = useTranslation();
  const c = getCapability(id, i18n.language);
  const chip = (
    <span title={c.statusMeaning} data-capability={id} data-status={c.status}
      className={`inline-flex w-fit shrink-0 items-center rounded border px-2 py-0.5 text-caption font-semibold ${TONE[c.status]} ${withNote ? '' : className}`}>
      {c.statusLabel}
    </span>
  );
  if (!withNote) return chip;
  return (
    <p role="note" className={`flex flex-wrap items-center gap-x-3 gap-y-1 text-ui text-fg-secondary ${className}`}>
      {chip}<span className="min-w-0 flex-1 basis-64">{c.note}</span>
    </p>
  );
}
