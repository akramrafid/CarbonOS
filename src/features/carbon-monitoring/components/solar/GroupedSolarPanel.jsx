import React, { useState } from 'react';
import {
  AlertTriangle,
  CheckCircle2,
  Factory,
  ShieldAlert,
  Sun,
  Zap
} from '@/components/ui/icons';
import { Card } from '../../../../components/ui/Card';
import {
  DataProvenanceBadge,
  IllustrativeDataWatermark
} from '../../../../components/ui/DataProvenanceBadge';

const SAMPLE_CPAS = [
  {
    cpaCode: 'CPA-GAZ-01',
    factory: 'Alpha Knitwear Ltd. (Gazipur)',
    kwp: 500,
    meterClass: 'IEC 62053-22 0.5S',
    calValid: true,
    noIrec: true,
    noBuyerScope3: true,
    priorProof: true,
    cleanMwh: 612.4,
    flaggedMwh: 4.2,
    riskTier: 'MEDIUM_RISK',
    status: 'INCLUDED'
  },
  {
    cpaCode: 'CPA-SAV-02',
    factory: 'Beta Denim Mills (Savar)',
    kwp: 1200,
    meterClass: 'IEC 62053-22 0.5S',
    calValid: true,
    noIrec: false,
    noBuyerScope3: false,
    priorProof: true,
    cleanMwh: 0,
    flaggedMwh: 1480.0,
    riskTier: 'HIGH_RISK',
    status: 'EXCLUDED'
  },
  {
    cpaCode: 'CPA-NAR-03',
    factory: 'Delta Spinning Unit 2 (Narayanganj)',
    kwp: 320,
    meterClass: 'IEC 62053-22 0.5S',
    calValid: true,
    noIrec: true,
    noBuyerScope3: true,
    priorProof: true,
    cleanMwh: 388.6,
    flaggedMwh: 0,
    riskTier: 'LOW_RISK',
    status: 'INCLUDED'
  }
];

