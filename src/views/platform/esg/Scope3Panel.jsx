'use client';

// Scope 3 value-chain ledger (GHG Protocol Categories 1-15) with dual-control review.
import { useState } from 'react';
import { esgSend } from '../../../lib/esgApi';
import { Button, Input, Loading, Notice, Panel, Select, StatusBadge, Table, formValues, useAction, useEsgData } from './ui';

const FALLBACK_CATEGORIES = [
  ['cat_1_purchased_goods', 'Cat 1: Purchased goods & services'],
  ['cat_2_capital_goods', 'Cat 2: Capital goods'],
  ['cat_3_fuel_energy_related', 'Cat 3: Fuel- and energy-related activities'],
  ['cat_4_upstream_transport', 'Cat 4: Upstream transportation & distribution'],
  ['cat_5_waste_generated', 'Cat 5: Waste generated in operations'],
  ['cat_6_business_travel', 'Cat 6: Business travel'],
  ['cat_7_employee_commuting', 'Cat 7: Employee commuting'],
  ['cat_8_upstream_leased_assets', 'Cat 8: Upstream leased assets'],
  ['cat_9_downstream_transport', 'Cat 9: Downstream transportation & distribution'],
  ['cat_10_processing_sold_products', 'Cat 10: Processing of sold products'],
  ['cat_11_use_sold_products', 'Cat 11: Use of sold products'],
  ['cat_12_eol_sold_products', 'Cat 12: End-of-life treatment of sold products'],
  ['cat_13_downstream_leased_assets', 'Cat 13: Downstream leased assets'],
  ['cat_14_franchises', 'Cat 14: Franchises'],
  ['cat_15_investments', 'Cat 15: Investments'],
];

const METHOD_OPTIONS = [
  ['supplier_specific', 'Supplier-specific (primary)'],
  ['hybrid', 'Hybrid (primary + secondary)'],
  ['average_data', 'Average-data (physical quantity)'],
  ['spend_based', 'Spend-based (EEIO)'],
];

const QUALITY_OPTIONS = [
  ['', 'Unspecified'],
  ['metered', 'Metered'],
  ['billed', 'Billed'],
  ['estimated', 'Estimated'],
  ['default', 'Default'],
];

const toTonnes = (kg) => (Number(kg || 0) / 1000).toLocaleString(undefined, { maximumFractionDigits: 3 });

