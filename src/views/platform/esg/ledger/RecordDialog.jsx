'use client';

// Adding or correcting one activity record, beside the ledger. Values may be suggested from a document; the person who
// saves them checks each one, and a second person approves the record before it counts.
import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Dialog } from '../../../../components/ui/Dialog';
import { esgFetch, esgSend } from '../../../../lib/esgApi';
import { Button, Input, Notice, Select, formValues, formatQuantity, useAction } from '../ui';
import { OTHER_METER, SeparateMeter } from './SeparateMeter';

// Extracted parameter → inventory activity type and unit. Other extracted values (headcount, travel, freight) belong to
// Scope 3, which has its own page.
const EXTRACTED = { electricity: ['electricity', 'kWh'], diesel: ['diesel', 'L'], petrol: ['petrol', 'L'], lpg: ['lpg', 'kg'] };

export default function RecordDialog({ initial, period, facilities, types, onClose, onSaved }) {
  const { t } = useTranslation();
  const L = (key, options) => t(`workspace.ledgerPage.${key}`, options);
  const activityName = (type) => t(`workspace.activity.${type}`, type);
  const [draft, setDraft] = useState(initial);
  const [extraction, setExtraction] = useState(null);
  const [separate, setSeparate] = useState(null); // null = not asked
  const action = useAction();
  const typeInfo = types.find((type) => type.activity_type === (draft.activity_type || types[0]?.activity_type));

  const save = async (e) => {
    e.preventDefault();
    const body = { ...formValues(e.currentTarget), period_id: period.id, ...(separate ? { separate_supply: true } : {}) };
    const record = await action.run(() => esgSend('POST', '/api/esg/activities', body).catch((error) => { if (error.code === OTHER_METER) setSeparate(false); throw error; }));
    if (record) onSaved(L(record.created ? 'saved' : 'duplicate'));
  };

  const extract = async (e) => {
    const file = e.target.files?.[0];
    e.target.value = '';
    if (!file) return;
    const body = new FormData();
    body.append('file', file);
    setExtraction(await action.run(() => esgFetch('/api/esg/extract-footprint', { method: 'POST', body }), (r) => L('foundCount', { count: r.details.length })) || null);
  };

  const apply = (d) => {
    const [activity_type, unit] = EXTRACTED[d.param_name];
    setDraft({
      activity_type, unit, quantity: String(d.value), source_type: 'document', source_document_id: extraction.document_id || '',
      source_ref: d.source_page ? `page ${d.source_page}` : '', evidence_snippet: d.raw_snippet,
    });
  };

  return (
    <Dialog side="right" onClose={onClose} title={L(draft.supersedes_id ? 'correctTitle' : 'addTitle')} subtitle={`${period.name}. ${L('addDescription')}`}>
      <div className="space-y-5">
        <div className="space-y-3">
          <label className="inline-flex min-h-[44px] cursor-pointer items-center rounded-control border border-border-strong px-4 text-ui text-fg-primary focus-within:outline focus-within:outline-2 focus-within:outline-offset-2 focus-within:outline-accent hover:bg-bg-elevated">
            {L('extract')}
            <input type="file" className="sr-only" accept=".pdf,.csv,.xlsx,.xls,.txt,.md,.docx" onChange={extract} disabled={action.busy} />
          </label>
          {draft.supersedes_id && <p className="text-caption text-fg-secondary">{L('replaces')} <span className="font-mono">{draft.supersedes_id.slice(0, 8)}</span></p>}
          {extraction?.details.length > 0 && (
            <ul aria-label={L('suggested')} className="divide-y divide-border-subtle border-y border-border-subtle">
              {extraction.details.map((d) => (
                <li key={d.param_name} className="flex items-center justify-between gap-4 py-2 text-ui">
                  <div className="min-w-0">
                    <p className="font-medium text-fg-primary">{activityName(d.param_name)}: {formatQuantity(d.value)} {d.unit}</p>
                    <p className="text-caption text-fg-secondary"><q>{d.raw_snippet}</q> · {L('confidence')}: {d.confidence == null ? L('rule') : `${Math.round(d.confidence * 100)}%`}</p>
                  </div>
                  {EXTRACTED[d.param_name] ? <Button size="sm" onClick={() => apply(d)}>{L('use')}</Button> : <span className="text-caption text-fg-secondary">{L('notHere')}</span>}
                </li>
              ))}
            </ul>
          )}
        </div>
        <form key={JSON.stringify(draft)} onSubmit={save} className="grid gap-4 sm:grid-cols-2" aria-label={L('addTitle')}>
          <Select label={t('workspace.common.facility')} name="facility_id" defaultValue={draft.facility_id} options={facilities.map((f) => [f.id, f.name])} />
          <Select label={t('workspace.common.activity')} name="activity_type" defaultValue={draft.activity_type}
            onChange={(e) => setDraft({ ...draft, ...formValues(e.target.form), activity_type: e.target.value, unit: '' })}
            options={types.map((type) => [type.activity_type, `${activityName(type.activity_type)} (${type.scope ? L('scope', { scope: type.scope }) : L('memo')})`])} />
          <Input label={L('quantity')} name="quantity" type="number" min="0" step="any" required defaultValue={draft.quantity} />
          <Select label={t('workspace.common.unit')} name="unit" defaultValue={draft.unit || typeInfo?.canonical_unit} options={(typeInfo?.accepted_units || []).map((u) => [u, u])} />
          <Input label={L('from')} name="activity_start" type="date" required defaultValue={draft.activity_start} min={period.start_date} max={period.end_date} />
          <Input label={L('to')} name="activity_end" type="date" required defaultValue={draft.activity_end} min={period.start_date} max={period.end_date} />
          <Input label={L('meter')} name="meter_ref" defaultValue={draft.meter_ref} maxLength={100} hint={L('meterHint')} />
          <Select label={L('quality')} name="data_quality" defaultValue={draft.data_quality || ''} required hint={L('qualityHint')}
            options={[['', L('chooseQuality')], ...['billed', 'metered', 'estimated', 'default'].map((q) => [q, L(q)])]} />
          <Input label={L('reference')} name="source_ref" defaultValue={draft.source_ref} maxLength={200} hint={L('referenceHint')} />
          <Input label={L('excerpt')} name="evidence_snippet" defaultValue={draft.evidence_snippet} maxLength={2000} />
          <input type="hidden" name="source_type" value={draft.source_type || 'manual'} />
          {draft.source_document_id && <input type="hidden" name="source_document_id" value={draft.source_document_id} />}
          {draft.supersedes_id && <input type="hidden" name="supersedes_id" value={draft.supersedes_id} />}
          <div className="space-y-3 sm:col-span-2">
            {separate !== null && <SeparateMeter checked={separate} onChange={setSeparate} />}
            {action.code !== OTHER_METER && <Notice error={action.error} message={action.message} />}
            <Button variant="primary" type="submit" disabled={action.busy || separate === false}>{L('save')}</Button>
          </div>
        </form>
      </div>
    </Dialog>
  );
}
