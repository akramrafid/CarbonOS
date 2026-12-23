// Source documents, guided bill intake and bill analysis. The open tab and bill are in the URL (?view=, ?bill=, ?doc=), so a
// reload or a link from the ledger returns to the same place.
import { useState } from 'react';
import { useRouter, useSearchParams } from 'next/navigation';
import { useTranslation } from 'react-i18next';
import { sectionHref } from '../../../config/workspaceSections';
import { Button, Loading, Panel, Select, Table, formatQuantity, useEsgData } from './ui';
import BillIntakeWizard from './BillIntakeWizard';
import EvidenceVault from './evidence/EvidenceVault';
import { Tabs } from '../../../components/ui/Tabs';

const DIMENSIONS = ['facility', 'meter', 'band', 'period'];

export default function BillAnalysisPanel({ facilities = [], periods = [], isDemoWorkspace = false, canWrite = false, canReview = false }) {
  const { t, i18n } = useTranslation();
  const A = (key, options) => t(`workspace.analysisPage.${key}`, options);
  const router = useRouter();
  const params = useSearchParams();
  const views = canWrite ? ['documents', 'intake', 'analysis'] : ['documents', 'analysis'];
  const mode = views.includes(params.get('view')) ? params.get('view') : 'documents';
  const bill = params.get('bill');
  const show = (view, billId = null, doc = null) => router.replace(sectionHref('evidence', { view: view === 'documents' ? null : view, bill: billId, doc }), { scroll: false });
  const [query, setQuery] = useState(null);
  const definitions = useEsgData('/api/esg/bill-parameters?status=APPROVED&limit=200');
  const result = useEsgData(query ? `/api/esg/bill-analysis?${new URLSearchParams(query)}` : null);
  const facilityName = Object.fromEntries((facilities || []).map((f) => [f.id, f.name]));
  const keys = [...new Set((definitions.data?.items || []).map((p) => p.key))].sort();
  const labels = Object.fromEntries((definitions.data?.items || []).map((p) => [p.key, p.definition.labels]));
  const parameter = (key) => labels[key]?.[i18n.language] || labels[key]?.en || key;
  const groupBy = query?.group_by ? query.group_by.split(',') : [];
  const rows = (result.data?.rows || []).map((r, i) => ({ ...r, rowKey: i }));

  const run = (e) => {
    e.preventDefault();
    const form = new FormData(e.currentTarget);
    setQuery({ keys: form.getAll('keys').join(','), group_by: form.getAll('group_by').join(','), grain: form.get('grain') });
  };

  return (
    <div className="space-y-6">
      <Tabs label={t('workspace.evidence.title')} tabs={views.map((id) => ({ id, label: t(`workspace.intake.tabs.${id}`) }))} activeTab={mode} onChange={(view) => show(view)} />
      <div>
      {mode === 'documents' ? (
        <EvidenceVault facilities={facilities} canWrite={canWrite} canReview={canReview} onGuided={() => show('intake')}
          billId={bill} documentId={params.get('doc')} page={Number(params.get('page')) || 1} onOpen={({ bill: billId, doc }) => show('documents', billId, doc)} />
      ) : mode === 'intake' ? (
        <BillIntakeWizard facilities={facilities} periods={periods} isDemoWorkspace={isDemoWorkspace}
          billId={bill} onBill={(id) => show('intake', id)} />
      ) : (
        <Panel title={A('title')} description={A('description')}>
          <Loading state={definitions} empty={A('noDefinitions')}>
            <form onSubmit={run} className="grid gap-4 sm:grid-cols-3 sm:items-end" aria-label={A('title')}>
              <Select label={A('parameters')} name="keys" multiple required size={Math.min(8, Math.max(keys.length, 2))} hint={A('several')} options={keys.map((k) => [k, parameter(k)])} />
              <fieldset className="flex flex-col gap-1">
                <legend className="text-caption text-fg-secondary">{A('groupBy')}</legend>
                {DIMENSIONS.map((id) => (
                  <label key={id} className="flex min-h-[32px] items-center gap-2 text-ui text-fg-primary"><input type="checkbox" name="group_by" value={id} defaultChecked={id === 'period'} /> {A(id)}</label>
                ))}
              </fieldset>
              <div className="flex flex-col gap-3">
                <Select label={A('grain')} name="grain" options={[['month', A('month')], ['fiscal_year', A('fiscalYear')]]} />
                <Button type="submit" disabled={!keys.length}>{A('run')}</Button>
              </div>
            </form>
          </Loading>
          {query && (
            <Loading state={{ ...result, data: result.data && { items: rows } }} empty={A('nothing')}>
              <Table caption={A('results')} rowKey="rowKey" rows={rows} columns={[
                ...groupBy.map((d) => ({ key: d, label: A(d), render: (r) => (d === 'facility' ? facilityName[r.facility] || r.facility : r[d] ?? '—') })),
                { key: 'key', label: A('parameter'), render: (r) => parameter(r.key) },
                { key: 'unit', label: t('workspace.common.unit') },
                ...['count', 'sum', 'min', 'max', 'avg'].map((id) => ({ key: id, label: A(id), align: 'right', render: (r) => <span className="tabular-nums">{formatQuantity(r[id])}</span> })),
              ]} />
            </Loading>
          )}
        </Panel>
      )}
      </div>
    </div>
  );
}
