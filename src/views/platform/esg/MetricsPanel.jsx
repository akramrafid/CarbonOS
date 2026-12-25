// Environmental, social and governance figures: totals with evidence, each reviewed by a second person.
import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Dialog } from '../../../components/ui/Dialog';
import { FilterBar } from '../../../components/ui/FilterBar';
import { METRICS_BN, serviceName } from '../../../content/workspace/serviceNames';
import { esgSend } from '../../../lib/esgApi';
import { Button, Input, Loading, Notice, Panel, Select, StatusBadge, Table, formatQuantity, keepInAddress, useAction, useEsgData } from './ui';

function MetricForm({ defs, name, facilities, busy, error, onSave }) {
  const { t } = useTranslation();
  const M = (key, options) => t(`workspace.metricPage.${key}`, options);
  const [key, setKey] = useState(defs[0].metric_key);
  const def = defs.find((d) => d.metric_key === key);
  const save = (e) => {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    const dimensions = Object.fromEntries(Object.keys(def.dimensions || {}).map((d) => [d, f.get(`dim_${d}`)]).filter(([, v]) => v));
    onSave({ metric_key: def.metric_key, value: f.get('value'), dimensions, ...Object.fromEntries(['facility_id', 'evidence_ref'].map((k) => [k, f.get(k)]).filter(([, v]) => v)) });
  };
  return (
    <form onSubmit={save} className="grid gap-4 sm:grid-cols-2" aria-label={M('form')}>
      <Select label={M('metric')} value={key} onChange={(e) => setKey(e.target.value)} options={defs.map((d) => [d.metric_key, `${name(d.metric_key)} (${M(`units.${d.unit}`)})`])} />
      <Select label={M('where')} name="facility_id" options={[['', M('wholeOrg')], ...(facilities || []).map((f) => [f.id, f.name])]} />
      {def.kind === 'boolean'
        ? <Select label={M('answer')} name="value" options={[['1', M('yes')], ['0', M('no')]]} />
        : <Input label={M('valueIn', { unit: M(`units.${def.unit}`) })} name="value" type="number" min="0" max={def.kind === 'percent' ? 100 : undefined} step={def.kind === 'integer' ? 1 : 'any'} required />}
      {Object.entries(def.dimensions || {}).map(([d, values]) => (
        <Select key={d} label={`${M('breakdown')}: ${M(`dimension.${d}`)}`} name={`dim_${d}`} options={[['', M('noBreakdown')], ...values.map((v) => [v, M(`dimension.${v}`)])]} />
      ))}
      <div className="sm:col-span-2"><Input label={M('evidenceRef')} hint={M('evidenceHint')} name="evidence_ref" maxLength={200} /></div>
      <div className="space-y-3 sm:col-span-2">
        {def.sensitive && <p className="border-l-2 border-status-warning pl-3 text-ui text-fg-primary">{M('sensitive')}</p>}
        <Notice error={error} />
        <Button type="submit" disabled={busy}>{M('save')}</Button>
      </div>
    </form>
  );
}