export function GroupedSolarPanel({ isBn = false }) {
  const [efCmInput, setEfCmInput] = useState('0.625');
  const [cleanMwhInput, setCleanMwhInput] = useState('1001.0');
  const [peInput, setPeInput] = useState('0.0');

  const efCm = Number(efCmInput);
  const mwh = Number(cleanMwhInput);
  const pe = Number(peInput);
  const validInputs = Number.isFinite(efCm) && efCm > 0 && Number.isFinite(mwh) && mwh >= 0 && Number.isFinite(pe) && pe >= 0;
  const draftEr = validInputs ? Math.max(0, Number((mwh * efCm - pe).toFixed(3))) : null;

  return (
    <div className="space-y-5">
      <IllustrativeDataWatermark
        status="MOCK"
        title={
          isBn
            ? 'গ্রুপড ফ্যাক্টরি সোলার ডিএমআরভি — MOCK প্রিভিউ (AMS-I.D / Tool 07 CM)'
            : 'Grouped Factory Solar PoA — MOCK Roster (Backend /api/dmrv/v2/solar Active)'
        }
        description={
          isBn
            ? 'একাধিক আরএমজি ফ্যাক্টরির রুফটপ সোলার একটি PoA-র অধীনে এনে Tool 07 Combined Margin (CM) ফ্যাক্টর, I-REC/Scope 3 ডাবল-কাউন্টিং গার্ড এবং দৈনিক Merkle Root হ্যাশ অ্যাঙ্করিং প্রদর্শন করে।'
            : 'Aggregates multi-factory rooftop PV under UNFCCC AMS-I.D / ACM0002 with strict Tool 07 Combined Margin (CM) linkage, I-REC & buyer Scope 3 double-counting checks, 6-rule telemetry QA, and Merkle root anchoring.'
        }
        sourceNote="Grouped Solar Digital MRV Blueprint (Draft) · Revenue-Grade IEC 62053-22 Class 0.5S Meter Spec"
      />

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        {/* CPA Inclusion & VVB Risk Sampling Table */}
        <Card className="lg:col-span-8 rounded-2xl p-5 border border-border-subtle bg-bg-elevated space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2 pb-3 border-b border-border-subtle">
            <div className="flex items-center gap-2">
              <Factory className="w-4 h-4 text-emerald" aria-hidden="true" />
              <h2 className="text-sm font-bold text-fg-primary">
                {isBn ? 'ফ্যাক্টরি CPA ইনক্লুশন ও ডাবল-কাউন্টিং গার্ড' : 'Factory CPA Roster, Double-Counting & VVB Sampling Tiers'}
              </h2>
            </div>
            <DataProvenanceBadge status="MOCK" />
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-border-subtle text-[10px] uppercase tracking-wider text-fg-secondary">
                  <th className="pb-2.5 pr-2">CPA / Factory</th>
                  <th className="pb-2.5 pr-2">Capacity</th>
                  <th className="pb-2.5 pr-2">Double-Count Check</th>
                  <th className="pb-2.5 pr-2">Clean MWh</th>
                  <th className="pb-2.5 pr-2">VVB Tier</th>
                  <th className="pb-2.5">Status</th>
                </tr>
              </thead>
              <tbody>
                {SAMPLE_CPAS.map((row) => (
                  <tr key={row.cpaCode} className="border-b border-border-subtle/60">
                    <td className="py-3 pr-2">
                      <div className="font-mono font-bold text-fg-primary">{row.cpaCode}</div>
                      <div className="text-[11px] text-fg-secondary">{row.factory}</div>
                    </td>
                    <td className="py-3 pr-2 font-mono tabular-nums text-fg-primary">{row.kwp} kWp</td>
                    <td className="py-3 pr-2 text-[11px]">
                      {row.noIrec && row.noBuyerScope3 ? (
                        <span className="text-emerald font-mono font-semibold">No I-REC · No Scope 3 Claim</span>
                      ) : (
                        <span className="text-red-600 dark:text-red-400 font-mono font-semibold">Missing Scope 3 / I-REC Proof</span>
                      )}
                    </td>
                    <td className="py-3 pr-2 font-mono tabular-nums text-fg-primary">
                      {row.cleanMwh.toFixed(1)}
                      {row.flaggedMwh > 0 && (
                        <span className="block text-[10px] text-fg-muted">({row.flaggedMwh.toFixed(1)} excl.)</span>
                      )}
                    </td>
                    <td className="py-3 pr-2 font-mono text-[10px] text-fg-secondary">{row.riskTier}</td>
                    <td className="py-3">
                      {row.status === 'INCLUDED' ? (
                        <span className="inline-flex items-center gap-1 font-mono text-[10px] font-bold px-2 py-0.5 rounded-full bg-emerald/10 text-emerald border border-emerald/25">
                          <CheckCircle2 className="w-3 h-3" aria-hidden="true" />
                          INCLUDED
                        </span>
                      ) : (
                        <span className="inline-flex items-center gap-1 font-mono text-[10px] font-bold px-2 py-0.5 rounded-full bg-red-500/10 text-red-600 dark:text-red-400 border border-red-500/30">
                          <ShieldAlert className="w-3 h-3" aria-hidden="true" />
                          EXCLUDED
                        </span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>

        {/* Tool 07 Combined Margin Deterministic Calculator */}
        <Card className="lg:col-span-4 rounded-2xl p-5 border border-border-subtle bg-bg-elevated space-y-4">
          <div className="flex items-center gap-2 pb-3 border-b border-border-subtle">
            <Sun className="w-4 h-4 text-emerald" aria-hidden="true" />
            <h2 className="text-sm font-bold text-fg-primary">
              Tool 07 Combined Margin (CM) Formula
            </h2>
          </div>

          <div className="space-y-3 text-xs">
            <label className="block space-y-1">
              <span className="font-semibold text-fg-secondary">Clean Included Generation (MWh)</span>
              <input
                type="number"
                step="10"
                value={cleanMwhInput}
                onChange={(e) => setCleanMwhInput(e.target.value)}
                className="w-full h-10 px-3 rounded-xl border border-border-subtle bg-bg-surface text-fg-primary font-mono tabular-nums"
              />
            </label>
            <label className="block space-y-1">
              <span className="font-semibold text-fg-secondary">BD Grid EF_CM (tCO₂e/MWh · Tool 07)</span>
              <input
                type="number"
                step="0.005"
                value={efCmInput}
                onChange={(e) => setEfCmInput(e.target.value)}
                className="w-full h-10 px-3 rounded-xl border border-border-subtle bg-bg-surface text-fg-primary font-mono tabular-nums"
              />
            </label>
            <label className="block space-y-1">
              <span className="font-semibold text-fg-secondary">Project Emissions PE (tCO₂e)</span>
              <input
                type="number"
                step="0.5"
                value={peInput}
                onChange={(e) => setPeInput(e.target.value)}
                className="w-full h-10 px-3 rounded-xl border border-border-subtle bg-bg-surface text-fg-primary font-mono tabular-nums"
              />
            </label>
          </div>

          <div className="p-4 rounded-xl border border-emerald/25 bg-emerald/10 space-y-1">
            <span className="text-[11px] font-mono text-fg-secondary flex items-center gap-1.5">
              <Zap className="w-3.5 h-3.5 text-emerald" aria-hidden="true" />
              Draft Net Reductions (ER = EG × EF_CM − PE)
            </span>
            <span className="text-2xl font-bold font-mono tabular-nums text-emerald block">
              {draftEr !== null ? `${draftEr.toLocaleString()} tCO₂e` : 'Invalid inputs'}
            </span>
            <span className="text-[10px] font-mono text-fg-muted block">
              Pending VVB verification · Grid-average factor prohibited
            </span>
          </div>

          <div className="p-3 rounded-xl border border-amber-500/30 bg-amber-500/10 text-[11px] text-fg-secondary flex items-start gap-2">
            <AlertTriangle className="w-4 h-4 text-amber-600 dark:text-amber-400 shrink-0 mt-0.5" aria-hidden="true" />
            <span>
              <strong className="text-fg-primary">Additionality Warning:</strong> Prior consideration proof (board minutes/proposal dated before commissioning) is mandatory for Bangladesh rooftop solar.
            </span>
          </div>
        </Card>
      </div>
    </div>
  );
}

export default GroupedSolarPanel;
