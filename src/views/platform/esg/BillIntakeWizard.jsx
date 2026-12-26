'use client';

// Guided bill intake in three steps: upload, check every value against the page, send for review.
// The service reads the bill, calculates and enforces every rule; this screen shows its answers. A bill's state lives
// on the server and its id in the URL, so a reload returns to the same step.
import { useEffect, useRef, useState } from 'react';
import Link from 'next/link';
import { useTranslation } from 'react-i18next';
import { Button, Input, Notice, Panel, Select, StatusBadge, formatQuantity, keepInAddress, useAction, useEsgData } from './ui';
import { OTHER_METER, SeparateMeter } from './ledger/SeparateMeter';
import { esgDownloadBlob, esgFetch, esgSend } from '../../../lib/esgApi';
import { getStoredDemoSession } from '../../../lib/esgAuth';
import { sectionHref } from '../../../config/workspaceSections';
import { Finding } from './evidence/Finding';
import SourceRegionMap from './evidence/SourceRegionMap';
import { PreviewStatus, usePagePreview } from './evidence/pagePreview';
import { documentName, linkedActivityRecords, pagesWithBoxes, valueReviewState } from './evidence/evidenceModel';

const SHOWN = new Set(['extracted', 'confirmed', 'corrected', 'entered', 'rejected']);
const STEPS = ['upload', 'check', 'send'];
const box = 'rounded-surface border border-border-subtle bg-bg-canvas p-3 sm:p-4';

// The one main action of the step on screen.
const MainButton = (props) => <Button variant="primary" {...props} />;

function Steps({ current }) {
  const { t } = useTranslation();
  const at = STEPS.indexOf(current);
  return (
    <ol aria-label={t('workspace.intake.stepList')} className="flex flex-wrap gap-x-6 gap-y-2 text-ui" data-intake-step={current}>
      {STEPS.map((id, i) => (
        <li key={id} aria-current={i === at ? 'step' : undefined}
          className={i === at ? 'font-semibold text-fg-primary underline decoration-accent decoration-2 underline-offset-8' : 'text-fg-secondary'}>
          <span className="tabular-nums">{i + 1}</span> {t(`workspace.intake.steps.${id}`)}
        </li>
      ))}
    </ol>
  );
}

function UploadStep({ facilities, isDemoWorkspace, onUploaded }) {
  const { t } = useTranslation();
  const action = useAction();
  const sampleAction = useAction();
  const [facility, setFacility] = useState(facilities[0]?.id || '');
  const [sample, setSample] = useState(null);
  const liveBill = isDemoWorkspace ? getStoredDemoSession()?.seed_summary?.live_bill : null;

  const pickSample = () => sampleAction.run(async () => {
    const { blob, filename } = await esgDownloadBlob('/api/esg/demo/sample-bill');
    setSample(new File([blob], filename || liveBill.filename, { type: 'application/pdf' }));
    setFacility(liveBill.facility_id);
  });
  const upload = async (e) => {
    e.preventDefault();
    const body = new FormData(e.currentTarget);
    if (sample) body.set('file', sample);
    const bill = await action.run(() => esgFetch('/api/esg/bills/upload', { method: 'POST', body }));
    if (bill?.id) onUploaded(bill.id);
  };

  if (!facilities.length) return <Notice error={t('workspace.ledgerPage.setupFirst')} />;
  return (
    <form onSubmit={upload} className="max-w-xl space-y-4">
      <Notice error={action.error || sampleAction.error} />
      {liveBill && (
        <div className={`${box} space-y-2`}>
          <Button type="button" variant="secondary" onClick={pickSample} disabled={sampleAction.busy || action.busy}>{t('workspace.intake.sample')}</Button>
          <p className="text-ui text-fg-secondary">{t('workspace.intake.sampleNote')}</p>
          {sample && <p role="status" className="break-all text-ui font-medium text-fg-primary">{t('workspace.intake.sampleReady', { name: sample.name })}</p>}
        </div>
      )}
      <Select label={t('workspace.common.facility')} name="facility_id" required value={facility} onChange={(e) => setFacility(e.target.value)}
        options={facilities.map((f) => [f.id, f.name])} />
      <Input label={t(isDemoWorkspace ? 'workspace.intake.demoFile' : 'workspace.intake.file')} name="file" type="file" required={!sample}
        accept=".pdf,.png,.jpg,.jpeg,.tif,.tiff,.webp" onChange={() => setSample(null)} />
      <label className="flex min-h-6 items-center gap-2 text-ui text-fg-secondary">
        <input type="checkbox" name="ocr" value="true" className="h-4 w-4" /> {t('workspace.intake.scanned')}
      </label>
      <MainButton type="submit" disabled={action.busy || sampleAction.busy}>{t(action.busy ? 'workspace.intake.uploading' : 'workspace.intake.upload')}</MainButton>
    </form>
  );
}

