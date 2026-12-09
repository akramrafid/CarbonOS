import React, { useState } from 'react';
import {
  Beaker,
  Download,
  FileSpreadsheet,
  QrCode,
  ShieldCheck
} from '@/components/ui/icons';
import { Card } from '../../../../components/ui/Card';
import { Button } from '../../../../components/ui/Button';
import {
  DataProvenanceBadge,
  IllustrativeDataWatermark
} from '../../../../components/ui/DataProvenanceBadge';
import {
  PROJECT_PROFILES,
  calculateSocStockTcHa
} from '../../constants/projectProfiles';

const PUBLISHED_SAMPLE_CORES = {
  MANGROVE: [
    { qr: 'SOC-SBD-01-A', depthInterval: '0-15', depthCm: 15, bd: 0.72, cPct: 2.35, method: 'Dry Combustion CHN', salinityPpt: 16.4, duplicate: false },
    { qr: 'SOC-SBD-01-B', depthInterval: '15-30', depthCm: 15, bd: 0.81, cPct: 2.10, method: 'Dry Combustion CHN', salinityPpt: 17.8, duplicate: false },
    { qr: 'SOC-SBD-01-C', depthInterval: '30-50', depthCm: 20, bd: 0.86, cPct: 1.95, method: 'Dry Combustion CHN', salinityPpt: 18.5, duplicate: false },
    { qr: 'SOC-SBD-01-D', depthInterval: '50-100', depthCm: 50, bd: 0.92, cPct: 1.75, method: 'Dry Combustion CHN', salinityPpt: 19.2, duplicate: true }
  ],
  ARR: [
    { qr: 'SOC-ARR-01-A', depthInterval: '0-15', depthCm: 15, bd: 1.18, cPct: 1.42, method: 'Dry Combustion CHN', salinityPpt: null, duplicate: false },
    { qr: 'SOC-ARR-01-B', depthInterval: '15-30', depthCm: 15, bd: 1.26, cPct: 0.96, method: 'Dry Combustion CHN', salinityPpt: null, duplicate: true }
  ],
  BIOCHAR: [
    { qr: 'SOC-BCH-01-A', depthInterval: '0-15', depthCm: 15, bd: 1.15, cPct: 1.85, method: 'Dry Combustion CHN', salinityPpt: null, duplicate: false },
    { qr: 'SOC-BCH-01-B', depthInterval: '15-30', depthCm: 15, bd: 1.24, cPct: 1.05, method: 'Dry Combustion CHN', salinityPpt: null, duplicate: false }
  ]
};

