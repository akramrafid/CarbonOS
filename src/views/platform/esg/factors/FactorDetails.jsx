'use client';

// One factor version: source, decisions, where it is used, and what approving or retiring it would change. A decision
// needs a second person; the service enforces this and calculates the effect.
import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Drawer } from '../../../../components/ui/Drawer';
import { esgGet, esgSend } from '../../../../lib/esgApi';
import { Button, Input, Notice, StatusBadge, Table, formatQuantity, personName, useAction, useEsgData } from '../ui';
import { approvalAction, effectivePeriod, familyName, retirementAction } from './factorGovernance';

const day = (at) => (at ? `, ${String(at).slice(0, 10)}` : '');
const SCOPES = [['scope1_t', 'scope1'], ['scope2_location_t', 'scope2Location'], ['scope2_market_t', 'scope2Market'], ['scope3_t', 'scope3']];

function Facts({ title, rows }) {
  return (
    <section aria-label={title} className="space-y-2 border-t border-border-subtle pt-4">
      <h3 className="text-sm font-bold text-fg-primary">{title}</h3>
      <dl className="grid gap-x-4 gap-y-2 sm:grid-cols-2">
        {rows.filter(([, value]) => value).map(([label, value]) => <div key={label} className="min-w-0"><dt className="text-xs text-fg-secondary">{label}</dt><dd className="break-words text-sm text-fg-primary">{value}</dd></div>)}
      </dl>
    </section>
  );
}

function Impact({ factor, step }) {
  const { t } = useTranslation();
  const F = (key, options) => t(`workspace.factors.${key}`, options);
  const [result, setResult] = useState(null);
  const action = useAction();
  const amount = (v) => (v === null ? '—' : formatQuantity(v));
  const changed = (result?.open_periods || []).filter((p) => p.changes);
  return (
    <section aria-label={F(`impactTitle.${step}`)} className="space-y-3 border-t border-border-subtle pt-4" data-factor-impact={step}>
      <h3 className="text-sm font-bold text-fg-primary">{F(`impactTitle.${step}`)}</h3>
      <Notice error={action.error} />
      {!result && <Button variant="secondary" disabled={action.busy} onClick={() => action.run(async () => setResult(await esgGet(`/api/esg/factors/${factor.id}/impact?action=${step}`)))}>{F(action.busy ? 'impactBusy' : 'impactRun')}</Button>}
      {result && (
        <>
          {result.supersedes.length > 0 && <p className="text-sm text-fg-primary">{F('supersedes', { count: result.supersedes.length })}</p>}
          {changed.length === 0 && <p className="text-sm text-fg-primary">{F('impactNone')}</p>}
          {changed.map((p) => (
            <div key={p.period_id} className="space-y-2">
              <Table narrow caption={`${F('impactPeriod')}: ${p.period}`} rowKey="id" rows={SCOPES.map(([id, label]) => ({ id, label })).filter((s) => p.before[s.id] !== p.after[s.id])} columns={[
                { key: 'label', label: p.period, render: (s) => `${t(`workspace.reports.${s.label}`)} (tCO₂e)` },
                { key: 'before', label: F('before'), render: (s) => <span className="tabular-nums">{amount(p.before[s.id])}</span> },
                { key: 'after', label: F('after'), render: (s) => <span className="tabular-nums">{amount(p.after[s.id])}</span> },
              ]} />
              {p.new_blocking_count > 0 && <p className="text-sm text-status-danger">{F('newBlocking', { count: p.new_blocking_count })}: {[...new Set(p.new_blocking_issues.map((x) => t(`workspace.exception.${x.code}`, x.code)))].join(' ')}</p>}
            </div>
          ))}
          <p className="text-xs text-fg-secondary">{F('impactNote')} {F('lockedKept')}</p>
        </>
      )}
    </section>
  );
}

