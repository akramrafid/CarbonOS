import React, { useState } from 'react';
import {
  CheckCircle2,
  Flame,
  QrCode,
  ShieldAlert,
  Thermometer,
  Truck
} from '@/components/ui/icons';
import { Card } from '../../../../components/ui/Card';
import {
  DataProvenanceBadge,
  IllustrativeDataWatermark
} from '../../../../components/ui/DataProvenanceBadge';
import { evaluateBiocharPermanenceGate } from '../../constants/projectProfiles';
import { ChtFarmerOnboardingCard } from '../biochar/ChtFarmerOnboardingCard';

const MOCK_BIOCHAR_BATCHES = [
  {
    batchSerial: 'BCH-CHT-2026-0001',
    feedstock: 'Bamboo offcuts & rice husk residue (non-LUC)',
    dryFeedstockKg: 1400,
    outputDryKg: 420,
    peakTempC: 540,
    residenceMin: 185,
    organicCarbonPct: 76.2,
    hCOrgRatio: 0.42,
    heavyMetalsPass: true,
    pahPass: true,
    applicationGps: '22.195°N, 92.218°E',
    applicationRateTHa: 4.2,
    recipientSigned: true
  },
  {
    batchSerial: 'BCH-CHT-2026-0002',
    feedstock: 'Mixed crop residue (Bandarban cluster)',
    dryFeedstockKg: 1100,
    outputDryKg: 350,
    peakTempC: 390,
    residenceMin: 95,
    organicCarbonPct: 62.0,
    hCOrgRatio: 0.78,
    heavyMetalsPass: true,
    pahPass: true,
    applicationGps: 'Pending Lab Clearance',
    applicationRateTHa: 0,
    recipientSigned: false
  }
];

