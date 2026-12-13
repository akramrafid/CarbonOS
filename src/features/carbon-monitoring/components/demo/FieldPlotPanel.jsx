import React, { useEffect, useState } from 'react';
import {
  AlertCircle,
  CheckCircle2,
  ClipboardList,
  MapPin,
  Plus,
  WifiOff
} from '@/components/ui/icons';
import { Card } from '../../../../components/ui/Card';
import { Button } from '../../../../components/ui/Button';
import {
  DataProvenanceBadge,
  IllustrativeDataWatermark
} from '../../../../components/ui/DataProvenanceBadge';
import { PROJECT_PROFILES } from '../../constants/projectProfiles';
import { fieldCaptureQueue } from '../../../../lib/offlineSyncQueue';

const INITIAL_MOCK_PLOTS = [
  {
    plotId: 'PSP-SBD-01',
    stratum: 'Sundarbans Dense Sundri',
    species: 'Heritiera fomes (Sundri)',
    dbhCm: 28.4,
    heightM: 14.2,
    liveStatus: 'LIVE',
    gpsAccuracyM: 1.8,
    qaReMeasured: true,
    qaFlag: 'PASS'
  },
  {
    plotId: 'PSP-SBD-02',
    stratum: 'Sundarbans Gewa Fringe',
    species: 'Excoecaria agallocha (Gewa)',
    dbhCm: 19.6,
    heightM: 10.8,
    liveStatus: 'LIVE',
    gpsAccuracyM: 2.4,
    qaReMeasured: false,
    qaFlag: 'PASS'
  },
  {
    plotId: 'PSP-CHT-03',
    stratum: 'CHT Upland ARR Stratum A',
    species: 'Tectona grandis (Teak)',
    dbhCm: 14.1,
    heightM: 9.5,
    liveStatus: 'STANDING_DEAD',
    gpsAccuracyM: 4.9,
    qaReMeasured: false,
    qaFlag: 'GPS_ACCURACY_GT_3M'
  }
];

const ALLOWED_SPECIES = [
  'Heritiera fomes (Sundri)',
  'Excoecaria agallocha (Gewa)',
  'Sonneratia apetala (Keora)',
  'Avicennia officinalis (Baen)',
  'Tectona grandis (Teak)',
  'Acacia auriculiformis (Akashmoni)',
  'Dipterocarpus turbinatus (Garjan)'
];

