// Framework disclosure coverage: which requirements have data and a reviewed response. Never shown as compliance.
import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Dialog } from '../../../components/ui/Dialog';
import { FilterBar } from '../../../components/ui/FilterBar';
import { ProgressSegments } from '../../../components/ui/charts/ProgressSegments';
import { METRICS_BN, REQUIREMENTS_BN, serviceName } from '../../../content/workspace/serviceNames';
import { esgDownload, esgSend } from '../../../lib/esgApi';
import { Button, Field, Input, Loading, Notice, Panel, Select, StatusBadge, Table, formatQuantity, keepInAddress, useAction, useEsgData } from './ui';
import AssuranceLadder from './compliance/AssuranceLadder';

const TONE = { APPROVED: 'success', PUBLISHED: 'success', NOT_APPLICABLE: 'neutral', IN_REVIEW: 'waiting', DRAFT: 'waiting', NOT_STARTED: 'neutral', MISSING_DATA: 'danger' };
const FIGURES = { scope1_tco2e: 'scope1', scope2_location_tco2e: 'scope2Location', scope2_market_tco2e: 'scope2Market', scope3_tco2e: 'scope3' };

/** What supports a requirement, or what is missing. Both come from the service with a code that has a sentence here. */
function Support({ of: q }) {
  const { t, i18n } = useTranslation();
  const D = (key, options) => t(`workspace.disclosurePage.${key}`, options);
  const metric = (key, english) => serviceName(METRICS_BN, key, english, i18n.language);
  if (q.gaps?.length) {
    return <ul className="space-y-1 text-ui text-fg-primary">{q.gaps.map((g) => <li key={g.text} className="border-l-2 border-status-danger pl-2">{D(`gap.${g.code}`, { metric: metric(g.metric, g.text.match(/'(.+)'/)?.[1]), text: g.text })}</li>)}</ul>;
  }
  const evidence = Object.entries(q.evidence || {}).map(([key, value]) => {
    if (Array.isArray(value)) return D('values', { metric: metric(key, key.replace(/_/g, ' ')), count: value.length });
    if (FIGURES[key]) return D('figure', { label: t(`workspace.reports.${FIGURES[key]}`), value: formatQuantity(value, 3) });
    if (key === 'energy_consumption') return D('energy');
    return key === 'ghg_snapshot' ? D('locked', { revision: value.revision }) : null;
  }).filter(Boolean);
  if (!evidence.length) return <span className="text-fg-secondary">{q.data_status === 'NARRATIVE_ONLY' ? D('narrativeOnly') : '—'}</span>;
  return <ul className="space-y-1 text-ui text-fg-secondary">{evidence.map((line) => <li key={line}>{line}</li>)}</ul>;
}

function ResponseDialog({ requirement: q, title, busy, error, onClose, onSave }) {
  const { t } = useTranslation();
  const D = (key, options) => t(`workspace.disclosurePage.${key}`, options);
  const save = (e) => {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    onSave({ status: f.get('status'), narrative: f.get('narrative') || null, applicability_rationale: f.get('rationale') || null });
  };
  return (
    <Dialog side="right" onClose={onClose} title={D('editTitle', { ref: q.ref })} subtitle={title}>
      <form onSubmit={save} className="space-y-4" aria-label={D('editTitle', { ref: q.ref })}>
        <Support of={q} />
        <Select label={D('state')} name="status" defaultValue={q.response_status === 'NOT_STARTED' ? 'DRAFT' : q.response_status}
          options={[['DRAFT', D('draft')], ['IN_REVIEW', D('send')], ['NOT_APPLICABLE', D('notApplicable')]]} />
        <Field label={D('narrative')}>{(field) => <textarea {...field} name="narrative" defaultValue={q.narrative || ''} rows={6} className="w-full rounded-control border border-border-strong bg-bg-surface p-3 text-ui text-fg-primary" />}</Field>
        <Input label={D('rationale')} name="rationale" defaultValue={q.applicability_rationale || ''} />
        <Notice error={error} />
        <Button type="submit" variant="primary" disabled={busy}>{D('save')}</Button>
      </form>
    </Dialog>
  );
}