export function BiocharModulePanel({ isBn = false }) {
  const [testRatio, setTestRatio] = useState('0.42');
  const [testMassKg, setTestMassKg] = useState('420');
  const [testCOrgPct, setTestCOrgPct] = useState('76.2');
  const [heavyMetalsPass, setHeavyMetalsPass] = useState(true);
  const [pahPass, setPahPass] = useState(true);

  const gate = evaluateBiocharPermanenceGate({
    hCOrgRatio: testRatio,
    heavyMetalsPass,
    pahPass
  });

  const massT = Number(testMassKg) / 1000;
  const cFrac = Number(testCOrgPct) / 100;
  const draftGrossTco2e =
    gate.eligible && Number.isFinite(massT) && Number.isFinite(cFrac) && massT > 0 && cFrac > 0
      ? Number((massT * cFrac * (44 / 12) * gate.permanenceFactor).toFixed(3))
      : 0;

  return (
    <div className="space-y-5">
      <IllustrativeDataWatermark
        status="MOCK"
        title={
          isBn
            ? 'বায়োচার ব্যাচ ট্রেসেবিলিটি — MOCK রেকর্ড (VM0044 / Puro.earth)'
            : 'Biochar Batch Traceability — MOCK Records (Awaiting Partner Pyrolysis Unit)'
        }
        description={
          isBn
            ? 'প্রতিটি ব্যাচের সিরিয়াল নম্বর দিয়ে feedstock থেকে pyrolysis তাপমাত্রা, ISO 17025 ল্যাব H/C_org <= 0.70 এবং জমিতে প্রয়োগ পর্যন্ত সম্পূর্ণ ট্রেসেবিলিটি প্রদর্শিত হচ্ছে।'
            : 'Demonstrates serial-tracked traceability from sustainable biomass residue through kiln pyrolysis telemetry, ISO 17025 H/C_org permanence gating, and GPS-verified soil application with recipient consent.'
        }
        sourceNote="Verra VM0044 / Puro.earth Biochar & Boichitra CHT Pilot Data Dictionary (Mock Batch Records)"
      />

      {/* Boichitra CHT Bilingual Farmer Onboarding & Land Category A/B/C Screening */}
      <ChtFarmerOnboardingCard defaultBn={isBn} />

      {/* 4-Stage Traceability Chain */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-3">
        {[
          { step: '1. Feedstock', icon: Truck, detail: 'Weighbridge dry mass, moisture %, GPS origin, waste/residue non-LUC proof' },
          { step: '2. Pyrolysis', icon: Thermometer, detail: 'Batch serial ID, thermocouple log, residence time, syngas flare, fuel/kWh' },
          { step: '3. Lab QA Gate', icon: Flame, detail: 'C_org %, H/C_org <= 0.70 permanence check, ash, pH, heavy metals, PAH' },
          { step: '4. Soil Application', icon: QrCode, detail: 'Farm GPS polygon, rate (t/ha), before/after photos, recipient consent' }
        ].map((item) => {
          const Icon = item.icon;
          return (
            <Card key={item.step} className="rounded-2xl p-4 border border-border-subtle bg-bg-elevated space-y-1.5">
              <div className="flex items-center gap-2">
                <Icon className="w-4 h-4 text-emerald shrink-0" aria-hidden="true" />
                <h3 className="text-xs font-bold text-fg-primary">{item.step}</h3>
              </div>
              <p className="text-[11px] text-fg-secondary leading-relaxed">{item.detail}</p>
            </Card>
          );
        })}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        {/* Batch Ledger Table */}
        <Card className="lg:col-span-7 rounded-2xl p-5 border border-border-subtle bg-bg-elevated space-y-4">
          <div className="flex items-center justify-between gap-2 pb-3 border-b border-border-subtle">
            <h2 className="text-sm font-bold text-fg-primary">
              {isBn ? 'সিরিয়াল-ভিত্তিক বায়োচার ব্যাচ লেজার' : 'Serial-Tracked Biochar Batch Ledger'}
            </h2>
            <DataProvenanceBadge status="MOCK" />
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-border-subtle text-[10px] uppercase tracking-wider text-fg-secondary">
                  <th className="pb-2.5 pr-2">Batch Serial</th>
                  <th className="pb-2.5 pr-2">Pyrolysis</th>
                  <th className="pb-2.5 pr-2">C_org / H/C_org</th>
                  <th className="pb-2.5 pr-2">Mass Out</th>
                  <th className="pb-2.5">Gate Status</th>
                </tr>
              </thead>
              <tbody>
                {MOCK_BIOCHAR_BATCHES.map((b) => {
                  const res = evaluateBiocharPermanenceGate({
                    hCOrgRatio: b.hCOrgRatio,
                    heavyMetalsPass: b.heavyMetalsPass,
                    pahPass: b.pahPass
                  });
                  return (
                    <tr key={b.batchSerial} className="border-b border-border-subtle/60">
                      <td className="py-3 pr-2">
                        <div className="font-mono font-bold text-fg-primary">{b.batchSerial}</div>
                        <div className="text-[10px] text-fg-secondary">{b.feedstock}</div>
                      </td>
                      <td className="py-3 pr-2 font-mono tabular-nums text-fg-secondary">
                        {b.peakTempC}°C · {b.residenceMin} min
                      </td>
                      <td className="py-3 pr-2 font-mono tabular-nums text-fg-primary">
                        {b.organicCarbonPct}% · <span className={b.hCOrgRatio <= 0.7 ? 'text-emerald font-bold' : 'text-red-500 font-bold'}>{b.hCOrgRatio.toFixed(2)}</span>
                      </td>
                      <td className="py-3 pr-2 font-mono tabular-nums text-fg-primary">
                        {b.outputDryKg} kg dry
                      </td>
                      <td className="py-3">
                        {res.eligible ? (
                          <span className="inline-flex items-center gap-1 font-mono text-[10px] font-bold px-2 py-0.5 rounded-full bg-emerald/10 text-emerald border border-emerald/25">
                            <CheckCircle2 className="w-3 h-3" aria-hidden="true" />
                            PASS (F={res.permanenceFactor})
                          </span>
                        ) : (
                          <span className="inline-flex items-center gap-1 font-mono text-[10px] font-bold px-2 py-0.5 rounded-full bg-red-500/10 text-red-600 dark:text-red-400 border border-red-500/30">
                            <ShieldAlert className="w-3 h-3" aria-hidden="true" />
                            BLOCKED (&gt;0.70)
                          </span>
                        )}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </Card>

        {/* Interactive Fail-Closed H/C_org Gate Tester */}
        <Card className="lg:col-span-5 rounded-2xl p-5 border border-border-subtle bg-bg-elevated space-y-4">
          <div className="flex items-center justify-between gap-2 pb-3 border-b border-border-subtle">
            <h2 className="text-sm font-bold text-fg-primary">
              Fail-Closed Permanence Gate (H/C_org &le; 0.70)
            </h2>
          </div>

          <div className="grid grid-cols-3 gap-2.5 text-xs">
            <label className="block space-y-1">
              <span className="font-semibold text-fg-secondary">H/C_org Ratio</span>
              <input
                type="number"
                step="0.02"
                value={testRatio}
                onChange={(e) => setTestRatio(e.target.value)}
                className="w-full h-10 px-2.5 rounded-xl border border-border-subtle bg-bg-surface text-fg-primary font-mono tabular-nums"
              />
            </label>
            <label className="block space-y-1">
              <span className="font-semibold text-fg-secondary">Dry Mass (kg)</span>
              <input
                type="number"
                step="10"
                value={testMassKg}
                onChange={(e) => setTestMassKg(e.target.value)}
                className="w-full h-10 px-2.5 rounded-xl border border-border-subtle bg-bg-surface text-fg-primary font-mono tabular-nums"
              />
            </label>
            <label className="block space-y-1">
              <span className="font-semibold text-fg-secondary">Org C (%)</span>
              <input
                type="number"
                step="0.5"
                value={testCOrgPct}
                onChange={(e) => setTestCOrgPct(e.target.value)}
                className="w-full h-10 px-2.5 rounded-xl border border-border-subtle bg-bg-surface text-fg-primary font-mono tabular-nums"
              />
            </label>
          </div>

          <div className="flex flex-wrap gap-4 text-xs">
            <label className="flex items-center gap-2 cursor-pointer">
              <input
                type="checkbox"
                checked={heavyMetalsPass}
                onChange={(e) => setHeavyMetalsPass(e.target.checked)}
              />
              <span className="text-fg-secondary">IBI/EBC Heavy Metals Pass</span>
            </label>
            <label className="flex items-center gap-2 cursor-pointer">
              <input
                type="checkbox"
                checked={pahPass}
                onChange={(e) => setPahPass(e.target.checked)}
              />
              <span className="text-fg-secondary">PAH Limit Pass</span>
            </label>
          </div>

          <div className={`p-3.5 rounded-xl border text-xs space-y-1.5 ${
            gate.eligible
              ? 'border-emerald/30 bg-emerald/10'
              : 'border-red-500/30 bg-red-500/10'
          }`}>
            <div className="flex items-center justify-between font-mono font-bold">
              <span className={gate.eligible ? 'text-emerald' : 'text-red-600 dark:text-red-400'}>
                {gate.status}
              </span>
              <span className="tabular-nums text-fg-primary">
                Draft Gross: {draftGrossTco2e} tCO₂e
              </span>
            </div>
            <p className="text-fg-secondary leading-relaxed">{gate.reason}</p>
            <p className="text-[10px] font-mono text-fg-muted">
              Note: Project emissions (fuel, electricity, transport) &amp; leakage deduct before net issuance.
            </p>
          </div>
        </Card>
      </div>
    </div>
  );
}

export default BiocharModulePanel;
