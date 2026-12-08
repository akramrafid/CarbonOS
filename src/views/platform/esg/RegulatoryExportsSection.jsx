'use client';

// EU CBAM Transitional Registry XML/JSON export and EUDR/TNFD geospatial compliance screening.
import { useState } from 'react';
import { esgPostText, esgSend } from '../../../lib/esgApi';
import { Button, Input, Notice, Panel, Select, StatusBadge, Table, useAction } from './ui';

const DEFAULT_EUDR_GEOJSON = JSON.stringify({
  type: 'Polygon',
  coordinates: [[[90.26, 23.85], [90.27, 23.85], [90.27, 23.86], [90.26, 23.86], [90.26, 23.85]]],
}, null, 2);

export default function RegulatoryExportsSection({ periods, facilities }) {
  const [periodId, setPeriodId] = useState(periods?.[0]?.id || '');
  const [cbamGoods, setCbamGoods] = useState([
    { cn_code: '7208', good_name: 'Hot-rolled flat steel products', facility_id: facilities?.[0]?.id || '', produced_tonnes: '1000' },
  ]);
  const [cbamResult, setCbamResult] = useState(null);
  const [eudrGeoJson, setEudrGeoJson] = useState(DEFAULT_EUDR_GEOJSON);
  const [eudrCutoff, setEudrCutoff] = useState('2020-12-31');
  const [eudrResult, setEudrResult] = useState(null);
  const action = useAction();

  const facilityName = Object.fromEntries((facilities || []).map((f) => [f.id, f.name]));
  const periodName = Object.fromEntries((periods || []).map((p) => [p.id, p.name]));

  const updateCbamRow = (idx, field, val) => {
    setCbamGoods((prev) => prev.map((row, i) => (i === idx ? { ...row, [field]: val } : row)));
  };

  const addCbamRow = () => {
    setCbamGoods((prev) => [
      ...prev,
      { cn_code: '7601', good_name: 'Unwrought aluminium', facility_id: facilities?.[0]?.id || '', produced_tonnes: '250' },
    ]);
  };

  const removeCbamRow = (idx) => {
    setCbamGoods((prev) => (prev.length > 1 ? prev.filter((_, i) => i !== idx) : prev));
  };

  const buildGoodsPayload = () => ({
    goods_declarations: cbamGoods.map((g) => ({
      cn_code: g.cn_code,
      good_name: g.good_name,
      facility_id: g.facility_id || facilities?.[0]?.id || '',
      produced_tonnes: g.produced_tonnes,
    })),
  });

  const runCbamPreview = async () => {
    if (!periodId) return;
    const res = await action.run(
      () => esgSend('POST', `/api/esg/periods/${periodId}/export/cbam?format=json`, buildGoodsPayload()),
      'EU CBAM transitional payload generated from latest calculation run.',
    );
    if (res) setCbamResult(res);
  };

  const downloadCbamXml = async () => {
    if (!periodId) return;
    const file = await action.run(
      () => esgPostText(`/api/esg/periods/${periodId}/export/cbam?format=xml`, buildGoodsPayload()),
      'EU CBAM XML downloaded.',
    );
    if (!file) return;
    const url = URL.createObjectURL(new Blob([file.text], { type: 'application/xml' }));
    const a = Object.assign(document.createElement('a'), {
      href: url,
      download: `eu-cbam-${periodName[periodId] || periodId}.xml`,
    });
    a.click();
    URL.revokeObjectURL(url);
  };

  const runEudrCheck = async (e) => {
    e.preventDefault();
    if (!periodId) return;
    let parsed;
    try {
      parsed = JSON.parse(eudrGeoJson);
    } catch {
      await action.run(() => Promise.reject(new Error('Invalid GeoJSON polygon syntax. Provide valid JSON.')));
      return;
    }
    const res = await action.run(
      () => esgSend('POST', `/api/esg/periods/${periodId}/eudr-tnfd-check`, {
        polygon_geojson: parsed,
        cutoff_date: eudrCutoff,
      }),
      'EUDR / TNFD screening completed.',
    );
    if (res) setEudrResult(res);
  };

  return (
    <div className="space-y-6">
      <Notice error={action.error} message={action.message} />

      <Panel
        title="EU CBAM Transitional Registry export (Reg. (EU) 2023/1773)"
        description="Compute specific embedded direct (Scope 1) and indirect (Scope 2 electricity) emissions per Combined Nomenclature (CN) good from the period's latest calculation run."
        actions={
          periods?.length ? (
            <div className="w-full sm:w-56">
              <Select
                label="Reporting period"
                value={periodId}
                onChange={(e) => setPeriodId(e.target.value)}
                options={periods.map((p) => [p.id, `${p.name} (${p.status})`])}
              />
            </div>
          ) : null
        }
      >
        {!periods?.length || !facilities?.length ? (
          <p className="text-sm text-fg-secondary">Create at least one reporting period and facility first.</p>
        ) : (
          <div className="space-y-4">
            <div className="space-y-3">
              {cbamGoods.map((row, idx) => (
                <div key={idx} className="grid gap-3 rounded-xl border border-border-subtle bg-bg-canvas p-3 sm:grid-cols-2 lg:grid-cols-5">
                  <Input label="CN code" value={row.cn_code} onChange={(e) => updateCbamRow(idx, 'cn_code', e.target.value)} placeholder="7208" />
                  <Input label="Good description" value={row.good_name} onChange={(e) => updateCbamRow(idx, 'good_name', e.target.value)} placeholder="Hot-rolled flat steel" />
                  <Select
                    label="Installation (facility)"
                    value={row.facility_id || facilities[0]?.id}
                    onChange={(e) => updateCbamRow(idx, 'facility_id', e.target.value)}
                    options={facilities.map((f) => [f.id, f.name])}
                  />
                  <Input label="Produced tonnes" type="number" step="any" min="0.0001" value={row.produced_tonnes} onChange={(e) => updateCbamRow(idx, 'produced_tonnes', e.target.value)} />
                  <div className="flex items-end">
                    <Button variant="secondary" size="sm" disabled={cbamGoods.length <= 1} onClick={() => removeCbamRow(idx)}>
                      Remove row
                    </Button>
                  </div>
                </div>
              ))}
            </div>

            <div className="flex flex-wrap gap-3">
              <Button variant="secondary" onClick={addCbamRow}>Add CN good row</Button>
              <Button onClick={runCbamPreview} disabled={action.busy}>Preview CBAM JSON</Button>
              <Button variant="secondary" onClick={downloadCbamXml} disabled={action.busy}>Download CBAM XML</Button>
            </div>

            {cbamResult && (
              <div className="space-y-3 rounded-xl border border-border-subtle bg-bg-canvas p-4">
                <div className="flex flex-wrap items-center gap-2 text-sm">
                  <span className="font-semibold text-fg-primary">CBAM status:</span>
                  <StatusBadge status={cbamResult.status === 'VALIDATED_FOR_SUBMISSION' ? 'APPROVED' : 'REJECTED'} />
                  <span className="font-mono text-xs text-fg-secondary">{cbamResult.status} · Schema {cbamResult.schema}</span>
                </div>
                {Array.isArray(cbamResult.blockers) && cbamResult.blockers.length > 0 && (
                  <ul className="list-disc pl-5 text-xs text-red-700 dark:text-red-300">
                    {cbamResult.blockers.map((b, i) => <li key={i}>{b}</li>)}
                  </ul>
                )}
                {Array.isArray(cbamResult.imported_goods) && cbamResult.imported_goods.length > 0 && (
                  <Table
                    caption="EU CBAM embedded emissions per CN good"
                    rowKey="_rowKey"
                    rows={cbamResult.imported_goods.map((item, i) => ({ ...item, _rowKey: `${item.cn_code}-${i}` }))}
                    columns={[
                      { key: 'cn_code', label: 'CN code' },
                      { key: 'good_name', label: 'Good' },
                      { key: 'installation', label: 'Installation', render: (r) => r.installation?.name || facilityName[r.installation?.facility_id] },
                      { key: 'quantity_tonnes', label: 'Produced (t)' },
                      { key: 'specific_embedded_direct_tco2e_per_t', label: 'SEE direct (tCO₂e/t)' },
                      { key: 'specific_embedded_indirect_tco2e_per_t', label: 'SEE indirect (tCO₂e/t)' },
                      { key: 'specific_embedded_total_tco2e_per_t', label: 'SEE total (tCO₂e/t)' },
                    ]}
                  />
                )}
              </div>
            )}
          </div>
        )}
      </Panel>

      <Panel
        title="EUDR & TNFD parcel screening (EU 2023/1115)"
        description="Screen supplier or facility GeoJSON polygons against the 2020-12-31 deforestation cutoff and TNFD LEAP nature-risk flags."
      >
        {!periods?.length ? (
          <p className="text-sm text-fg-secondary">Create a reporting period first.</p>
        ) : (
          <form onSubmit={runEudrCheck} className="space-y-4" aria-label="EUDR and TNFD parcel check">
            <div className="grid gap-3 sm:grid-cols-2">
              <Select label="Reporting period" value={periodId} onChange={(e) => setPeriodId(e.target.value)} options={periods.map((p) => [p.id, p.name])} />
              <Input label="EUDR cutoff date" type="date" value={eudrCutoff} onChange={(e) => setEudrCutoff(e.target.value)} required />
            </div>
            <div className="flex flex-col gap-1">
              <label htmlFor="eudr-geojson-input" className="font-mono text-[11px] uppercase tracking-wider text-fg-secondary">
                Parcel GeoJSON Polygon
              </label>
              <textarea
                id="eudr-geojson-input"
                rows={5}
                value={eudrGeoJson}
                onChange={(e) => setEudrGeoJson(e.target.value)}
                className="w-full rounded-lg border border-border-subtle bg-bg-canvas p-3 font-mono text-xs text-fg-primary focus:outline-none focus-visible:ring-2 focus-visible:ring-accent"
              />
            </div>
            <Button type="submit" disabled={action.busy}>Run EUDR / TNFD screening</Button>

            {eudrResult && (
              <div className="rounded-xl border border-border-subtle bg-bg-canvas p-4 space-y-2 text-xs">
                <div className="flex flex-wrap items-center gap-2 text-sm">
                  <span className="font-semibold text-fg-primary">Screening verdict:</span>
                  <StatusBadge status={eudrResult.eudr_compliant === true ? 'APPROVED' : eudrResult.eudr_compliant === false ? 'REJECTED' : 'IN_REVIEW'} />
                  <span className="font-mono text-xs text-fg-secondary">
                    {eudrResult.status || (eudrResult.eudr_compliant ? 'EUDR_SCREEN_PASS' : 'REVIEW_REQUIRED')}
                  </span>
                </div>
                <pre className="max-h-60 overflow-auto rounded-lg border border-border-subtle bg-bg-surface p-3 font-mono text-[11px] text-fg-primary">
                  {JSON.stringify(eudrResult, null, 2)}
                </pre>
              </div>
            )}
          </form>
        )}
      </Panel>
    </div>
  );
}