// Typed by a person: a correction of a value that was read, or a value the bill reader did not find.
function ValueForm({ definition, initial, busy, onSave, onCancel }) {
  const { t } = useTranslation();
  const units = definition?.allowed_units || [];
  return (
    <form className="flex flex-wrap items-end gap-2" onSubmit={(e) => {
      e.preventDefault();
      const f = new FormData(e.currentTarget);
      onSave(String(f.get('value')).trim(), f.get('unit') || initial?.unit || undefined);
    }}>
      <div className="min-w-40 flex-1"><Input label={t('workspace.evidence.correctValue')} name="value" required autoFocus maxLength={200} type={definition?.dtype === 'date' ? 'date' : 'text'} defaultValue={initial?.value_text || ''} /></div>
      {units.length > 0 && <div className="w-28"><Select label={t('workspace.common.unit')} name="unit" defaultValue={initial?.unit || definition.canonical_unit || units[0]} options={units.map((u) => [u, u])} /></div>}
      <Button type="submit" size="sm" disabled={busy}>{t('workspace.intake.save')}</Button>
      {onCancel && <Button type="button" size="sm" variant="ghost" onClick={onCancel}>{t('workspace.common.cancel')}</Button>}
    </form>
  );
}

function ValueRow({ value, definition, label, selected, unsure, busy, onSelect, onReview }) {
  const { t } = useTranslation();
  const [editing, setEditing] = useState(false);
  const { state, status } = valueReviewState(value);
  const readable = value.value_text !== null && value.value_text !== undefined;
  const review = async (verb, body) => { if (await onReview(value.id, verb, body)) setEditing(false); };
  return (
    <li className={`${box} space-y-2 ${selected ? 'outline outline-2 outline-accent' : ''}`} data-value={value.parameter_key} data-state={state}>
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <h4 className="text-ui font-semibold text-fg-primary">{label}</h4>
        {state !== 'awaiting' && (
          <span className="text-caption text-fg-secondary">{t(state === 'rejected' ? 'workspace.intake.left' : status === 'confirmed' ? 'workspace.intake.checked' : 'workspace.intake.changed')}</span>
        )}
      </div>
      <dl className="grid grid-cols-2 gap-2 text-ui">
        <div><dt className="text-caption text-fg-secondary">{t('workspace.intake.printed')}</dt><dd className="break-words text-fg-primary">{value.raw_text || '—'}</dd></div>
        <div><dt className="text-caption text-fg-secondary">{t('workspace.intake.read')}</dt><dd className="break-words text-base font-semibold tabular-nums text-fg-primary">{readable ? `${value.unit ? formatQuantity(value.value_text) : value.value_text} ${value.unit || ''}` : t('workspace.intake.notRead')}</dd></div>
      </dl>
      {unsure && state === 'awaiting' && <p className="text-ui text-status-warning" data-unsure>{t('workspace.intake.unsure')}</p>}
      {editing || (!readable && state === 'awaiting') ? (
        <ValueForm definition={definition} initial={value} busy={busy} onSave={(v, unit) => review('correct', { value: v, unit })} onCancel={readable ? () => setEditing(false) : null} />
      ) : (
        <div className="flex flex-wrap gap-2">
          {state !== 'verified' && readable && <Button size="sm" data-confirm-value disabled={busy} onClick={() => review('confirm', {})} aria-label={`${t('workspace.intake.confirm')}: ${label}`}>{t('workspace.intake.confirm')}</Button>}
          <Button size="sm" variant="secondary" disabled={busy} onClick={() => setEditing(true)} aria-label={`${t('workspace.intake.change')}: ${label}`}>{t('workspace.intake.change')}</Button>
          {state !== 'rejected' && <Button size="sm" variant="ghost" disabled={busy} onClick={() => review('reject', {})} aria-label={`${t('workspace.intake.skip')}: ${label}`}>{t('workspace.intake.skip')}</Button>}
          {value.bbox && <Button size="sm" variant="link" aria-pressed={selected} onClick={onSelect} aria-label={t('workspace.intake.show', { label })}>{t('workspace.intake.showShort')}</Button>}
        </div>
      )}
    </li>
  );
}