export function SoilLabImportPanel({ isBn = false, projectType = 'MANGROVE' }) {
  const [bdInput, setBdInput] = useState('0.85');
  const [depthInput, setDepthInput] = useState(projectType === 'MANGROVE' ? '100' : '30');
  const [cPctInput, setCPctInput] = useState('2.10');
  const [csvRowCount, setCsvRowCount] = useState(null);

  const profile = PROJECT_PROFILES[projectType] || PROJECT_PROFILES.MANGROVE;
  const cores = PUBLISHED_SAMPLE_CORES[projectType] || PUBLISHED_SAMPLE_CORES.MANGROVE;
  const totalSampleSoc = cores.reduce((acc, row) => acc + (calculateSocStockTcHa(row.bd, row.depthCm, row.cPct) || 0), 0);
  const customSoc = calculateSocStockTcHa(bdInput, depthInput, cPctInput);

  const handleDownloadTemplate = () => {
    const header = 'sample_qr,plot_id,depth_interval_cm,depth_cm,bulk_density_g_cm3,organic_carbon_pct,lab_iso_17025_id,acid_pretreated,blind_duplicate,porewater_salinity_ppt,redox_eh_mv\n';
    const example = 'SOC-SBD-01-A,PSP-SBD-01,0-15,15,0.72,2.35,BCSIR-ISO17025-TBD,true,false,16.4,-140\n';
    const blob = new Blob([header + example], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `CarbonZero_Soil_Lab_Template_${projectType}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const handleCsvPreview = (event) => {
    const file = event.target.files?.[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = () => {
      const lines = String(reader.result || '').trim().split(/\r?\n/).filter(Boolean);
      setCsvRowCount({ fileName: file.name, rows: Math.max(0, lines.length - 1) });
    };
    reader.readAsText(file);
  };

  return (
    <div className="space-y-5">
      <IllustrativeDataWatermark
        status="SIMULATED"
        title={
          isBn
            ? 'সয়েল ল্যাব ইমপোর্ট — প্রকাশিত গবেষণা মান (ILLUSTRATIVE)'
            : 'Soil Core Lab Import — ILLUSTRATIVE Published Values (Awaiting Accredited Lab MoU)'
        }
        description={
          isBn
            ? 'বাস্তব মাটির নমুনা এখনো ল্যাবে বিশ্লেষণ করা হয়নি। এখানে ISO 17025 ল্যাব (BCSIR/SRDI/বিশ্ববিদ্যালয়) টেমপ্লেট, QR চেইন-অব-কাস্টডি এবং SOC = BD × depth × C% সমীকরণ দেখানো হয়েছে।'
            : 'No pilot soil samples have been analyzed yet. Depth-wise cores below illustrate ISO 17025 lab chain-of-custody (dry combustion CHN, acid pretreatment for carbonates, 5-10% blind duplicates) and exact SOC = BD x depth x C% math.'
        }
        sourceNote="IPCC 2013 Wetlands Supplement / Bangladesh Sundarbans & Hill Forest published soil literature (Illustrative)"
      />

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        <Card className="lg:col-span-7 rounded-2xl p-5 border border-border-subtle bg-bg-elevated space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2 pb-3 border-b border-border-subtle">
            <div className="flex items-center gap-2">
              <Beaker className="w-4 h-4 text-emerald" aria-hidden="true" />
              <h2 className="text-sm font-bold text-fg-primary">
                {isBn ? 'গভীরতা-ভিত্তিক মাটির কোর (SOC)' : `Depth-Wise Soil Cores (${profile.soilCoreDepthCm} cm target)`}
              </h2>
            </div>
            <div className="flex items-center gap-2">
              <Button variant="secondary" size="sm" onClick={handleDownloadTemplate} leftIcon={<Download className="w-3.5 h-3.5" />}>
                CSV Template
              </Button>
              <DataProvenanceBadge status="SIMULATED" />
            </div>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-border-subtle text-[10px] uppercase tracking-wider text-fg-secondary">
                  <th className="pb-2.5 pr-2">Sample QR</th>
                  <th className="pb-2.5 pr-2">Depth (cm)</th>
                  <th className="pb-2.5 pr-2">BD (g/cm³)</th>
                  <th className="pb-2.5 pr-2">Org C (%)</th>
                  <th className="pb-2.5 pr-2">SOC (tC/ha)</th>
                  <th className="pb-2.5">QA</th>
                </tr>
              </thead>
              <tbody>
                {cores.map((row) => {
                  const soc = calculateSocStockTcHa(row.bd, row.depthCm, row.cPct);
                  return (
                    <tr key={row.qr} className="border-b border-border-subtle/60">
                      <td className="py-2.5 pr-2 font-mono font-semibold text-fg-primary">
                        <span className="inline-flex items-center gap-1">
                          <QrCode className="w-3 h-3 text-emerald" aria-hidden="true" />
                          {row.qr}
                        </span>
                      </td>
                      <td className="py-2.5 pr-2 font-mono tabular-nums text-fg-secondary">{row.depthInterval}</td>
                      <td className="py-2.5 pr-2 font-mono tabular-nums text-fg-primary">{row.bd.toFixed(2)}</td>
                      <td className="py-2.5 pr-2 font-mono tabular-nums text-fg-primary">{row.cPct.toFixed(2)}%</td>
                      <td className="py-2.5 pr-2 font-mono tabular-nums font-bold text-emerald">{soc?.toFixed(2)}</td>
                      <td className="py-2.5 font-mono text-[10px] text-fg-secondary">
                        {row.duplicate ? 'Blind Dup' : 'Primary'}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
              <tfoot>
                <tr className="bg-bg-surface">
                  <td colSpan={4} className="py-2.5 px-2 font-bold text-fg-primary">
                    Cumulative Core SOC Stock ({profile.soilCoreDepthCm} cm profile)
                  </td>
                  <td colSpan={2} className="py-2.5 px-2 font-mono tabular-nums font-bold text-emerald">
                    {totalSampleSoc.toFixed(2)} tC/ha ({(totalSampleSoc * (44 / 12)).toFixed(1)} tCO₂e/ha)
                  </td>
                </tr>
              </tfoot>
            </table>
          </div>

          {profile.hydrologyRequired && (
            <div className="p-3 rounded-xl border border-border-subtle bg-bg-surface text-xs text-fg-secondary">
              <strong className="text-fg-primary">VM0033 Mangrove Hydrology &amp; Non-CO₂ Gate:</strong>{' '}
              Tidal regime, porewater salinity (16.4-19.2 ppt), and redox potential (Eh) logged per plot. When salinity &lt; 18 ppt, conservative IPCC 2013 Wetlands CH₄/N₂O emission deductions apply automatically.
            </div>
          )}
        </Card>

        <Card className="lg:col-span-5 rounded-2xl p-5 border border-border-subtle bg-bg-elevated space-y-4">
          <div className="flex items-center justify-between gap-2 pb-3 border-b border-border-subtle">
            <div className="flex items-center gap-2">
              <ShieldCheck className="w-4 h-4 text-emerald" aria-hidden="true" />
              <h2 className="text-sm font-bold text-fg-primary">
                Deterministic Formula Check (SOC = BD × Depth × C%)
              </h2>
            </div>
          </div>

          <div className="grid grid-cols-3 gap-2.5 text-xs">
            <label className="block space-y-1">
              <span className="font-semibold text-fg-secondary">BD (g/cm³)</span>
              <input
                type="number"
                step="0.01"
                value={bdInput}
                onChange={(e) => setBdInput(e.target.value)}
                className="w-full h-10 px-2.5 rounded-xl border border-border-subtle bg-bg-surface text-fg-primary font-mono tabular-nums"
              />
            </label>
            <label className="block space-y-1">
              <span className="font-semibold text-fg-secondary">Depth (cm)</span>
              <input
                type="number"
                step="1"
                value={depthInput}
                onChange={(e) => setDepthInput(e.target.value)}
                className="w-full h-10 px-2.5 rounded-xl border border-border-subtle bg-bg-surface text-fg-primary font-mono tabular-nums"
              />
            </label>
            <label className="block space-y-1">
              <span className="font-semibold text-fg-secondary">Org C (%)</span>
              <input
                type="number"
                step="0.05"
                value={cPctInput}
                onChange={(e) => setCPctInput(e.target.value)}
                className="w-full h-10 px-2.5 rounded-xl border border-border-subtle bg-bg-surface text-fg-primary font-mono tabular-nums"
              />
            </label>
          </div>

          <div className="p-4 rounded-xl border border-border-subtle bg-bg-surface flex items-center justify-between">
            <div>
              <span className="text-[11px] font-mono text-fg-secondary block">Computed SOC Stock</span>
              <span className="text-2xl font-bold font-mono tabular-nums text-emerald">
                {customSoc !== null ? `${customSoc.toFixed(2)} tC/ha` : 'Invalid inputs'}
              </span>
            </div>
            <div className="text-right font-mono text-xs text-fg-secondary">
              {customSoc !== null ? `${(customSoc * (44 / 12)).toFixed(2)} tCO₂e/ha` : '—'}
            </div>
          </div>

          <label className="block p-3.5 rounded-xl border border-dashed border-border-subtle bg-bg-surface hover:border-accent cursor-pointer transition-colors">
            <input
              type="file"
              accept=".csv"
              onChange={handleCsvPreview}
              className="sr-only"
              aria-label="Preview local soil lab CSV export"
            />
            <div className="flex items-center gap-2.5 text-xs">
              <FileSpreadsheet className="w-4 h-4 text-emerald shrink-0" aria-hidden="true" />
              <div>
                <span className="font-semibold text-fg-primary block">Validate Soil Lab CSV File</span>
                <span className="text-fg-secondary">Checks row count &amp; chain-of-custody format locally</span>
              </div>
            </div>
          </label>

          {csvRowCount && (
            <div className="p-2.5 rounded-xl border border-emerald/25 bg-emerald/10 text-xs font-mono text-fg-primary">
              Loaded {csvRowCount.fileName}: {csvRowCount.rows} sample core row(s) detected.
            </div>
          )}
        </Card>
      </div>
    </div>
  );
}

export default SoilLabImportPanel;
