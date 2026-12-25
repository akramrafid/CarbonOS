'use client';

// The base year (GHG Protocol Corporate Standard, chapter 5) as three decisions: the year itself, each change, and the
// recalculation. One person enters, another decides. The service measures; this page shows its answers with their source.
import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Dialog } from '../../../../components/ui/Dialog';
import { MetricValue } from '../../../../components/ui/Metric';
import { StepFlow } from '../../../../components/ui/StepFlow';
import { esgSend } from '../../../../lib/esgApi';
import { formatDates } from '../../../../lib/format';
import { Button, Input, Loading, Notice, Panel, Select, Table, formValues, formatQuantity, personName, useAction, useEsgData } from '../ui';
import { BaseYearState } from '../reports/AccountingBlocks';
import ChangeForm from './ChangeForm';
import Decision from './Decision';
import { baseYearSteps, changeEffect } from './baseYearModel';

const SCOPES = ['scope1', 'scope2', 'scope3'];
const signed = (value) => `${Number(value) > 0 ? '+' : ''}${formatQuantity(value)}`;
const percent = (share) => Number((Number(share) * 100).toFixed(4));

/** Three scope figures in one cell. No figure is said in words, never as zero. */
function Scopes({ of, none, format = formatQuantity }) {
  const { t } = useTranslation();
  return (
    <dl className="grid w-fit grid-cols-[auto_auto] gap-x-3 text-caption tabular-nums max-sm:ml-auto">
      {SCOPES.map((s) => <div key={s} className="contents"><dt className="text-fg-secondary">{t(`workspace.baseYear.${s}`)}</dt><dd className="text-right">{of(s) === null || of(s) === undefined ? none : format(of(s))}</dd></div>)}
    </dl>
  );
}

/** How far the approved changes are from the threshold. Both figures are the service's; the bar only places them. */
function Threshold({ value }) {
  const { t } = useTranslation();
  if (!value.policy || value.cumulative_pct === null || value.cumulative_pct === undefined) return null;
  const pct = Number(value.cumulative_pct);
  const limit = Number(value.threshold_pct);
  const top = Math.max(pct, limit) * 1.25;
  return (
    <figure className="space-y-2" data-base-threshold>
      <figcaption className="text-ui text-fg-primary">{t('workspace.baseYear.cumulative', { pct, threshold: limit })}</figcaption>
      <div aria-hidden="true" title={t('workspace.baseYearPage.thresholdBar')} className="relative h-3 rounded-sm bg-bg-muted">
        <span className={`absolute inset-y-0 left-0 rounded-sm ${pct >= limit ? 'bg-status-danger' : 'bg-accent'}`} style={{ width: `${(pct / top) * 100}%` }} />
        <span className="absolute -inset-y-1 w-0.5 bg-fg-primary" style={{ left: `${(limit / top) * 100}%` }} />
      </div>
    </figure>
  );
}