function CheckStep({ bill, gaps, definitions, onChanged, onNext, onRestart }) {
  const { t, i18n } = useTranslation();
  const action = useAction();
  const list = useRef(null);
  const values = (bill.values || []).filter((v) => SHOWN.has(v.status) && v.parameter_key);
  const waiting = values.filter((v) => v.status === 'extracted');
  const [selectedId, setSelectedId] = useState(waiting[0]?.id ?? null);
  const selected = values.find((v) => v.id === selectedId);
  const [page, setPage] = useState(1);
  const shownPage = Number(selected?.page) || page;
  const preview = usePagePreview(`/api/esg/bills/${bill.id}/document`, shownPage);
  const labelOf = (key, labels = definitions[key]?.labels) => labels?.[i18n.language] || labels?.en || key;
  // A required value that stands on the page but could not be read already has its row, with a place to type it.
  const missing = (gaps?.missing_required || []).filter((m) => !waiting.some((v) => v.parameter_key === m.field));
  const unsure = new Set((gaps?.low_confidence || []).map((f) => f.field));
  const problems = (bill.findings || []).filter((f) => f.blocking);
  const blocked = waiting.length > 0 || missing.length > 0 || problems.length > 0;

  const save = async (request) => {
    const saved = await action.run(request);
    if (saved) await onChanged();
    return saved;
  };
  const review = async (id, verb, body) => {
    const saved = await save(() => esgSend('POST', `/api/esg/bill-values/${id}/${verb}`, body));
    if (saved) {
      const next = waiting.find((v) => v.id !== id);
      setSelectedId(next?.id ?? id);
      // Keyboard users go straight to the next value that needs a decision. Not somebody who is typing in another field already:
      // the rest of the text would be lost, and a space would confirm a value that nobody looked at.
      requestAnimationFrame(() => {
        if (document.activeElement === document.body) /** @type {HTMLElement | null} */ (list.current?.querySelector('[data-state="awaiting"] [data-confirm-value]'))?.focus();
      });
    }
    return saved;
  };

  if (!bill.profile_id) {
    return <div className="space-y-3"><Notice error={t('workspace.intake.noLayout')} /><Button variant="secondary" onClick={onRestart}>{t('workspace.intake.another')}</Button></div>;
  }
  return (
    <div className="space-y-4">
      <p role="status" className="text-ui text-fg-secondary" data-intake-progress>{t('workspace.intake.progress', { done: values.length - waiting.length, total: values.length })}</p>
      <Notice error={action.error} />
      <div className="grid gap-6 xl:grid-cols-2">
        <section aria-label={t('workspace.intake.page')} className="min-w-0 space-y-2 xl:sticky xl:top-20 xl:self-start">
          <PreviewStatus preview={preview} />
          <SourceRegionMap values={values} page={shownPage} pages={pagesWithBoxes(values)} selectedId={selectedId} onSelect={setSelectedId}
            onPageChange={(p) => { setSelectedId(null); setPage(p); }} backdrop={preview.status === 'ready' ? preview : null} />
        </section>
        <section aria-label={t('workspace.intake.values')} className="min-w-0 space-y-3">
          <h3 className="text-base font-semibold text-fg-primary">{t('workspace.intake.values')}</h3>
          <ul ref={list} className="space-y-3">
            {values.map((v) => (
              <ValueRow key={v.id} value={v} definition={definitions[v.parameter_key]} label={labelOf(v.parameter_key)} selected={v.id === selectedId} unsure={unsure.has(v.parameter_key)}
                busy={action.busy} onSelect={() => setSelectedId(v.id)} onReview={review} />
            ))}
            {missing.map((m) => (
              <li key={m.field} className={`${box} space-y-2`} data-missing={m.field}>
                <h4 className="text-ui font-semibold text-fg-primary">{labelOf(m.field, m.label)}</h4>
                <p className="text-ui text-status-danger">{t('workspace.intake.missing')}. <span className="text-fg-secondary">{t('workspace.intake.missingHelp')}</span></p>
                <ValueForm definition={{ ...definitions[m.field], dtype: m.type, allowed_units: m.allowed_units }} busy={action.busy}
                  onSave={(value, unit) => save(() => esgSend('POST', `/api/esg/bills/${bill.id}/values`, { parameter_key: m.field, value, unit }))} />
              </li>
            ))}
          </ul>
          {problems.length > 0 && (
            <div role="alert" className="space-y-1 text-ui text-status-danger">
              <p className="font-semibold">{t('workspace.intake.problems')}</p>
              <ul className="space-y-1">{problems.map((f, i) => <Finding key={i} finding={f} />)}</ul>
            </div>
          )}
          <MainButton onClick={onNext} disabled={blocked || action.busy}>{t('workspace.intake.toSend')}</MainButton>
        </section>
      </div>
    </div>
  );
}

