// Source documents, guided bill intake and bill analysis. The open tab and bill are in the URL (?view=, ?bill=), so a
// reload or a link from the ledger returns to the same place.
import { useState } from 'react';
import { useRouter, useSearchParams } from 'next/navigation';
import { useTranslation } from 'react-i18next';
import { sectionHref } from '../../../config/workspaceSections';
import { Button, Loading, Panel, Select, Table, useEsgData } from './ui';
import BillIntakeWizard from './BillIntakeWizard';
import EvidenceVault from './evidence/EvidenceVault';
import { Tabs } from '../../../components/ui/Tabs';

const DIMENSIONS = [['facility', 'Facility'], ['meter', 'Meter / account'], ['band', 'TOU band'], ['period', 'Period']];

export default function BillAnalysisPanel({ facilities = [], periods = [], isDemoWorkspace = false, canWrite = false, canReview = false }) {
  const { t } = useTranslation();
  const router = useRouter();
  const params = useSearchParams();
  const views = canWrite ? ['documents', 'intake', 'analysis'] : ['documents', 'analysis'];
  const mode = views.includes(params.get('view')) ? params.get('view') : 'documents';
  const bill = params.get('bill');
  const show = (view, billId = null) => router.replace(sectionHref('evidence', { view: view === 'documents' ? null : view, bill: billId }), { scroll: false });
  const [query, setQuery] = useState(null);
  const definitions = useEsgData('/api/esg/bill-parameters?status=APPROVED&limit=200');
  const result = useEsgData(query ? `/api/esg/bill-analysis?${new URLSearchParams(query)}` : null);
  const facilityName = Object.fromEntries((facilities || []).map((f) => [f.id, f.name]));
  const keys = [...new Set((definitions.data?.items || []).map((p) => p.key))].sort();
  const groupBy = query?.group_by ? query.group_by.split(',') : [];
  const rows = (result.data?.rows || []).map((r, i) => ({ ...r, rowKey: i }));

  const run = (e) => {
    e.preventDefault();
    const form = new FormData(e.currentTarget);
    setQuery({ keys: form.getAll('keys').join(','), group_by: form.getAll('group_by').join(','), grain: form.get('grain') });
  };

  return (
    <div className="space-y-6">
      <div className="border-b border-border-subtle pb-3">
        <Tabs
          tabs={views.map((id) => ({ id, label: t(`workspace.intake.tabs.${id}`) }))}
          activeTab={mode}
          onChange={(view) => show(view)}
        />
      </div>

      {mode === 'documents' ? (
        <EvidenceVault facilities={facilities} canWrite={canWrite} canReview={canReview} onUpload={() => show('intake')}
          openId={bill} onOpen={(id) => show('documents', id)} />
      ) : mode === 'intake' ? (
        <BillIntakeWizard facilities={facilities} periods={periods} isDemoWorkspace={isDemoWorkspace}
          billId={bill} onBill={(id) => show('intake', id)} />
      ) : (
        <Panel title="Bill analysis"
          description="Totals and ranges of confirmed bill values in each parameter's canonical unit. Extracted values count only after a person confirms or corrects them.">
          <Loading state={definitions} empty="No approved bill parameter definitions yet.">
            <form onSubmit={run} className="grid gap-3 sm:grid-cols-3 sm:items-end" aria-label="Bill analysis query">
              <Select label="Parameters" name="keys" multiple required size={Math.min(8, Math.max(keys.length, 2))}
                hint="Hold Ctrl (Cmd on a Mac) to choose several" options={keys.map((k) => [k, k])} />
              <fieldset className="flex flex-col gap-1">
                <legend className="font-mono text-[11px] uppercase tracking-wider text-fg-secondary">Group by</legend>
                {DIMENSIONS.map(([value, label]) => (
                  <label key={value} className="flex items-center gap-2 text-sm text-fg-primary">
                    <input type="checkbox" name="group_by" value={value} defaultChecked={value === 'period'} /> {label}
                  </label>
                ))}
              </fieldset>
              <div className="flex flex-col gap-3">
                <Select label="Period" name="grain" options={[['month', 'Month'], ['fiscal_year', 'Fiscal year (July–June)']]} />
                <Button type="submit" disabled={!keys.length}>Run analysis</Button>
              </div>
            </form>
          </Loading>
          {query && (
            <Loading state={{ ...result, data: result.data && { items: rows } }} empty="No confirmed values for these parameters yet.">
              <Table caption="Bill analysis results" rowKey="rowKey" rows={rows} columns={[
                ...groupBy.map((d) => ({
                  key: d, label: DIMENSIONS.find(([v]) => v === d)?.[1] || d,
                  render: (r) => (d === 'facility' ? facilityName[r.facility] || r.facility : r[d] ?? '—')
                })),
                { key: 'key', label: 'Parameter' },
                { key: 'unit', label: 'Unit' },
                { key: 'count', label: 'Values' },
                { key: 'sum', label: 'Sum' },
                { key: 'min', label: 'Min' },
                { key: 'max', label: 'Max' },
                { key: 'avg', label: 'Mean' },
              ]} />
            </Loading>
          )}
        </Panel>
      )}
    </div>
  );
}