export default function DisclosuresPanel({ me, can, periods }) {
  const { t, i18n } = useTranslation();
  const D = (key, options) => t(`workspace.disclosurePage.${key}`, options);
  const [periodId, setPeriodId] = useState(periods?.[0]?.id || '');
  const [framework, setFramework] = useState('GRI');
  const [editing, setEditing] = useState(null);
  const frameworks = useEsgData('/api/esg/disclosure-frameworks');
  const report = useEsgData(periodId ? `/api/esg/periods/${periodId}/disclosures/${framework}` : null);
  const snapshots = useEsgData(periodId ? `/api/esg/periods/${periodId}/snapshots` : null);
  const action = useAction();
  const base = (ref) => `/api/esg/periods/${periodId}/disclosures/${framework}/${encodeURIComponent(ref)}`;
  if (!periods?.length) return <Panel title={D('title')}><p className="text-ui text-fg-secondary">{D('setupFirst')}</p></Panel>;

  const save = async (body) => { if (await action.run(() => esgSend('PUT', base(editing.ref), body), D('done.save'))) { setEditing(null); report.reload(); } };
  const step = async (ref, verb) => { if (await action.run(() => esgSend('POST', `${base(ref)}/${verb}`), D(`done.${verb}`))) report.reload(); };
  const download = async () => {
    const file = await action.run(() => esgDownload(`/api/esg/periods/${periodId}/disclosures/${framework}?format=csv`));
    if (!file) return;
    const url = URL.createObjectURL(new Blob([file.text], { type: 'text/csv' }));
    Object.assign(document.createElement('a'), { href: url, download: `gap-report-${framework}.csv` }).click();
    URL.revokeObjectURL(url);
  };
  const r = report.data;
  const title = (q) => serviceName(REQUIREMENTS_BN, q.ref, q.title, i18n.language);

  return (
    <Panel title={D('title')} description={D('description')}>
      <FilterBar label={D('filters')} end={<Button onClick={download} disabled={action.busy}>{D('gapReport')}</Button>}>
        <Select label={t('workspace.common.period')} value={periodId} onChange={(e) => { setPeriodId(e.target.value); keepInAddress('period', e.target.value); }} options={periods.map((p) => [p.id, `${p.name} (${t(`workspace.status.${p.status}`, p.status)})`])} />
        <Select label={D('framework')} value={framework} onChange={(e) => setFramework(e.target.value)} options={(frameworks.data?.items || frameworks.data || [{ framework: 'GRI', name: 'GRI' }]).map((f) => [f.framework, f.name])} />
      </FilterBar>
      {!editing && (action.error || action.message) && <Notice error={action.error} message={action.message} />}
      <AssuranceLadder period={periods.find((p) => p.id === periodId) || null} report={r} snapshotCount={snapshots.data?.length ?? null} />
      <Loading tall state={report} empty={D('none')}>
        {r && (
          <div className="grid items-start gap-6 lg:grid-cols-2">
            <ProgressSegments title={D('progress')} segments={Object.entries(r.counts || {}).map(([id, count]) => ({ id, count, tone: TONE[id], label: t(`workspace.status.${id}`, id) }))} />
            <div className="space-y-2 text-ui text-fg-secondary">
              <p role="status" className="font-medium text-fg-primary">{D(r.all_requirements_addressed ? 'allAddressed' : 'gapsRemain')}</p>
              <p>{D('template', { version: r.template_version, perspective: D(`perspective.${r.materiality_perspective}`) })}</p>
            </div>
          </div>
        )}
        <Table caption={D('requirements')} rowKey="ref" rows={r?.requirements || []} columns={[
          { key: 'ref', label: D('requirement'), render: (q) => <div className="max-w-sm"><span className="text-caption text-fg-secondary">{q.ref}</span><span className="block font-medium">{title(q)}</span>{title(q) !== q.title && <span lang="en" className="block text-caption text-fg-secondary">{q.title}</span>}</div> },
          { key: 'status', label: t('workspace.common.status'), render: (q) => <StatusBadge status={q.status} /> },
          { key: 'support', label: D('gapsOrEvidence'), render: (q) => <Support of={q} /> },
          { key: 'narrative', label: D('response'), render: (q) => (q.narrative || q.applicability_rationale ? <div className="max-w-sm">{q.narrative}{q.applicability_rationale && <span className="block text-fg-secondary">{D('notApplicableBecause', { reason: q.applicability_rationale })}</span>}</div> : '—') },
          { key: 'actions', label: t('workspace.ledgerPage.actions'), hideLabel: true, align: 'right', render: (q) => (
            <div className="flex flex-wrap gap-2 sm:justify-end">
              {can.write && q.response_status !== 'PUBLISHED' && <Button size="sm" variant="ghost" aria-label={`${D('edit')}: ${q.ref}`} onClick={() => setEditing(q)}>{D('edit')}</Button>}
              {can.review && q.response_status === 'IN_REVIEW' && q.updated_by !== me && !q.missing.length && <Button size="sm" aria-label={`${D('approve')}: ${q.ref}`} onClick={() => step(q.ref, 'approve')}>{D('approve')}</Button>}
              {can.admin && q.response_status === 'APPROVED' && <Button size="sm" aria-label={`${D('publish')}: ${q.ref}`} onClick={() => step(q.ref, 'publish')}>{D('publish')}</Button>}
            </div>) },
        ]} />
      </Loading>
      {editing && <ResponseDialog requirement={editing} title={title(editing)} busy={action.busy} error={action.error} onClose={() => setEditing(null)} onSave={save} />}
    </Panel>
  );
}