function SendStep({ bill, periods, onBack, onSent }) {
  const { t } = useTranslation();
  const action = useAction();
  const estimate = useAction();
  const [preview, setPreview] = useState(null);
  const live = (key) => (bill.values || []).find((v) => v.parameter_key === key && valueReviewState(v).state === 'verified')?.value_text;
  const [from, to] = [live('period.start'), live('period.end')];
  const open = periods.filter((p) => p.status === 'OPEN' && from && to && p.start_date <= from && p.end_date >= to);
  const [periodId, setPeriodId] = useState(open[0]?.id || '');
  const [separate, setSeparate] = useState(null); // null = not asked

  const send = async () => {
    let asked = false;
    await action.run(async () => {
      const drafts = await esgSend('POST', `/api/esg/bills/${bill.id}/post`, { period_id: periodId, separate_supply: Boolean(separate) })
        .catch((error) => { asked = error.code === OTHER_METER; throw error; });
      for (const d of drafts) await esgSend('POST', `/api/esg/activities/${d.id}/submit`);
    });
    if (asked) setSeparate(false);
    else await onSent(); // also after an error: the records may exist as drafts, and the next screen shows their real state
  };
  const lines = (preview?.lines || []).filter((l) => l.method !== 'market'); // one line per record, not both Scope 2 methods

  if (!open.length) {
    return <div className="space-y-3"><Notice error={t('workspace.intake.noPeriod', { from: from || '—', to: to || '—' })} /><Button variant="secondary" onClick={onBack}>{t('workspace.intake.back')}</Button></div>;
  }
  return (
    <div className="max-w-2xl space-y-4">
      <Notice error={(action.code !== OTHER_METER && action.error) || estimate.error} />
      <Select label={t('workspace.common.period')} hint={`${from} – ${to}. ${t('workspace.intake.periodHelp')}`} value={periodId} onChange={(e) => setPeriodId(e.target.value)}
        options={open.map((p) => [p.id, p.name])} />
      <section className={`${box} space-y-3`} aria-label={t('workspace.intake.preview')} data-intake-preview>
        <h3 className="text-base font-semibold text-fg-primary">{t('workspace.intake.preview')}</h3>
        {!preview && (
          <Button variant="secondary" disabled={estimate.busy} onClick={() => estimate.run(async () => setPreview(await esgSend('POST', `/api/esg/bills/${bill.id}/estimate`, {})))}>
            {t(estimate.busy ? 'workspace.intake.previewBusy' : 'workspace.intake.previewRun')}
          </Button>
        )}
        {preview && lines.length === 0 && <p className="text-ui text-fg-secondary">{t('workspace.intake.previewNoFactor')}</p>}
        {lines.map((l, i) => (
          <div key={i} className="space-y-1 text-ui">
            <p className="text-lg font-semibold tabular-nums text-fg-primary">
              {formatQuantity(l.emissions_kg)} kg CO₂e{' '}
              <span className="text-ui font-normal text-fg-secondary">{t(`workspace.activity.${l.activity_type}`)}, {t('workspace.ledgerPage.scope', { scope: l.scope })}, {l.uncertainty_pct != null ? t('workspace.intake.uncertainty', { pct: Number(l.uncertainty_pct) }) : t('workspace.intake.uncertaintyUnknown')}</span>
            </p>
            <p className="break-words font-mono text-caption text-fg-secondary">{l.formula}</p>
            <p className="text-caption text-fg-secondary">{t('workspace.ledgerPage.factorSource')}: {preview.factor_citations?.find((c) => c.factor_id === l.factor_id)?.source_publisher || '—'}</p>
          </div>
        ))}
        <p className="text-ui text-fg-secondary">{t('workspace.intake.previewNote')}</p>
      </section>
      {separate !== null && <SeparateMeter checked={separate} onChange={setSeparate} />}
      <div className="flex flex-wrap gap-2">
        <MainButton onClick={send} disabled={action.busy || !periodId || separate === false}>{t(action.busy ? 'workspace.intake.sending' : 'workspace.intake.send')}</MainButton>
        <Button variant="secondary" onClick={onBack} disabled={action.busy}>{t('workspace.intake.back')}</Button>
      </div>
    </div>
  );
}