export default function MetricsPanel({ me, can, periods, facilities }) {
  const { t, i18n } = useTranslation();
  const M = (key, options) => t(`workspace.metricPage.${key}`, options);
  const [periodId, setPeriodId] = useState((periods?.find((p) => p.status === 'OPEN') || periods?.[0])?.id || '');
  const [pillar, setPillar] = useState('');
  const [adding, setAdding] = useState(false);
  const [rejecting, setRejecting] = useState(null);
  const definitions = useEsgData('/api/esg/metric-definitions');
  const figures = useEsgData(periodId ? `/api/esg/metrics?period_id=${periodId}${pillar ? `&pillar=${pillar}` : ''}&limit=200` : null);
  const action = useAction();
  if (!periods?.length) return <Panel title={M('title')}><p className="text-ui text-fg-secondary">{M('setupFirst')}</p></Panel>;

  const period = periods.find((p) => p.id === periodId);
  const defs = definitions.data?.items || definitions.data || [];
  const byKey = Object.fromEntries(defs.map((d) => [d.metric_key, d]));
  const offered = defs.filter((d) => !pillar || d.pillar === pillar);
  const name = (key) => serviceName(METRICS_BN, key, byKey[key]?.name, i18n.language);
  const facilityName = Object.fromEntries((facilities || []).map((f) => [f.id, f.name]));
  const send = async (path, body, step) => {
    if (!(await action.run(() => esgSend('POST', path, body), M(`done.${step}`)))) return;
    setAdding(false); setRejecting(null);
    figures.reload();
  };
  const value = (o) => (byKey[o.metric_key]?.kind === 'boolean' ? M(Number(o.value) === 1 ? 'yes' : 'no') : `${formatQuantity(o.value)} ${M(`units.${o.unit}`, o.unit)}`);

  return (
    <section aria-label={M('title')} className="space-y-4">
      <FilterBar label={M('filters')} end={can.write && period?.status === 'OPEN' && offered.length > 0 && <Button variant="primary" onClick={() => setAdding(true)}>{M('add')}</Button>}>
        <Select label={t('workspace.common.period')} value={periodId} onChange={(e) => { setPeriodId(e.target.value); keepInAddress('period', e.target.value); }} options={periods.map((p) => [p.id, `${p.name} (${t(`workspace.status.${p.status}`, p.status)})`])} />
        <Select label={M('pillar')} value={pillar} onChange={(e) => setPillar(e.target.value)} options={[['', M('pillars.all')], ...['E', 'S', 'G'].map((p) => [p, M(`pillars.${p}`)])]} />
      </FilterBar>
      {!adding && !rejecting && (action.error || action.message) && <Notice error={action.error} message={action.message} />}
      <Loading tall state={figures} empty={M('none')}>
        <Table caption={M('table')} rows={figures.data?.items || []} columns={[
          { key: 'metric_key', label: M('metric'), render: (o) => <><span className="font-medium">{name(o.metric_key)}</span><span className="block text-caption text-fg-secondary">{byKey[o.metric_key] ? M(`pillars.${byKey[o.metric_key].pillar}`) : ''}</span></> },
          { key: 'value', label: M('value'), align: 'right', render: (o) => <span className="whitespace-nowrap font-semibold tabular-nums">{value(o)}</span> },
          { key: 'dimensions', label: M('breakdown'), render: (o) => Object.entries(o.dimensions || {}).map(([k, v]) => `${M(`dimension.${k}`, k)}: ${M(`dimension.${v}`, v)}`).join(', ') || '—' },
          { key: 'facility_id', label: M('where'), render: (o) => (o.facility_id ? facilityName[o.facility_id] || o.facility_id : M('wholeOrg')) },
          { key: 'evidence_ref', label: M('evidence'), render: (o) => <span className="text-fg-secondary">{o.evidence_ref || M('noEvidence')}</span> },
          { key: 'status', label: t('workspace.common.status'), render: (o) => <><StatusBadge status={o.status} />{o.review_comment && <span className="block text-caption text-fg-secondary">{o.review_comment}</span>}</> },
          { key: 'actions', label: t('workspace.ledgerPage.actions'), hideLabel: true, align: 'right', render: (o) => (
            <div className="flex flex-wrap gap-2 sm:justify-end">
              {can.write && ['DRAFT', 'REJECTED'].includes(o.status) && <Button size="sm" disabled={action.busy} aria-label={`${M('submit')}: ${name(o.metric_key)}`} onClick={() => send(`/api/esg/metrics/${o.id}/submit`, undefined, 'submit')}>{M('submit')}</Button>}
              {can.review && o.status === 'SUBMITTED' && (o.created_by === me ? <span className="text-caption text-fg-secondary">{M('other')}</span> : <>
                <Button size="sm" disabled={action.busy} aria-label={`${M('approve')}: ${name(o.metric_key)}`} onClick={() => send(`/api/esg/metrics/${o.id}/approve`, {}, 'approve')}>{M('approve')}</Button>
                <Button size="sm" variant="ghost" disabled={action.busy} aria-label={`${M('reject')}: ${name(o.metric_key)}`} onClick={() => setRejecting(o)}>{M('reject')}</Button></>)}
            </div>) },
        ]} />
      </Loading>
      <p className="max-w-prose text-caption text-fg-secondary">{M('description')}</p>
      {adding && (
        <Dialog side="right" onClose={() => setAdding(false)} title={M('add')} subtitle={`${period.name}. ${M('addDescription')}`}>
          <MetricForm defs={offered} name={name} facilities={facilities} busy={action.busy} error={action.error} onSave={(body) => send('/api/esg/metrics', { ...body, period_id: periodId }, 'create')} />
        </Dialog>
      )}
      {rejecting && (
        <Dialog onClose={() => setRejecting(null)} title={M('reject')} subtitle={name(rejecting.metric_key)}>
          <form className="space-y-4" onSubmit={(e) => { e.preventDefault(); send(`/api/esg/metrics/${rejecting.id}/reject`, { comment: new FormData(e.currentTarget).get('comment') }, 'reject'); }}>
            <Input label={M('rejectReason')} name="comment" required maxLength={2000} />
            <Notice error={action.error} />
            <Button type="submit" variant="destructive" disabled={action.busy}>{M('reject')}</Button>
          </form>
        </Dialog>
      )}
    </section>
  );
}
