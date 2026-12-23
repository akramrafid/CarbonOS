'use client';

// The base year (GHG Protocol Corporate Standard, chapter 5): proposal, measured changes and recalculation, each decided
// by a second person. The service assesses the changes; this panel shows its answer and sends what people enter.
import { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { esgSend } from '../../../../lib/esgApi';
import { Button, Input, Loading, Notice, Panel, Select, Table, formValues, formatQuantity, useAction, useEsgData } from '../ui';
import { BaseYearState } from '../reports/AccountingBlocks';
import ChangeForm from './ChangeForm';
import Decision from './Decision';

const SCOPES = ['scope1', 'scope2', 'scope3'];

/** A figure of the base year. No figure is "not included", never zero. */
export const figure = (value, none) => (value === null || value === undefined ? none : formatQuantity(value));

export default function BaseYearPanel({ can, me, periods, facilities, refresh }) {
  const { t } = useTranslation();
  const B = (key, options) => t(`workspace.baseYear.${key}`, options);
  const assessment = useEsgData('/api/esg/base-year-policy/assessment');
  const versions = useEsgData('/api/esg/base-year-policy/versions?limit=50');
  const changes = useEsgData('/api/esg/base-year-changes?limit=100');
  const restatements = useEsgData('/api/esg/base-year-restatements?limit=50');
  const [ownership, setOwnership] = useState(null); // the ownership change that is being measured
  const [answer, setAnswer] = useState(null);
  const action = useAction();
  const periodName = Object.fromEntries((periods || []).map((p) => [p.id, p.name]));
  const facilityName = Object.fromEntries((facilities || []).map((f) => [f.id, f.name]));
  const state = assessment.data;
  const { reload: assessAgain } = assessment;
  useEffect(() => { if (refresh) assessAgain(); }, [refresh, assessAgain]);
  const older = (versions.data?.items || []).flatMap((v) => v.restatement_history || []);
  const reload = () => Promise.all([assessment.reload(), versions.reload(), changes.reload(), restatements.reload()]);
  const send = async (path, body, message, method = 'POST') => {
    const done = await action.run(() => esgSend(method, path, body), message);
    if (done) await reload();
    return done;
  };
  const decide = (path) => (decision, comment) => send(`${path}/${decision}`, { comment: comment.trim() || null }, B(`decided.${decision}`));
  const submit = (path, message, method) => async (e) => {
    e.preventDefault();
    const form = e.currentTarget;
    if (await send(path, formValues(form), message, method)) form.reset();
  };
  const tryChange = async (e) => {
    e.preventDefault();
    const body = formValues(e.currentTarget);
    setAnswer((await action.run(() => esgSend('POST', '/api/esg/base-year-policy/evaluate', body))) || null);
  };
  const open = state?.ownership_changes_not_assessed || [];
  const section = (title, children) => <section aria-label={title} className="space-y-3 border-t border-border-subtle pt-4"><h3 className="text-base font-semibold text-fg-primary">{title}</h3>{children}</section>;

  return (
    <Panel title={B('title')} description={B('description')}>
      <Notice error={action.error} message={action.message} />
      <Loading state={assessment}>
        <BaseYearState value={state} />
        {state?.policy && (
          <dl className="grid gap-3 text-sm sm:grid-cols-4">
            {SCOPES.map((s) => <div key={s}><dt className="text-fg-secondary">{B(s)}</dt><dd className="font-semibold tabular-nums text-fg-primary" data-base-figure={s}>{figure(state.policy.figures_tco2e[s], B('notIncluded'))}</dd></div>)}
            <div><dt className="text-fg-secondary">{B('threshold')}</dt><dd className="text-fg-primary">{Number(state.threshold_pct)}%, {B(state.cumulative_basis === 'net' ? 'netBasis' : 'gross')}</dd></div>
            <div className="break-words sm:col-span-4"><dt className="text-fg-secondary">{B('evidence')}</dt><dd className="text-fg-primary">{state.policy.evidence || '—'}</dd></div>
          </dl>
        )}
        {open.length > 0 && section(B('openOwnership'), (
          <ul className="space-y-2 text-sm text-fg-primary">
            {open.map((o) => (
              <li key={o.ownership_id + o.effective_date} className="flex flex-wrap items-center gap-3">
                {facilityName[o.facility_id] || o.facility_id}, {o.effective_date}: {B('share', { before: Number(o.share_before) * 100, after: Number(o.share_after) * 100 })}
                {can.admin && <Button size="sm" variant="secondary" onClick={() => setOwnership(o)}>{B('measure')}</Button>}
              </li>
            ))}
          </ul>
        ))}
      </Loading>

      {section(B('changes'), (
        <Loading state={changes} empty={B('none')}>
          <Table caption={B('changes')} rows={changes.data?.items || []} columns={[
            { key: 'kind', label: B('kind'), render: (c) => <>{B(`kinds.${c.kind}`)}<span className="block text-xs text-fg-secondary">{[facilityName[c.facility_id], c.effective_date].filter(Boolean).join(', ')}</span></> },
            { key: 'figures', label: B('figures'), render: (c) => <span className="text-xs tabular-nums">{SCOPES.map((s) => <span key={s} className="block">{B(s)}: {figure(c[`${s}_tco2e`], B('unknownFigure'))}</span>)}</span> },
            { key: 'share', label: B('changeEffect'), render: (c) => {
              const row = state?.changes?.find((x) => x.change_id === c.id);
              return <span className="tabular-nums">{row ? formatQuantity(row.delta_tco2e) : '—'}<span className="block text-xs text-fg-secondary">{B('share', { before: Number(c.share_before) * 100, after: Number(c.share_after) * 100 })}</span></span>;
            } },
            { key: 'reason', label: B('reason'), render: (c) => <>{c.reason}<span className="block break-words text-xs text-fg-secondary">{B('evidence')}: {c.evidence_ref}</span></> },
            { key: 'status', label: t('workspace.common.status'), render: (c) => <Decision row={c} author={c.created_by} allowed={can.review} me={me} busy={action.busy} onDecide={decide(`/api/esg/base-year-changes/${c.id}`)} /> },
          ]} />
        </Loading>
      ))}

      {can.admin && state?.policy && section(B('recordChange'), (
        <ChangeForm key={ownership ? ownership.ownership_id + ownership.effective_date : 'none'} ownership={ownership} options={open} facilities={facilities} busy={action.busy}
          onSave={async (body) => { if (await send('/api/esg/base-year-changes', body, B('changeSaved'))) setOwnership(null); }} />
      ))}

      {state?.policy && section(B('whatIf'), (
        <form onSubmit={tryChange} className="grid gap-3 sm:grid-cols-[1fr_2fr_auto] sm:items-end" aria-label={B('whatIf')}>
          <Input label={B('delta')} name="structural_change_delta_tco2e" type="number" step="any" required />
          <Input label={B('reason')} name="reason" required maxLength={1000} />
          <Button type="submit" variant="secondary" disabled={action.busy}>{B('tryIt')}</Button>
          <p className="text-xs text-fg-secondary sm:col-span-3">{B('whatIfHelp')}</p>
          {answer && <p role="status" className="text-sm text-fg-primary sm:col-span-3"><strong>{B(answer.status)}.</strong> {answer.cumulative_pct === null ? B('noRatio') : B('whatIfResult', { pct: Number(answer.cumulative_pct), threshold: Number(answer.threshold_pct) })}</p>}
        </form>
      ))}

      {(restatements.data?.items?.length > 0 || state?.changes?.length > 0) && section(B('restatements'), (
        <>
          <Loading state={restatements} empty={B('none')}>
            <Table caption={B('restatements')} rows={restatements.data?.items || []} columns={[
              { key: 'from_version', label: B('version'), render: (r) => B('fromTo', { from: r.from_version, to: r.to_version ?? '—' }) },
              { key: 'reason', label: B('reason') },
              { key: 'after', label: B('total'), render: (r) => `${formatQuantity(r.assessment.base_year_tco2e)} → ${formatQuantity(r.assessment.recalculated_total_tco2e)} tCO₂e` },
              { key: 'status', label: t('workspace.common.status'), render: (r) => <Decision row={r} author={r.requested_by} allowed={can.admin} me={me} busy={action.busy} onDecide={decide(`/api/esg/base-year-restatements/${r.id}`)} /> },
            ]} />
          </Loading>
          {can.admin && state?.changes?.length > 0 && (
            <form onSubmit={submit('/api/esg/base-year-restatements', B('restatementSent'))} className="grid gap-3 sm:grid-cols-[1fr_auto] sm:items-end" aria-label={B('requestRestatement')}>
              <Input label={B('reason')} hint={B('restatementHelp')} name="reason" required maxLength={2000} />
              <Button type="submit" variant="secondary" disabled={action.busy}>{B('requestRestatement')}</Button>
            </form>
          )}
        </>
      ))}

      {section(B('versions'), (
        <Loading state={versions} empty={B('none')}>
          <Table caption={B('versions')} rows={versions.data?.items || []} columns={[
            { key: 'version', label: B('version') },
            { key: 'period', label: B('period'), render: (v) => periodName[v.base_year_period_id] || v.base_year_period_id },
            { key: 'figures', label: B('figures'), render: (v) => <span className="text-xs tabular-nums">{SCOPES.map((s) => <span key={s} className="block">{B(s)}: {figure(v[`base_year_${s}_tco2e`], B('notIncluded'))}</span>)}</span> },
            { key: 'source', label: B('source'), render: (v) => <>{B(v.source)}<span className="block max-w-xs break-words text-xs text-fg-secondary">{v.evidence}</span></> },
            { key: 'threshold', label: B('threshold'), render: (v) => `${Number(v.significance_threshold_pct)}%` },
            { key: 'status', label: t('workspace.common.status'), render: (v) => <Decision row={v} author={v.updated_by} allowed={can.admin} me={me} busy={action.busy} onDecide={decide(`/api/esg/base-year-policy/versions/${v.id}`)} /> },
          ]} />
          {older.length > 0 && (
            <details><summary className="cursor-pointer py-1 text-sm text-fg-primary">{B('older')} ({older.length})</summary>
              <ul className="space-y-1 text-sm text-fg-secondary">{older.map((h) => <li key={h.evaluated_at}>{String(h.evaluated_at).slice(0, 10)}: {formatQuantity(h.delta_tco2e)} tCO₂e. {h.reason}</li>)}</ul></details>
          )}
        </Loading>
      ))}

      {can.admin && periods?.length > 0 && section(B('propose'), (
        <form onSubmit={submit('/api/esg/base-year-policy', B('proposed'), 'PUT')} className="grid gap-3 sm:grid-cols-3 sm:items-start" aria-label={B('propose')}>
          <p className="text-sm text-fg-secondary sm:col-span-3">{B('proposeHelp')}</p>
          <Select label={B('period')} name="base_year_period_id" options={periods.map((p) => [p.id, `${p.name} (${t(`workspace.status.${p.status}`, p.status)})`])} required />
          <Input label={`${B('threshold')} (%)`} name="significance_threshold_pct" type="number" step="0.01" min="0.01" max="100" defaultValue="5" required />
          <Select label={B('basis')} name="cumulative_basis" options={[['gross', B('gross')], ['net', B('netBasis')]]} />
          {SCOPES.map((s) => <Input key={s} label={`${B(s)} (tCO₂e)`} name={`base_year_${s}_tco2e`} type="number" step="any" min="0" />)}
          <Input label={B('evidence')} name="evidence" maxLength={2000} />
          <Input label={B('reason')} name="reason" maxLength={2000} />
          <div className="sm:self-end"><Button type="submit" variant="secondary" disabled={action.busy}>{B('send')}</Button></div>
        </form>
      ))}
    </Panel>
  );
}