function SentStep({ bill, onRestart }) {
  const { t } = useTranslation();
  const action = useAction();
  const heading = useRef(null);
  const activities = useEsgData(`/api/esg/activities?facility_id=${bill.facility_id}&limit=200`);
  const records = linkedActivityRecords(activities.data?.items, bill.id);
  const drafts = records.filter((r) => r.status === 'DRAFT');
  const ready = Boolean(activities.data);
  useEffect(() => { if (ready) heading.current?.focus(); }, [ready]);
  const submit = async () => {
    await action.run(async () => { for (const d of drafts) await esgSend('POST', `/api/esg/activities/${d.id}/submit`); });
    await activities.reload();
  };
  if (!ready) return activities.error ? <Notice error={activities.error} /> : <p role="status" className="text-ui text-fg-secondary">{t('workspace.common.loading')}</p>;
  return (
    <div className="max-w-2xl space-y-4" data-intake-sent>
      <h3 ref={heading} tabIndex={-1} className="text-lg font-semibold text-fg-primary focus:outline-none">{t(drafts.length ? 'workspace.intake.unsentTitle' : 'workspace.intake.sentTitle')}</h3>
      <p className="text-ui text-fg-secondary">{t(drafts.length ? 'workspace.intake.unsentBody' : 'workspace.intake.sentBody')}</p>
      <Notice error={action.error} />
      <ul className="space-y-2">
        {records.map((r) => (
          <li key={r.id} className={`${box} flex flex-wrap items-center justify-between gap-2 text-ui`}>
            <span className="text-fg-primary">{t(`workspace.activity.${r.activity_type}`)}: <span className="tabular-nums">{formatQuantity(r.quantity)} {r.unit}</span>, {r.activity_start} – {r.activity_end}</span>
            <StatusBadge status={r.status} />
          </li>
        ))}
      </ul>
      <div className="flex flex-wrap items-center gap-3">
        {drafts.length > 0 && <MainButton onClick={submit} disabled={action.busy}>{t('workspace.intake.sendDraft')}</MainButton>}
        <Link href={sectionHref('ledger', { status: 'SUBMITTED' })} className="text-ui font-medium text-accent underline underline-offset-4">{t('workspace.intake.openLedger')}</Link>
        <Button variant="secondary" onClick={onRestart}>{t('workspace.intake.another')}</Button>
      </div>
    </div>
  );
}

function OpenBill({ billId, periods, onRestart }) {
  const { t } = useTranslation();
  const bill = useEsgData(`/api/esg/bills/${billId}`);
  const gaps = useEsgData(`/api/esg/bills/${billId}/gaps`);
  const parameters = useEsgData('/api/esg/bill-parameters?status=APPROVED&limit=200');
  const [sending, setSending] = useState(() => new URLSearchParams(window.location.search).get('step') === 'send');
  const show = (send) => { setSending(send); keepInAddress('step', send && 'send'); };
  const definitions = Object.fromEntries((parameters.data?.items || []).map((p) => [p.key, p.definition]));
  const reload = () => Promise.all([bill.reload(), gaps.reload()]);
  const error = bill.error || gaps.error || parameters.error;

  if (error) {
    return <div className="space-y-3"><Notice error={error} /><Button variant="secondary" onClick={() => { reload(); parameters.reload(); }}>{t('workspace.intake.reload')}</Button> <Button variant="ghost" onClick={onRestart}>{t('workspace.intake.another')}</Button></div>;
  }
  if (!bill.data || !gaps.data || !parameters.data) return <p role="status" className="text-ui text-fg-secondary">{t('workspace.common.loading')}</p>;
  const posted = bill.data.status === 'POSTED';
  return (
    <>
      <Steps current={posted || sending ? 'send' : 'check'} />
      <p className="break-all text-ui text-fg-secondary">{documentName(bill.data)}</p>
      {posted ? <SentStep bill={bill.data} onRestart={onRestart} />
        : sending ? <SendStep bill={bill.data} periods={periods} onBack={() => show(false)} onSent={reload} />
          : <CheckStep bill={bill.data} gaps={gaps.data} definitions={definitions} onChanged={reload} onNext={() => show(true)} onRestart={onRestart} />}
    </>
  );
}

export default function BillIntakeWizard({ facilities = [], periods = [], isDemoWorkspace = false, billId = null, onBill }) {
  const { t } = useTranslation();
  return (
    <Panel title={t('workspace.intake.title')} description={t('workspace.intake.description')}>
      {billId
        ? <OpenBill key={billId} billId={billId} periods={periods} onRestart={() => onBill(null)} />
        : <><Steps current="upload" /><UploadStep facilities={facilities} isDemoWorkspace={isDemoWorkspace} onUploaded={onBill} /></>}
    </Panel>
  );
}