export default function FactorDetails({ factor: f, canAdmin, me, onClose, onDecided }) {
  const { t } = useTranslation();
  const F = (key, options) => t(`workspace.factors.${key}`, options);
  const used = useEsgData(`/api/esg/factors/${f.id}/where-used`);
  const [comment, setComment] = useState('');
  const action = useAction();
  const approval = approvalAction(f, { canAdmin, me });
  const retirement = retirementAction(f, { canAdmin, me });
  const send = async (path, body, message) => {
    if (await action.run(() => esgSend('POST', `/api/esg/factors/${f.id}/${path}`, body))) onDecided(F(message));
  };
  const note = { comment: comment.trim() || null };
  const locked = used.data?.locked_reports || [];
  return (
    <Drawer isOpen onClose={onClose} size="lg" title={`${familyName(f)} v${f.version}`} subtitle={`${t(`workspace.activity.${f.activity_type}`, f.activity_type)}, ${f.region}, ${effectivePeriod(f)}`}>
      <div className="space-y-5" data-factor={f.id}>
        <Notice error={action.error} />
        <p className="flex flex-wrap items-center gap-3 text-sm text-fg-primary"><StatusBadge status={f.status} /><span className="font-mono tabular-nums">{Number(f.kgco2e_per_unit)} kgCO₂e/{f.unit}</span>
          <span>{F('uncertainty')}: {f.uncertainty_pct != null ? `±${Number(f.uncertainty_pct)}%` : F('uncertaintyUnknown')}</span></p>
        <Facts title={F('sourceTitle')} rows={[
          [F('publisher'), f.source_publisher], [F('document'), `${f.source_document} (${f.source_year})`], [F('edition'), f.source_version],
          [F('page'), [f.source_table_ref, f.source_page_number && `p. ${f.source_page_number}`].filter(Boolean).join(', ')],
          [F('file'), f.source_file_sha256 ? <span className="font-mono text-xs">{f.source_file_sha256}</span> : F('noFile')],
          [F('link'), f.source_url && /^https?:\/\//.test(f.source_url) ? <a href={f.source_url} target="_blank" rel="noopener noreferrer" className="text-accent underline underline-offset-4">{f.source_url}</a> : f.source_url],
          [F('provenance'), F(f.provenance_class)], [F('gwp'), f.gwp_basis], [F('methodology'), f.methodology], [F('uncertaintySource'), f.uncertainty_source],
          [F('correlations'), f.correlations?.map((c) => `${c.family.split(':').pop()} (r = ${c.r}): ${c.reason}`).join('; ')],
        ]} />
        <Facts title={F('historyTitle')} rows={[
          [F('createdBy'), `${personName(f.created_by, t)}${day(f.created_at)}`], [F('decidedBy'), (f.reviewed_by || f.approved_by) && `${personName(f.reviewed_by || f.approved_by, t)}${day(f.approved_at)}`], [F('comment'), f.review_comment],
          [F('replacedBy'), f.superseded_by_id && <span className="font-mono text-xs">{f.superseded_by_id.slice(0, 8)}</span>],
          [F('retireBy'), f.retire_requested_by && `${personName(f.retire_requested_by, t)}${day(f.retire_requested_at)}: ${f.retire_reason}`], [F('retiredBy'), f.retired_by && `${personName(f.retired_by, t)}${day(f.retired_at)}`],
        ]} />
        <section aria-label={F('usedTitle')} className="space-y-1 border-t border-border-subtle pt-4 text-sm text-fg-primary" data-factor-used>
          <h3 className="text-sm font-bold">{F('usedTitle')}</h3>
          <Notice error={used.error} />
          {used.data && (used.data.calculation_runs === 0 && locked.length === 0 ? <p>{F('usedNone')}</p> : (
            <><p>{F('usedRuns', { count: used.data.calculation_runs })}</p>{locked.length > 0 && <p>{F('usedLocked')}: {locked.map((s) => `${s.period} (${s.revision})`).join(', ')}. {F('lockedKept')}</p>}</>
          ))}
        </section>
        {['approve', 'own-draft', 'awaiting'].includes(approval) && <Impact factor={f} step="approve" />}
        {['request', 'decide', 'own-request'].includes(retirement) && <Impact factor={f} step="retire" />}
        {approval === 'approve' && (
          <div className="space-y-3 border-t border-border-subtle pt-4">
            <Input label={F('rejectReason')} value={comment} maxLength={2000} onChange={(e) => setComment(e.target.value)} />
            <div className="flex gap-2"><Button disabled={action.busy} onClick={() => send('approve', note, 'approved')}>{F('approve')}</Button>
              <Button variant="secondary" disabled={action.busy || !comment.trim()} onClick={() => send('reject', note, 'rejected')}>{F('reject')}</Button></div>
          </div>
        )}
        {approval === 'own-draft' && <p className="text-sm text-fg-secondary">{F('ownDraft')}</p>}
        {retirement === 'request' && (
          <form className="space-y-3 border-t border-border-subtle pt-4" onSubmit={(e) => { e.preventDefault(); send('retirement', { reason: comment.trim() }, 'retireRequested'); }}>
            <Input label={F('retireReason')} value={comment} required maxLength={2000} onChange={(e) => setComment(e.target.value)} />
            <Button type="submit" variant="secondary" disabled={action.busy || !comment.trim()}>{F('retire')}</Button>
          </form>
        )}
        {retirement === 'own-request' && <p className="text-sm text-fg-secondary">{F('retireOther')}</p>}
        {retirement === 'decide' && (
          <div className="flex gap-2 border-t border-border-subtle pt-4"><Button disabled={action.busy} onClick={() => send('retirement/approve', {}, 'retired')}>{F('confirmRetire')}</Button>
            <Button variant="secondary" disabled={action.busy} onClick={() => send('retirement/reject', {}, 'retireKept')}>{F('keep')}</Button></div>
        )}
      </div>
    </Drawer>
  );
}
