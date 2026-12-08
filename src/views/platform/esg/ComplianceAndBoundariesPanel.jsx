'use client';

// Organizational boundary spans (dated facility ownership) and GHG Protocol Ch. 5 base-year policy.
import { useState } from 'react';
import { esgSend } from '../../../lib/esgApi';
import { Button, Input, Loading, Notice, Panel, Select, StatusBadge, Table, formValues, useAction, useEsgData } from './ui';
import RegulatoryExportsSection from './RegulatoryExportsSection';

export default function ComplianceAndBoundariesPanel({ can, periods, facilities }) {
  const [facilityId, setFacilityId] = useState(facilities?.[0]?.id || '');
  const [baseEval, setBaseEval] = useState(null);

  const ownership = useEsgData(facilityId ? `/api/esg/facilities/${facilityId}/ownership?limit=100` : null);
  const baseYear = useEsgData('/api/esg/base-year-policy');
  const action = useAction();

  const periodName = Object.fromEntries((periods || []).map((p) => [p.id, p.name]));

  const addOwnership = async (e) => {
    e.preventDefault();
    const form = e.currentTarget;
    const raw = formValues(form);
    const payload = {
      effective_from: raw.effective_from,
      effective_to: raw.effective_to || null,
      operational_control: form.elements.operational_control.checked,
      financial_control: form.elements.financial_control.checked,
      equity_share_pct: raw.equity_share_pct || '100',
      change_reason: raw.change_reason || null,
    };
    const created = await action.run(
      () => esgSend('POST', `/api/esg/facilities/${facilityId}/ownership`, payload),
      'Dated facility ownership span recorded for time-weighted boundary accounting.',
    );
    if (created) {
      form.reset();
      await ownership.reload();
    }
  };

  const saveBaseYear = async (e) => {
    e.preventDefault();
    const raw = formValues(e.currentTarget);
    const saved = await action.run(
      () => esgSend('PUT', '/api/esg/base-year-policy', {
        base_year_period_id: raw.base_year_period_id,
        significance_threshold_pct: raw.significance_threshold_pct || '5.0',
        base_year_scope1_tco2e: raw.base_year_scope1_tco2e || '0',
        base_year_scope2_tco2e: raw.base_year_scope2_tco2e || '0',
        base_year_scope3_tco2e: raw.base_year_scope3_tco2e || '0',
      }),
      'Base-year policy updated.',
    );
    if (saved) await baseYear.reload();
  };

  const evaluateTrigger = async (e) => {
    e.preventDefault();
    const form = e.currentTarget;
    const raw = formValues(form);
    const res = await action.run(
      () => esgSend('POST', '/api/esg/base-year-policy/evaluate', {
        structural_change_delta_tco2e: raw.structural_change_delta_tco2e,
        reason: raw.reason,
        apply_restatement: Boolean(form.elements.apply_restatement?.checked),
      }),
      'Base-year structural-change trigger evaluated.',
    );
    if (res) {
      setBaseEval(res);
      if (form.elements.apply_restatement?.checked) await baseYear.reload();
    }
  };

  const hasPolicy = Boolean(baseYear.data && !baseYear.error);

  return (
    <div className="space-y-6">
      <Notice error={action.error} message={action.message} />

      <Panel
        title="Dated organizational boundaries (GHG Protocol Ch. 5)"
        description="Track mid-year acquisitions, divestments, and equity-share changes per facility so period calculations compute time-weighted inclusion shares."
        actions={
          facilities?.length ? (
            <div className="w-full sm:w-64">
              <Select
                label="Facility"
                value={facilityId}
                onChange={(e) => setFacilityId(e.target.value)}
                options={facilities.map((f) => [f.id, f.name])}
              />
            </div>
          ) : null
        }
      >
        {!facilities?.length ? (
          <p className="text-sm text-fg-secondary">Create a facility in Setup first.</p>
        ) : (
          <div className="space-y-4">
            <Loading state={ownership} empty="No dated ownership overrides recorded for this facility. Static facility settings apply.">
              <Table
                caption="Dated facility ownership spans"
                rows={ownership.data?.items || []}
                columns={[
                  { key: 'effective_from', label: 'Effective from' },
                  { key: 'effective_to', label: 'Effective to', render: (r) => r.effective_to || 'Open-ended' },
                  { key: 'operational_control', label: 'Operational ctrl', render: (r) => (r.operational_control ? 'Yes' : 'No') },
                  { key: 'financial_control', label: 'Financial ctrl', render: (r) => (r.financial_control ? 'Yes' : 'No') },
                  { key: 'equity_share_pct', label: 'Equity share %', render: (r) => `${Number(r.equity_share_pct).toFixed(2)}%` },
                  { key: 'change_reason', label: 'Reason' },
                ]}
              />
            </Loading>
            {can.admin && (
              <form onSubmit={addOwnership} className="grid gap-3 border-t border-border-subtle pt-4 sm:grid-cols-2 lg:grid-cols-4" aria-label="Add dated facility ownership">
                <Input label="Effective from" name="effective_from" type="date" required />
                <Input label="Effective to (optional)" name="effective_to" type="date" />
                <Input label="Equity share (%)" name="equity_share_pct" type="number" step="0.01" min="0" max="100" defaultValue="100" required />
                <Input label="Change reason" name="change_reason" maxLength={1000} placeholder="Joint venture stake increase" />
                <label className="flex min-h-[44px] items-center gap-2 text-sm text-fg-primary">
                  <input type="checkbox" name="operational_control" defaultChecked /> Operational control
                </label>
                <label className="flex min-h-[44px] items-center gap-2 text-sm text-fg-primary">
                  <input type="checkbox" name="financial_control" defaultChecked /> Financial control
                </label>
                <div className="flex items-end sm:col-span-2">
                  <Button type="submit" disabled={action.busy}>Add ownership span</Button>
                </div>
              </form>
            )}
          </div>
        )}
      </Panel>

      <Panel
        title="Base-year inventory & recalculation policy (GHG Protocol Ch. 5)"
        description="Configure your organization's base-year inventory and significance threshold to test whether acquisitions, divestments, or methodology updates trigger base-year recalculation."
      >
        {hasPolicy ? (
          <div className="grid gap-3 sm:grid-cols-4">
            <div className="rounded-xl border border-border-subtle bg-bg-canvas p-3">
              <div className="font-mono text-[11px] uppercase text-fg-secondary">Base period</div>
              <div className="mt-1 text-sm font-semibold text-fg-primary">{periodName[baseYear.data.base_year_period_id] || baseYear.data.base_year_period_id}</div>
            </div>
            <div className="rounded-xl border border-border-subtle bg-bg-canvas p-3">
              <div className="font-mono text-[11px] uppercase text-fg-secondary">Trigger threshold</div>
              <div className="mt-1 text-sm font-semibold text-fg-primary">{Number(baseYear.data.significance_threshold_pct)}%</div>
            </div>
            <div className="rounded-xl border border-border-subtle bg-bg-canvas p-3">
              <div className="font-mono text-[11px] uppercase text-fg-secondary">Scope 1 / Scope 2 base</div>
              <div className="mt-1 text-sm font-semibold text-fg-primary">
                {Number(baseYear.data.base_year_scope1_tco2e).toLocaleString()} / {Number(baseYear.data.base_year_scope2_tco2e).toLocaleString()} tCO₂e
              </div>
            </div>
            <div className="rounded-xl border border-border-subtle bg-bg-canvas p-3">
              <div className="font-mono text-[11px] uppercase text-fg-secondary">Scope 3 base</div>
              <div className="mt-1 text-sm font-semibold text-fg-primary">{Number(baseYear.data.base_year_scope3_tco2e).toLocaleString()} tCO₂e</div>
            </div>
          </div>
        ) : (
          <p className="text-sm text-fg-secondary">No base-year policy configured yet.</p>
        )}

        {can.admin && periods?.length > 0 && (
          <form onSubmit={saveBaseYear} className="grid gap-3 border-t border-border-subtle pt-4 sm:grid-cols-3 lg:grid-cols-6" aria-label="Configure base-year policy">
            <Select
              label="Base-year period"
              name="base_year_period_id"
              defaultValue={baseYear.data?.base_year_period_id || periods[0]?.id}
              options={periods.map((p) => [p.id, p.name])}
              required
            />
            <Input label="Threshold (%)" name="significance_threshold_pct" type="number" step="0.1" min="0.1" max="100" defaultValue={baseYear.data?.significance_threshold_pct || '5.0'} required />
            <Input label="Base Scope 1 (tCO₂e)" name="base_year_scope1_tco2e" type="number" step="any" min="0" defaultValue={baseYear.data?.base_year_scope1_tco2e || '0'} required />
            <Input label="Base Scope 2 (tCO₂e)" name="base_year_scope2_tco2e" type="number" step="any" min="0" defaultValue={baseYear.data?.base_year_scope2_tco2e || '0'} required />
            <Input label="Base Scope 3 (tCO₂e)" name="base_year_scope3_tco2e" type="number" step="any" min="0" defaultValue={baseYear.data?.base_year_scope3_tco2e || '0'} required />
            <div className="flex items-end">
              <Button type="submit" disabled={action.busy}>Save policy</Button>
            </div>
          </form>
        )}

        {hasPolicy && (
          <form onSubmit={evaluateTrigger} className="grid gap-3 border-t border-border-subtle pt-4 sm:grid-cols-4" aria-label="Evaluate base-year trigger">
            <Input label="Structural change delta (tCO₂e)" name="structural_change_delta_tco2e" type="number" step="any" required placeholder="125.5" />
            <Input label="Change reason" name="reason" required maxLength={1000} placeholder="Acquisition of dyeing unit" />
            {can.admin && (
              <label className="flex min-h-[44px] items-center gap-2 text-sm text-fg-primary">
                <input type="checkbox" name="apply_restatement" /> Log to restatement history if triggered
              </label>
            )}
            <div className="flex items-end">
              <Button type="submit" variant="secondary" disabled={action.busy}>Evaluate trigger</Button>
            </div>
          </form>
        )}

        {baseEval && (
          <div className="rounded-xl border border-border-subtle bg-bg-canvas p-4 text-sm space-y-1">
            <div className="flex flex-wrap items-center gap-2">
              <span className="font-semibold text-fg-primary">Recalculation trigger result:</span>
              <StatusBadge status={baseEval.recalculation_required ? 'SUBMITTED' : 'APPROVED'} />
              <span className="font-mono text-xs text-fg-secondary">
                {baseEval.recalculation_required ? 'RECALCULATION REQUIRED' : 'BELOW THRESHOLD'}
              </span>
            </div>
            <p className="text-xs text-fg-secondary">
              Delta: {baseEval.structural_change_delta_tco2e} tCO₂e ({baseEval.delta_pct}% vs {baseEval.significance_threshold_pct}% threshold) · Recalculated base total: {baseEval.recalculated_base_year_tco2e} tCO₂e
            </p>
          </div>
        )}

        {hasPolicy && Array.isArray(baseYear.data.restatement_history) && baseYear.data.restatement_history.length > 0 && (
          <Table
            caption="Base-year restatement history"
            rowKey="evaluated_at"
            rows={baseYear.data.restatement_history}
            columns={[
              { key: 'evaluated_at', label: 'Recorded at' },
              { key: 'actor_sub', label: 'Recorded by' },
              { key: 'delta_tco2e', label: 'Delta (tCO₂e)' },
              { key: 'recalculated_base_year_tco2e', label: 'Recalculated base (tCO₂e)' },
              { key: 'reason', label: 'Reason' },
            ]}
          />
        )}
      </Panel>

      <RegulatoryExportsSection periods={periods} facilities={facilities} />
    </div>
  );
}
