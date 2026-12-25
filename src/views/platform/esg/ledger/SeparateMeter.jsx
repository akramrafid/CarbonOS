'use client';

import { useTranslation } from 'react-i18next';

export const OTHER_METER = 'OTHER_METER_SAME_DAYS';

/** Shown when the ledger already holds another meter for the same supply and days. Only a person can say how they are wired. */
export function SeparateMeter({ checked, onChange }) {
  const { t } = useTranslation();
  const L = (key) => t(`workspace.ledgerPage.${key}`);
  return (
    <div role="alert" data-separate-meter className="space-y-3 rounded-control border border-border-strong p-4 text-ui text-fg-primary">
      <p className="font-semibold">{L('otherMeterTitle')}</p>
      <p className="max-w-prose text-fg-secondary">{L('otherMeterBody')}</p>
      <label className="flex min-h-[44px] items-start gap-3">
        <input type="checkbox" className="mt-1 h-5 w-5 accent-accent" checked={checked} onChange={(e) => onChange(e.target.checked)} />
        <span>{L('separateMeter')}</span>
      </label>
    </div>
  );
}