export default function BaseYearPanel({ can, me, periods, facilities }) {
  const { t, i18n } = useTranslation();
  const B = (key, options) => t(`workspace.baseYear.${key}`, options);
  const P = (key, options) => t(`workspace.baseYearPage.${key}`, options);
  const assessment = useEsgData('/api/esg/base-year-policy/assessment');
  const versions = useEsgData('/api/esg/base-year-policy/versions?limit=50');
  const changes = useEsgData('/api/esg/base-year-changes?limit=100');
  const restatements = useEsgData('/api/esg/base-year-restatements?limit=50');
  const [dialog, setDialog] = useState(null); // 'propose' | 'change' | 'restate' | 'whatIf'
  const [ownership, setOwnership] = useState(null); // the ownership change that is being measured
  const [answer, setAnswer] = useState(null);
  const action = useAction();
  const periodName = Object.fromEntries((periods || []).map((p) => [p.id, p.name]));
  const facilityName = Object.fromEntries((facilities || []).map((f) => [f.id, f.name]));
  const state = assessment.data;
  const rows = { versions: versions.data?.items, changes: changes.data?.items, restatements: restatements.data?.items };
  const older = (rows.versions || []).flatMap((v) => v.restatement_history || []);
  const open = state?.ownership_changes_not_assessed || [];
  const day = (d) => formatDates(d, null, i18n.language);

  const send = async (path, body, message, method = 'POST') => {
    const done = await action.run(() => esgSend(method, path, body), message);
    if (done) { setDialog(null); setOwnership(null); await Promise.all([assessment.reload(), versions.reload(), changes.reload(), restatements.reload()]); }
    return done;
  };
  const decide = (path) => (decision, comment) => send(`${path}/${decision}`, { comment: comment.trim() || null }, B(`decided.${decision}`));
  const submit = (path, message, method) => (e) => { e.preventDefault(); send(path, formValues(e.currentTarget), message, method); };
  const tryChange = async (e) => {
    e.preventDefault();
    const body = formValues(e.currentTarget);
    setAnswer((await action.run(() => esgSend('POST', '/api/esg/base-year-policy/evaluate', body))) || null);
  };
  const show = (name) => { setAnswer(null); setDialog(name); };

  const buttons = {
    policy: can.admin && periods?.length > 0 && <Button size="sm" onClick={() => show('propose')}>{B('propose')}</Button>,
    changes: state?.policy && <div className="flex flex-wrap gap-2">{can.admin && <Button size="sm" onClick={() => show('change')}>{B('recordChange')}</Button>}<Button size="sm" variant="ghost" onClick={() => show('whatIf')}>{B('whatIf')}</Button></div>,
    restatement: can.admin && state?.changes?.length > 0 && <Button size="sm" onClick={() => show('restate')}>{B('requestRestatement')}</Button>,
  };
  const who = (values = {}) => Object.fromEntries(Object.entries(values).map(([k, v]) => [k, ['by', 'reviewer'].includes(k) ? personName(v, t) : v]));

  return (
    <div className="space-y-8">
      {!dialog && (action.error || action.message) && <Notice error={action.error} message={action.message} />}
      <Panel title={B('title')} description={B('description')}>
        <Loading state={assessment}>
          <div className="grid gap-6 lg:grid-cols-12">
            <div className="space-y-4 lg:col-span-5">
              <MetricValue size="lead" value={state?.policy ? formatQuantity(state.base_year_tco2e) : null} unit="tCO₂e" missing={P('noBase')}
                label={state?.policy ? `${state.policy.period}, ${formatDates(state.policy.start_date, state.policy.end_date, i18n.language)}` : null} />
              <BaseYearState value={state} />
              {state && <Threshold value={state} />}
            </div>
            {state?.policy && (
              <dl className="grid content-start gap-x-6 gap-y-3 text-ui sm:grid-cols-3 lg:col-span-7">
                {SCOPES.map((s) => <div key={s}><dt className="text-caption text-fg-secondary">{B(s)} (tCO₂e)</dt><dd className="font-semibold tabular-nums text-fg-primary" data-base-figure={s}>{state.policy.figures_tco2e[s] === null ? B('notIncluded') : formatQuantity(state.policy.figures_tco2e[s])}</dd></div>)}
                <div className="sm:col-span-3"><dt className="text-caption text-fg-secondary">{B('threshold')}</dt><dd className="text-fg-primary">{Number(state.threshold_pct)}%. {B(state.cumulative_basis === 'net' ? 'netBasis' : 'gross')}. {P('standard')}.</dd></div>
                <div className="break-words sm:col-span-3"><dt className="text-caption text-fg-secondary">{B('evidence')}</dt><dd className="text-fg-primary">{state.policy.evidence || '—'}</dd></div>
              </dl>
            )}
          </div>
        </Loading>
        <div className="pt-4">
          <StepFlow columns label={P('stepsTitle')} steps={baseYearSteps({ assessment: state, ...rows }).map((s) => ({
            ...s, title: P(`steps.${s.id}`), detail: s.text ? P(`detail.${s.text}`, who(s.values)) : null, action: buttons[s.id] || null,
          }))} />
        </div>
        {open.length > 0 && (
          <section aria-label={B('openOwnership')} className="space-y-2 border-l-2 border-status-warning pl-4">
            <h3 className="text-base font-semibold text-fg-primary">{B('openOwnership')}</h3>
            <ul className="space-y-2 text-ui text-fg-primary">
              {open.map((o) => (
                <li key={o.ownership_id + o.effective_date} className="flex flex-wrap items-center gap-3">
                  {facilityName[o.facility_id] || o.facility_id}, {day(o.effective_date)}: {B('share', { before: percent(o.share_before), after: percent(o.share_after) })}
                  {can.admin && <Button size="sm" onClick={() => { setOwnership(o); show('change'); }}>{B('measure')}</Button>}
                </li>
              ))}
            </ul>
          </section>
        )}
      </Panel>

      <Panel title={B('versions')}>
        <Loading state={versions} empty={B('none')}>
          <Table caption={B('versions')} rows={rows.versions || []} columns={[
            { key: 'version', label: B('version'), render: (v) => <><span className="font-semibold">{v.version}</span><span className="block text-caption text-fg-secondary">{periodName[v.base_year_period_id] || v.base_year_period_id}</span></> },
            { key: 'figures', label: B('figures'), render: (v) => <Scopes of={(s) => v[`base_year_${s}_tco2e`]} none={B('notIncluded')} /> },
            { key: 'source', label: B('source'), render: (v) => <><span className="font-medium">{B(v.source)}</span><span className="block max-w-xs break-words text-caption text-fg-secondary">{v.evidence}</span></> },
            { key: 'method', label: P('method'), render: (v) => (v.methodology_version ? <span className="font-mono text-caption">{v.methodology_version}</span> : <span className="text-caption text-fg-secondary">{P('methodTyped')}</span>) },
            { key: 'threshold', label: B('threshold'), align: 'right', render: (v) => `${Number(v.significance_threshold_pct)}%` },
            { key: 'status', label: t('workspace.common.status'), render: (v) => <Decision row={v} author={v.updated_by} allowed={can.admin} me={me} busy={action.busy} onDecide={decide(`/api/esg/base-year-policy/versions/${v.id}`)} /> },
          ]} />
          {older.length > 0 && (
            <details><summary className="cursor-pointer py-1 text-ui text-fg-primary">{B('older')} ({older.length})</summary>
              <ul className="space-y-1 text-ui text-fg-secondary">{older.map((h) => <li key={h.evaluated_at}>{day(h.evaluated_at)}: {formatQuantity(h.delta_tco2e)} tCO₂e. {h.reason}</li>)}</ul></details>
          )}
        </Loading>
      </Panel>

      <Panel title={B('changes')}>
        <Loading state={changes} empty={B('none')}>
          <Table caption={B('changes')} rows={rows.changes || []} columns={[
            { key: 'kind', label: B('kind'), render: (c) => <><span className="font-medium">{B(`kinds.${c.kind}`)}</span><span className="block text-caption text-fg-secondary">{[facilityName[c.facility_id], day(c.effective_date)].filter(Boolean).join(', ')}</span></> },
            { key: 'figures', label: B('figures'), render: (c) => <Scopes of={(s) => c[`${s}_tco2e`]} none={B('unknownFigure')} /> },
            { key: 'effect', label: B('changeEffect'), align: 'right', render: (c) => {
              const effect = changeEffect(c, state, rows.restatements);
              const by = effect.restatement;
              return (
                <div data-change-effect={effect.state}>
                  <span className="font-semibold tabular-nums">{effect.delta === null ? (effect.state === 'none' ? '—' : B('unknownFigure')) : signed(effect.delta)}</span>
                  <span className="block text-caption text-fg-secondary">{B('share', { before: percent(c.share_before), after: percent(c.share_after) })}</span>
                  {effect.byScope && <Scopes of={(s) => effect.byScope[s]} none={B('notIncluded')} format={signed} />}
                  {effect.state === 'applied' && <span className="block text-caption text-fg-secondary">{by ? `${P('applied', { from: by.from_version, to: by.to_version })}, ${P('approvedBy', { who: personName(by.reviewed_by, t) })}` : P('appliedUnknown')}</span>}
                </div>
              );
            } },
            { key: 'reason', label: B('reason'), render: (c) => <div className="max-w-xs">{c.reason}<span className="block break-words text-caption text-fg-secondary">{B('evidence')}: {c.evidence_ref}</span></div> },
            { key: 'status', label: t('workspace.common.status'), render: (c) => <Decision row={c} author={c.created_by} allowed={can.review} me={me} busy={action.busy} onDecide={decide(`/api/esg/base-year-changes/${c.id}`)} /> },
          ]} />
        </Loading>
      </Panel>

      {rows.restatements?.length > 0 && (
        <Panel title={B('restatements')}>
          <Table caption={B('restatements')} rows={rows.restatements} columns={[
            { key: 'from_version', label: B('version'), render: (r) => <span className="font-semibold">{B('fromTo', { from: r.from_version, to: r.to_version ?? '—' })}</span> },
            { key: 'after', label: `${B('total')} (tCO₂e)`, align: 'right', render: (r) => <span className="tabular-nums">{formatQuantity(r.assessment.base_year_tco2e)} → <strong>{formatQuantity(r.assessment.recalculated_total_tco2e)}</strong></span> },
            { key: 'reason', label: B('reason'), render: (r) => <div className="max-w-md">{r.reason}</div> },
            { key: 'status', label: t('workspace.common.status'), render: (r) => <Decision row={r} author={r.requested_by} allowed={can.admin} me={me} busy={action.busy} onDecide={decide(`/api/esg/base-year-restatements/${r.id}`)} /> },
          ]} />
        </Panel>
      )}

      {dialog === 'propose' && (
        <Dialog side="right" onClose={() => setDialog(null)} title={B('propose')} subtitle={P('detail.policyNone')}>
          <form onSubmit={submit('/api/esg/base-year-policy', B('proposed'), 'PUT')} className="grid gap-4 sm:grid-cols-2" aria-label={B('propose')}>
            <Select label={B('period')} name="base_year_period_id" options={periods.map((p) => [p.id, `${p.name} (${t(`workspace.status.${p.status}`, p.status)})`])} required />
            <Input label={`${B('threshold')} (%)`} name="significance_threshold_pct" type="number" step="0.01" min="0.01" max="100" defaultValue="5" required />
            <div className="sm:col-span-2"><Select label={B('basis')} name="cumulative_basis" options={[['gross', B('gross')], ['net', B('netBasis')]]} /></div>
            <p className="text-ui text-fg-secondary sm:col-span-2">{B('proposeHelp')}</p>
            {SCOPES.map((s) => <Input key={s} label={`${B(s)} (tCO₂e)`} name={`base_year_${s}_tco2e`} type="number" step="any" min="0" />)}
            <Input label={B('evidence')} name="evidence" maxLength={2000} />
            <div className="sm:col-span-2"><Input label={B('reason')} name="reason" maxLength={2000} /></div>
            <div className="space-y-3 sm:col-span-2"><Notice error={action.error} /><Button type="submit" variant="primary" disabled={action.busy}>{B('send')}</Button></div>
          </form>
        </Dialog>
      )}
      {dialog === 'change' && (
        <Dialog side="right" onClose={() => { setDialog(null); setOwnership(null); }} title={B('recordChange')} subtitle={P('detail.changesNone')}>
          <ChangeForm ownership={ownership} options={open} facilities={facilities} busy={action.busy} error={action.error} onSave={(body) => send('/api/esg/base-year-changes', body, B('changeSaved'))} />
        </Dialog>
      )}
      {dialog === 'restate' && (
        <Dialog onClose={() => setDialog(null)} title={B('requestRestatement')} subtitle={B('restatementHelp')}>
          <form onSubmit={submit('/api/esg/base-year-restatements', B('restatementSent'))} className="space-y-4" aria-label={B('requestRestatement')}>
            <Input label={B('reason')} name="reason" required maxLength={2000} />
            <Notice error={action.error} />
            <Button type="submit" disabled={action.busy}>{B('requestRestatement')}</Button>
          </form>
        </Dialog>
      )}
      {dialog === 'whatIf' && (
        <Dialog onClose={() => setDialog(null)} title={B('whatIf')} subtitle={B('whatIfHelp')}>
          <form onSubmit={tryChange} className="space-y-4" aria-label={B('whatIf')}>
            <Input label={B('delta')} name="structural_change_delta_tco2e" type="number" step="any" required />
            <Input label={B('reason')} name="reason" required maxLength={1000} />
            <Notice error={action.error} />
            <Button type="submit" disabled={action.busy}>{B('tryIt')}</Button>
            {answer && <p role="status" className="text-ui text-fg-primary"><strong>{B(answer.status)}.</strong> {answer.cumulative_pct === null ? B('noRatio') : B('whatIfResult', { pct: Number(answer.cumulative_pct), threshold: Number(answer.threshold_pct) })}</p>}
          </form>
        </Dialog>
      )}
    </div>
  );
}