export function FieldPlotPanel({ isBn = false, projectType = 'MANGROVE' }) {
  const [plots, setPlots] = useState(INITIAL_MOCK_PLOTS);
  const [form, setForm] = useState({
    plotId: 'PSP-DEMO-04',
    species: ALLOWED_SPECIES[0],
    dbhCm: '22.5',
    heightM: '12.0',
    liveStatus: 'LIVE',
    gpsAccuracyM: '2.1',
    qaReMeasured: false
  });
  const [validationError, setValidationError] = useState('');
  const [offlineStats, setOfflineStats] = useState({ pending: 0, lastHash: '' });

  useEffect(() => {
    fieldCaptureQueue.getStats({ domain: 'FORESTRY_PLOT' })
      .then((s) => setOfflineStats((prev) => ({ ...prev, pending: s.pending })))
      .catch(() => {});
  }, []);

  const profile = PROJECT_PROFILES[projectType] || PROJECT_PROFILES.MANGROVE;
  const qaAuditPct = plots.length > 0
    ? Math.round((plots.filter((p) => p.qaReMeasured).length / plots.length) * 100)
    : 0;

  const handleAddMockPlot = (e) => {
    e.preventDefault();
    const dbh = Number(form.dbhCm);
    const height = Number(form.heightM);
    const gpsAcc = Number(form.gpsAccuracyM);

    if (!Number.isFinite(dbh) || dbh < 2 || dbh > 250) {
      setValidationError('DBH (1.3 m) must be between 2 cm and 250 cm per field QA validation rules.');
      return;
    }
    if (!Number.isFinite(height) || height < 1 || height > 65) {
      setValidationError('Tree height must be between 1 m and 65 m.');
      return;
    }
    if (!Number.isFinite(gpsAcc) || gpsAcc <= 0) {
      setValidationError('GPS accuracy (m) must be a positive number.');
      return;
    }
    setValidationError('');
    const qaFlag = gpsAcc > 3.0 ? 'GPS_ACCURACY_GT_3M' : 'PASS';
    const newRow = {
      plotId: form.plotId.trim() || `PSP-DEMO-0${plots.length + 1}`,
      stratum: profile.defaultStratum,
      species: form.species,
      dbhCm: dbh,
      heightM: height,
      liveStatus: form.liveStatus,
      gpsAccuracyM: gpsAcc,
      qaReMeasured: form.qaReMeasured,
      qaFlag
    };
    setPlots((prev) => [newRow, ...prev]);
    fieldCaptureQueue.enqueue({
      domain: 'FORESTRY_PLOT',
      endpoint: '/api/dmrv/v2/forestry/plots',
      payload: newRow,
    }).then(async (res) => {
      const s = await fieldCaptureQueue.getStats({ domain: 'FORESTRY_PLOT' });
      setOfflineStats({ pending: s.pending, lastHash: res.record.payload_sha256 });
    }).catch(() => {});
  };

  return (
    <div className="space-y-5">
      <IllustrativeDataWatermark
        status="MOCK"
        title={
          isBn
            ? 'ফিল্ড প্লট অ্যাপ প্রোটোটাইপ — MOCK ডেটা'
            : 'Offline Field Plot Inventory — MOCK Prototype (Awaiting Pilot Plot Data)'
        }
        description={
          isBn
            ? 'এই ফর্মটি KoboToolbox/ODK বা অফলাইন ফিল্ড অ্যাপের ভ্যালিডেশন নিয়ম (DBH রেঞ্জ, GPS <= ৩ মি, ৫-১০% স্বাধীন পুনঃপরিমাপ) প্রদর্শন করে।'
            : 'Demonstrates nested circular plot data capture (DBH at 1.3 m, laser hypsometer height, live/dead status, GPS <= 3 m, 4 cardinal + canopy photos) with automated QA flags. Pilot field inventory will replace mock entries.'
        }
        sourceNote="Forest Dept MRV Plot Design (90% confidence, +/-10% precision target; 5-10% independent QA re-measurement)"
      />

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        <Card className="lg:col-span-5 rounded-2xl p-5 border border-border-subtle bg-bg-elevated space-y-4">
          <div className="flex items-center justify-between gap-2 pb-3 border-b border-border-subtle">
            <div className="flex items-center gap-2">
              <WifiOff className="w-4 h-4 text-emerald" aria-hidden="true" />
              <h2 className="text-sm font-bold text-fg-primary">
                {isBn ? 'অফলাইন প্লট ফর্ম ভ্যালিডেটর' : 'Offline Field Entry & QA Rules'}
              </h2>
            </div>
            <DataProvenanceBadge status="MOCK" />
          </div>

          <form onSubmit={handleAddMockPlot} className="space-y-3 text-xs">
            <div className="grid grid-cols-2 gap-3">
              <label className="block space-y-1">
                <span className="font-semibold text-fg-secondary">Plot ID</span>
                <input
                  type="text"
                  value={form.plotId}
                  onChange={(e) => setForm({ ...form, plotId: e.target.value })}
                  className="w-full h-10 px-3 rounded-xl border border-border-subtle bg-bg-surface text-fg-primary font-mono"
                />
              </label>
              <label className="block space-y-1">
                <span className="font-semibold text-fg-secondary">Live / Dead</span>
                <select
                  value={form.liveStatus}
                  onChange={(e) => setForm({ ...form, liveStatus: e.target.value })}
                  className="w-full h-10 px-3 rounded-xl border border-border-subtle bg-bg-surface text-fg-primary font-mono"
                >
                  <option value="LIVE">LIVE</option>
                  <option value="STANDING_DEAD">STANDING_DEAD</option>
                  <option value="LYING_DEAD">LYING_DEAD</option>
                </select>
              </label>
            </div>

            <label className="block space-y-1">
              <span className="font-semibold text-fg-secondary">Species (Approved List)</span>
              <select
                value={form.species}
                onChange={(e) => setForm({ ...form, species: e.target.value })}
                className="w-full h-10 px-3 rounded-xl border border-border-subtle bg-bg-surface text-fg-primary"
              >
                {ALLOWED_SPECIES.map((sp) => (
                  <option key={sp} value={sp}>{sp}</option>
                ))}
              </select>
            </label>

            <div className="grid grid-cols-3 gap-2.5">
              <label className="block space-y-1">
                <span className="font-semibold text-fg-secondary">DBH (cm)</span>
                <input
                  type="number"
                  step="0.1"
                  value={form.dbhCm}
                  onChange={(e) => setForm({ ...form, dbhCm: e.target.value })}
                  className="w-full h-10 px-2.5 rounded-xl border border-border-subtle bg-bg-surface text-fg-primary font-mono tabular-nums"
                />
              </label>
              <label className="block space-y-1">
                <span className="font-semibold text-fg-secondary">Height (m)</span>
                <input
                  type="number"
                  step="0.1"
                  value={form.heightM}
                  onChange={(e) => setForm({ ...form, heightM: e.target.value })}
                  className="w-full h-10 px-2.5 rounded-xl border border-border-subtle bg-bg-surface text-fg-primary font-mono tabular-nums"
                />
              </label>
              <label className="block space-y-1">
                <span className="font-semibold text-fg-secondary">GPS (+/- m)</span>
                <input
                  type="number"
                  step="0.1"
                  value={form.gpsAccuracyM}
                  onChange={(e) => setForm({ ...form, gpsAccuracyM: e.target.value })}
                  className="w-full h-10 px-2.5 rounded-xl border border-border-subtle bg-bg-surface text-fg-primary font-mono tabular-nums"
                />
              </label>
            </div>

            <label className="flex items-center gap-2 pt-1 cursor-pointer">
              <input
                type="checkbox"
                checked={form.qaReMeasured}
                onChange={(e) => setForm({ ...form, qaReMeasured: e.target.checked })}
                className="rounded border-border-subtle"
              />
              <span className="text-fg-secondary">
                Independent QA team re-measurement (5-10% audit sample)
              </span>
            </label>

            {validationError && (
              <div className="p-2.5 rounded-xl border border-red-500/30 bg-red-500/10 text-red-600 dark:text-red-400 flex items-center gap-2">
                <AlertCircle className="w-4 h-4 shrink-0" aria-hidden="true" />
                <span>{validationError}</span>
              </div>
            )}

            <Button type="submit" variant="primary" size="sm" leftIcon={<Plus className="w-3.5 h-3.5" />}>
              Test QA Validation &amp; Add Mock Record
            </Button>
          </form>

          <p className="text-[11px] text-fg-secondary border-t border-border-subtle pt-3">
            <strong className="text-fg-primary">Profile field rules ({profile.shortLabel}):</strong>{' '}
            {profile.fieldSpecifics}
          </p>
        </Card>

        <Card className="lg:col-span-7 rounded-2xl p-5 border border-border-subtle bg-bg-elevated space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2 pb-3 border-b border-border-subtle">
            <div className="flex items-center gap-2">
              <ClipboardList className="w-4 h-4 text-emerald" aria-hidden="true" />
              <h2 className="text-sm font-bold text-fg-primary">
                {isBn ? 'প্লট রেজিস্টার ও QA ফ্ল্যাগ' : 'Permanent Sample Plot Register & QA Flags'}
              </h2>
            </div>
            <div className="flex items-center gap-2 text-[11px] font-mono">
              <span className="px-2 py-0.5 rounded-lg border border-border-subtle bg-bg-surface text-fg-secondary tabular-nums">
                QA Re-Measured: {qaAuditPct}% · Offline Queued: {offlineStats.pending}
                {offlineStats.lastHash ? ` (${offlineStats.lastHash.slice(0, 8)}…)` : ''}
              </span>
              <DataProvenanceBadge status="MOCK" />
            </div>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-border-subtle text-[10px] uppercase tracking-wider text-fg-secondary">
                  <th className="pb-2.5 pr-3">Plot ID</th>
                  <th className="pb-2.5 pr-3">Species</th>
                  <th className="pb-2.5 pr-3">DBH / Height</th>
                  <th className="pb-2.5 pr-3">GPS Acc.</th>
                  <th className="pb-2.5">QA Status</th>
                </tr>
              </thead>
              <tbody>
                {plots.map((row, idx) => (
                  <tr key={`${row.plotId}-${idx}`} className="border-b border-border-subtle/60">
                    <td className="py-2.5 pr-3 font-mono font-bold text-fg-primary">{row.plotId}</td>
                    <td className="py-2.5 pr-3 text-fg-secondary">{row.species}</td>
                    <td className="py-2.5 pr-3 font-mono tabular-nums text-fg-primary">
                      {row.dbhCm} cm · {row.heightM} m
                    </td>
                    <td className="py-2.5 pr-3 font-mono tabular-nums text-fg-secondary">
                      <span className="inline-flex items-center gap-1">
                        <MapPin className="w-3 h-3 text-emerald" aria-hidden="true" />
                        +/-{row.gpsAccuracyM} m
                      </span>
                    </td>
                    <td className="py-2.5">
                      {row.qaFlag === 'PASS' ? (
                        <span className="inline-flex items-center gap-1 font-mono text-[10px] font-bold px-2 py-0.5 rounded-full bg-emerald/10 text-emerald border border-emerald/25">
                          <CheckCircle2 className="w-3 h-3" aria-hidden="true" />
                          PASS
                        </span>
                      ) : (
                        <span className="inline-flex items-center gap-1 font-mono text-[10px] font-bold px-2 py-0.5 rounded-full bg-amber-500/10 text-amber-600 dark:text-amber-400 border border-amber-500/30">
                          <AlertCircle className="w-3 h-3" aria-hidden="true" />
                          GPS &gt; 3m FLAG
                        </span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      </div>
    </div>
  );
}

export default FieldPlotPanel;