export default function Scope3Panel({ can, me, periods, facilities }) {
  const [periodId, setPeriodId] = useState(periods?.[0]?.id || '');
  const [categoryFilter, setCategoryFilter] = useState('');
  const [rejectingId, setRejectingId] = useState(null);
  const [rejectComment, setRejectComment] = useState('');

  const catalog = useEsgData('/api/esg/scope3/categories');
  const queryPath = periodId
    ? `/api/esg/scope3-records?period_id=${encodeURIComponent(periodId)}${categoryFilter ? `&category=${encodeURIComponent(categoryFilter)}` : ''}&limit=200`
    : null;
  const records = useEsgData(queryPath);
  const action = useAction();

  if (!periods?.length) {
    return (
      <Panel title="Scope 3 value-chain ledger">
        <p className="text-sm text-fg-secondary">Create a reporting period first to record Scope 3 value-chain emissions.</p>
      </Panel>
    );
  }

  const period = periods.find((p) => p.id === periodId);
  const categoryOptions = catalog.data?.categories?.length
    ? catalog.data.categories.map((c) => [c.key, c.name])
    : FALLBACK_CATEGORIES;
  const categoryLabel = Object.fromEntries(categoryOptions);
  const facilityName = Object.fromEntries((facilities || []).map((f) => [f.id, f.name]));

  const rows = records.data?.items || [];
  const approvedRows = rows.filter((r) => r.status === 'APPROVED');
  const approvedKg = approvedRows.reduce((acc, r) => acc + Number(r.emissions_kg || 0), 0);
  const coveredCategories = new Set(approvedRows.map((r) => r.category)).size;
  const pendingReviewCount = rows.filter((r) => r.status === 'SUBMITTED').length;

  const createRecord = async (e) => {
    e.preventDefault();
    const form = e.currentTarget;
    const raw = formValues(form);
    const payload = {
      period_id: periodId,
      facility_id: raw.facility_id || null,
      category: raw.category,
      calculation_method: raw.calculation_method,
      supplier_name: raw.supplier_name || null,
      activity_description: raw.activity_description,
      quantity: raw.quantity,
      unit: raw.unit,
      factor_kgco2e_per_unit: raw.factor_kgco2e_per_unit,
      factor_source: raw.factor_source,
      data_quality: raw.data_quality || null,
      uncertainty_pct: raw.uncertainty_pct || null,
    };
    const created = await action.run(
      () => esgSend('POST', '/api/esg/scope3-records', payload),
      'Scope 3 record saved as DRAFT. Submit it for independent approval.',
    );
    if (created) {
      form.reset();
      await records.reload();
    }
  };

  const submitRecord = async (id) => {
    if (await action.run(() => esgSend('POST', `/api/esg/scope3-records/${id}/submit`), 'Scope 3 record submitted for independent review.')) {
      await records.reload();
    }
  };

  const approveRecord = async (id) => {
    if (await action.run(() => esgSend('POST', `/api/esg/scope3-records/${id}/approve`, {}), 'Scope 3 record approved for period inventory.')) {
      await records.reload();
    }
  };

  const rejectRecord = async (id) => {
    if (!rejectComment.trim()) return;
    if (await action.run(() => esgSend('POST', `/api/esg/scope3-records/${id}/reject`, { comment: rejectComment.trim() }), 'Scope 3 record rejected with review comment.')) {
      setRejectingId(null);
      setRejectComment('');
      await records.reload();
    }
  };

  return (
    <div className="space-y-6">
      <Notice error={action.error} message={action.message} />

      <Panel
        title="Scope 3 value-chain inventory"
        description="GHG Protocol Scope 3 Categories 1–15. Only independently APPROVED records are rolled into locked period snapshots and combined uncertainty."
        actions={
          <div className="flex flex-wrap items-end gap-3">
            <div className="w-full sm:w-56">
              <Select
                label="Reporting period"
                value={periodId}
                onChange={(e) => setPeriodId(e.target.value)}
                options={periods.map((p) => [p.id, `${p.name} (${p.status})`])}
              />
            </div>
            <div className="w-full sm:w-64">
              <Select
                label="Category filter"
                value={categoryFilter}
                onChange={(e) => setCategoryFilter(e.target.value)}
                options={[['', 'All 15 Scope 3 categories'], ...categoryOptions]}
              />
            </div>
          </div>
        }
      >
        <div className="grid gap-3 sm:grid-cols-3">
          <div className="rounded-xl border border-border-subtle bg-bg-canvas p-4">
            <div className="font-mono text-[11px] uppercase tracking-wider text-fg-secondary">Approved Scope 3 total</div>
            <div className="mt-1 text-2xl font-semibold text-fg-primary">{toTonnes(approvedKg)} tCO₂e</div>
            <div className="mt-1 text-xs text-fg-secondary">{approvedRows.length} approved record(s)</div>
          </div>
          <div className="rounded-xl border border-border-subtle bg-bg-canvas p-4">
            <div className="font-mono text-[11px] uppercase tracking-wider text-fg-secondary">Category coverage</div>
            <div className="mt-1 text-2xl font-semibold text-fg-primary">{coveredCategories} / 15</div>
            <div className="mt-1 text-xs text-fg-secondary">GHG Protocol Scope 3 categories with approved data</div>
          </div>
          <div className="rounded-xl border border-border-subtle bg-bg-canvas p-4">
            <div className="font-mono text-[11px] uppercase tracking-wider text-fg-secondary">Awaiting review</div>
            <div className="mt-1 text-2xl font-semibold text-fg-primary">{pendingReviewCount}</div>
            <div className="mt-1 text-xs text-fg-secondary">Requires independent reviewer (separation of duties)</div>
          </div>
        </div>

        <Loading state={records} empty="No Scope 3 records logged for this reporting period yet.">
          <Table
            caption="Scope 3 value-chain records"
            rows={rows}
            columns={[
              {
                key: 'category',
                label: 'Category',
                render: (r) => (
                  <div>
                    <div className="font-medium text-fg-primary">{categoryLabel[r.category] || r.category}</div>
                    <div className="text-xs text-fg-secondary">{r.calculation_method.replace('_', ' ')}</div>
                  </div>
                ),
              },
              {
                key: 'activity_description',
                label: 'Activity & Supplier',
                render: (r) => (
                  <div>
                    <div>{r.activity_description}</div>
                    <div className="text-xs text-fg-secondary">
                      {r.supplier_name ? `Supplier: ${r.supplier_name}` : 'No supplier recorded'}
                      {r.facility_id ? ` · ${facilityName[r.facility_id] || r.facility_id}` : ''}
                    </div>
                    <div className="text-xs text-fg-muted">Factor source: {r.factor_source}</div>
                  </div>
                ),
              },
              {
                key: 'quantity',
                label: 'Quantity × Factor',
                render: (r) => (
                  <span className="font-mono text-xs">
                    {Number(r.quantity).toLocaleString()} {r.unit} × {Number(r.factor_kgco2e_per_unit)} kgCO₂e/{r.unit}
                  </span>
                ),
              },
              {
                key: 'emissions_kg',
                label: 'Emissions',
                render: (r) => <span className="font-mono text-xs font-semibold">{toTonnes(r.emissions_kg)} tCO₂e</span>,
              },
              {
                key: 'status',
                label: 'Status',
                render: (r) => (
                  <div className="space-y-1">
                    <StatusBadge status={r.status} />
                    <div className="text-[11px] text-fg-muted">By {r.created_by}</div>
                    {r.reviewed_by && <div className="text-[11px] text-fg-muted">Reviewed: {r.reviewed_by}</div>}
                    {r.review_comment && <div className="text-[11px] text-amber-800 dark:text-amber-300">{r.review_comment}</div>}
                  </div>
                ),
              },
              {
                key: 'actions',
                label: 'Workflow',
                render: (r) => {
                  if (period?.status !== 'OPEN') {
                    return <span className="text-xs text-fg-muted">Period locked</span>;
                  }
                  if ((r.status === 'DRAFT' || r.status === 'REJECTED') && can.write) {
                    return (
                      <Button size="sm" variant="secondary" disabled={action.busy} onClick={() => submitRecord(r.id)}>
                        Submit
                      </Button>
                    );
                  }
                  if (r.status === 'SUBMITTED' && can.review) {
                    const isSelf = r.created_by === me;
                    return (
                      <div className="space-y-2">
                        <div className="flex flex-wrap gap-2">
                          <Button size="sm" disabled={action.busy || isSelf} onClick={() => approveRecord(r.id)}>
                            Approve
                          </Button>
                          <Button
                            size="sm"
                            variant="secondary"
                            disabled={action.busy || isSelf}
                            onClick={() => setRejectingId(rejectingId === r.id ? null : r.id)}
                          >
                            Reject
                          </Button>
                        </div>
                        {isSelf && (
                          <div className="text-[11px] text-fg-secondary">Independent reviewer required</div>
                        )}
                        {rejectingId === r.id && !isSelf && (
                          <div className="flex flex-col gap-2 pt-1">
                            <Input
                              label="Rejection reason"
                              value={rejectComment}
                              onChange={(e) => setRejectComment(e.target.value)}
                              placeholder="Cite missing supplier invoice or factor proof"
                            />
                            <Button
                              size="sm"
                              variant="secondary"
                              disabled={action.busy || !rejectComment.trim()}
                              onClick={() => rejectRecord(r.id)}
                            >
                              Confirm reject
                            </Button>
                          </div>
                        )}
                      </div>
                    );
                  }
                  return <span className="text-xs text-fg-muted">—</span>;
                },
              },
            ]}
          />
        </Loading>
      </Panel>

      {can.write && period?.status === 'OPEN' && (
        <Panel
          title="Record Scope 3 activity"
          description="Deterministic emissions calculation (quantity × kgCO₂e/unit) stored as DRAFT until submitted and independently approved."
        >
          <form onSubmit={createRecord} className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3" aria-label="New Scope 3 record">
            <Select label="Scope 3 category" name="category" options={categoryOptions} required />
            <Select label="Calculation method" name="calculation_method" options={METHOD_OPTIONS} required />
            <Select
              label="Facility (optional)"
              name="facility_id"
              options={[['', 'Organization-wide'], ...(facilities || []).map((f) => [f.id, f.name])]}
            />
            <Input label="Activity description" name="activity_description" required maxLength={500} placeholder="Inbound cotton yarn freight (Chattogram to Savar)" />
            <Input label="Supplier / counterparty" name="supplier_name" maxLength={200} placeholder="Padma Intermodal Logistics" />
            <Input label="Factor source citation" name="factor_source" required maxLength={400} placeholder="DEFRA 2024 Freight / Supplier EPD" />
            <Input label="Quantity" name="quantity" type="number" step="any" min="0" required placeholder="2500" />
            <Input label="Unit" name="unit" required maxLength={30} placeholder="tkm, kg, USD" />
            <Input label="Emission factor (kgCO₂e/unit)" name="factor_kgco2e_per_unit" type="number" step="any" min="0" required placeholder="0.105" />
            <Select label="Data quality" name="data_quality" options={QUALITY_OPTIONS} />
            <Input label="Uncertainty ±% (optional)" name="uncertainty_pct" type="number" step="any" min="0" max="1000" placeholder="15" />
            <div className="flex items-end">
              <Button type="submit" disabled={action.busy}>Save Scope 3 draft</Button>
            </div>
          </form>
        </Panel>
      )}
    </div>
  );
}
