import React, { useEffect, useState } from 'react';
import {
  AlertTriangle,
  CheckCircle2,
  FileSignature,
  Globe,
  ShieldAlert,
  UserCheck
} from '@/components/ui/icons';
import { Card } from '../../../../components/ui/Card';
import { Button } from '../../../../components/ui/Button';
import { DataProvenanceBadge } from '../../../../components/ui/DataProvenanceBadge';
import { fieldCaptureQueue } from '../../../../lib/offlineSyncQueue';

export function ChtFarmerOnboardingCard({ defaultBn = false }) {
  const [langBn, setLangBn] = useState(defaultBn);
  const [farmerName, setFarmerName] = useState('Aung Kyaw Marma');
  const [district, setDistrict] = useState('Bandarban');
  const [landCategory, setLandCategory] = useState('CATEGORY_A');
  const [cropType, setCropType] = useState('paddy');
  const [coolingDays, setCoolingDays] = useState('5');
  const [checks, setChecks] = useState({
    headmanForm2: true,
    circleChiefAndCounsel: false,
    noDisputeForm4: true,
    noForestClearingForm5: true,
    noOtherProgram: true,
    twoWitnesses: true,
    noLandTransfer: true
  });

  const isCatC = landCategory === 'CATEGORY_C';
  const isCatB = landCategory === 'CATEGORY_B';
  const coolingOk = Number(coolingDays) >= 3;

  const blockers = [];
  if (isCatC) blockers.push(langBn ? 'ক্যাটাগরি C জমি নিষিদ্ধ (সংরক্ষিত বন / খাস / বিচারাধীন মামলা)' : 'Category C excluded land (reserved forest / unapproved khas / pending Land Commission case)');
  if (!checks.headmanForm2) blockers.push(langBn ? 'হেডম্যান সনদ (ফর্ম ২) অনুপস্থিত' : 'Missing Headman (Mouza) certificate (Form 2)');
  if (isCatB && !checks.circleChiefAndCounsel) blockers.push(langBn ? 'ক্যাটাগরি B: সার্কেল চিফ ও আইনজীবী/পরিষদ অনুমোদন আবশ্যক' : 'Category B customary land requires Circle Chief countersignature & Council/counsel confirmation');
  if (!checks.noDisputeForm4) blockers.push(langBn ? 'কোনো বিরোধ নেই ঘোষণা (ফর্ম ৪) অনুপস্থিত' : 'Missing Form 4 No-Dispute Declaration & dispute search');
  if (!checks.noForestClearingForm5) blockers.push(langBn ? 'বন উজাড় না করার ঘোষণা (ফর্ম ৫) অনুপস্থিত' : 'Missing Form 5 No-Forest-Clearing & residue baseline');
  if (!checks.noOtherProgram) blockers.push(langBn ? 'অন্য কার্বন প্রোগ্রামে নিবন্ধন নেই মর্মে নিশ্চয়তা নেই' : 'Missing no-double-counting programme declaration');
  if (!coolingOk) blockers.push(langBn ? 'FPIC বিবেচনার সময় কমপক্ষে ৩ দিন হতে হবে' : 'FPIC cooling-off period must be at least 3 days before signing');
  if (!checks.twoWitnesses) blockers.push(langBn ? 'দুজন স্বাধীন সাক্ষী আবশ্যক' : 'Two independent witnesses required');
  if (!checks.noLandTransfer) blockers.push(langBn ? 'জমি হস্তান্তর নয় ধারা বাধ্যতামূলক' : 'No Land Transfer clause is mandatory');

  const fileApproved = blockers.length === 0;
  const [queueInfo, setQueueInfo] = useState({ pending: 0, lastHash: '', deduplicated: false });

  useEffect(() => {
    fieldCaptureQueue.getStats({ domain: 'BIOCHAR_CHT' })
      .then((s) => setQueueInfo((prev) => ({ ...prev, pending: s.pending })))
      .catch(() => {});
  }, []);

  const handleQueueOffline = async () => {
    const res = await fieldCaptureQueue.enqueue({
      domain: 'BIOCHAR_CHT',
      endpoint: '/api/dmrv/v2/biochar/farmers',
      payload: {
        farmer_name: farmerName,
        district,
        land_category: landCategory,
        crop_type: cropType,
        cooling_days: Number(coolingDays),
        checks,
        file_approved: fileApproved,
      },
    });
    const stats = await fieldCaptureQueue.getStats({ domain: 'BIOCHAR_CHT' });
    setQueueInfo({ pending: stats.pending, lastHash: res.record.payload_sha256, deduplicated: res.deduplicated });
  };

  return (
    <Card className="rounded-2xl p-5 border border-border-subtle bg-bg-elevated space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2 pb-3 border-b border-border-subtle">
        <div className="flex items-center gap-2">
          <UserCheck className="w-4 h-4 text-emerald" aria-hidden="true" />
          <div>
            <h2 className="text-sm font-bold text-fg-primary">
              {langBn
                ? 'পার্বত্য চট্টগ্রাম (CHT) কৃষক অনবোর্ডিং, জমি যাচাই ও দ্বিভাষিক চুক্তি'
                : 'CHT Farmer Onboarding, Land Category A/B/C Screening & Bilingual Agreement'}
            </h2>
            <p className="text-[11px] text-fg-secondary">
              {langBn
                ? 'সুবর্ণ নিয়ম: ফাইল যাচাই অনুমোদিত না হওয়া পর্যন্ত কোনো চুক্তি বা অবশিষ্টাংশ গ্রহণ করা যাবে না।'
                : 'Golden Rule: No farmer agreement is signed and no residue counts toward credits until the CHT file passes CarbonZero file check.'}
            </p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => setLangBn((v) => !v)}
            className="inline-flex items-center gap-1.5 h-9 px-3 rounded-xl border border-border-subtle bg-bg-surface text-xs font-semibold text-fg-primary hover:bg-bg-elevated focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent"
          >
            <Globe className="w-3.5 h-3.5 text-emerald" aria-hidden="true" />
            <span>{langBn ? 'Switch to English' : 'বাংলায় দেখুন'}</span>
          </button>
          <DataProvenanceBadge status="MOCK" label="CHT SOP ENGINE" />
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 text-xs">
        {/* Left: Form 1-5 & Category Screening */}
        <div className="lg:col-span-6 space-y-3">
          <div className="grid grid-cols-2 gap-3">
            <label className="block space-y-1">
              <span className="font-semibold text-fg-secondary">{langBn ? 'কৃষকের নাম' : 'Farmer Full Name'}</span>
              <input
                type="text"
                value={farmerName}
                onChange={(e) => setFarmerName(e.target.value)}
                className="w-full h-10 px-3 rounded-xl border border-border-subtle bg-bg-surface text-fg-primary"
              />
            </label>
            <label className="block space-y-1">
              <span className="font-semibold text-fg-secondary">{langBn ? 'পার্বত্য জেলা' : 'CHT District'}</span>
              <select
                value={district}
                onChange={(e) => setDistrict(e.target.value)}
                className="w-full h-10 px-3 rounded-xl border border-border-subtle bg-bg-surface text-fg-primary"
              >
                <option value="Bandarban">Bandarban</option>
                <option value="Rangamati">Rangamati</option>
                <option value="Khagrachari">Khagrachari</option>
              </select>
            </label>
          </div>

          <div className="grid grid-cols-3 gap-2.5">
            <label className="block space-y-1">
              <span className="font-semibold text-fg-secondary">{langBn ? 'জমির শ্রেণি' : 'Land Category'}</span>
              <select
                value={landCategory}
                onChange={(e) => setLandCategory(e.target.value)}
                className="w-full h-10 px-2.5 rounded-xl border border-border-subtle bg-bg-surface text-fg-primary font-mono"
              >
                <option value="CATEGORY_A">A - Recorded</option>
                <option value="CATEGORY_B">B - Customary</option>
                <option value="CATEGORY_C">C - Excluded</option>
              </select>
            </label>
            <label className="block space-y-1">
              <span className="font-semibold text-fg-secondary">{langBn ? 'ফসলের অবশিষ্টাংশ' : 'Residue Crop'}</span>
              <select
                value={cropType}
                onChange={(e) => setCropType(e.target.value)}
                className="w-full h-10 px-2.5 rounded-xl border border-border-subtle bg-bg-surface text-fg-primary"
              >
                <option value="paddy">Paddy Straw</option>
                <option value="pineapple">Pineapple Leaf</option>
                <option value="bamboo">Bamboo Offcuts</option>
              </select>
            </label>
            <label className="block space-y-1">
              <span className="font-semibold text-fg-secondary">{langBn ? 'FPIC দিন (>= ৩)' : 'FPIC Days (>=3)'}</span>
              <input
                type="number"
                min="0"
                value={coolingDays}
                onChange={(e) => setCoolingDays(e.target.value)}
                className="w-full h-10 px-2.5 rounded-xl border border-border-subtle bg-bg-surface text-fg-primary font-mono tabular-nums"
              />
            </label>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 pt-1">
            {[
              ['headmanForm2', langBn ? 'হেডম্যান সনদ (ফর্ম ২)' : 'Headman Certificate (Form 2)'],
              ['circleChiefAndCounsel', langBn ? 'সার্কেল চিফ ও পরিষদ (ক্যাটাগরি B)' : 'Circle Chief + Counsel (Cat B)'],
              ['noDisputeForm4', langBn ? 'বিরোধহীন ঘোষণা (ফর্ম ৪)' : 'No-Dispute Declaration (Form 4)'],
              ['noForestClearingForm5', langBn ? 'বন উজাড় নয় (ফর্ম ৫)' : 'No Forest Clearing (Form 5)'],
              ['noOtherProgram', langBn ? 'অন্য কার্বন প্রোগ্রামে নেই' : 'No Other Carbon Programme'],
              ['twoWitnesses', langBn ? '২ জন স্বাধীন সাক্ষী' : '2 Independent Witnesses'],
              ['noLandTransfer', langBn ? 'জমি হস্তান্তর নয় ধারা' : 'No Land Transfer Clause']
            ].map(([key, label]) => (
              <label key={key} className="flex items-center gap-2 p-2 rounded-xl border border-border-subtle bg-bg-surface cursor-pointer">
                <input
                  type="checkbox"
                  checked={checks[key]}
                  onChange={(e) => setChecks((prev) => ({ ...prev, [key]: e.target.checked }))}
                />
                <span className="text-fg-secondary">{label}</span>
              </label>
            ))}
          </div>
        </div>

        {/* Right: File Check Verdict + Bilingual Annex A Agreement Preview */}
        <div className="lg:col-span-6 space-y-3">
          <div className={`p-3.5 rounded-xl border space-y-1.5 ${
            fileApproved
              ? 'border-emerald/30 bg-emerald/10'
              : isCatC
                ? 'border-red-500/30 bg-red-500/10'
                : 'border-amber-500/30 bg-amber-500/10'
          }`}>
            <div className="flex items-center justify-between font-mono font-bold">
              <span className={fileApproved ? 'text-emerald' : isCatC ? 'text-red-600 dark:text-red-400' : 'text-amber-600 dark:text-amber-400'}>
                {fileApproved
                  ? 'FILE CHECK: APPROVED (ELIGIBLE TO SIGN)'
                  : isCatC
                    ? 'REJECTED — CATEGORY C EXCLUDED LAND'
                    : 'BLOCKED — NEEDS CORRECTION'}
              </span>
              {fileApproved ? (
                <CheckCircle2 className="w-4 h-4 text-emerald shrink-0" aria-hidden="true" />
              ) : isCatC ? (
                <ShieldAlert className="w-4 h-4 text-red-600 dark:text-red-400 shrink-0" aria-hidden="true" />
              ) : (
                <AlertTriangle className="w-4 h-4 text-amber-600 dark:text-amber-400 shrink-0" aria-hidden="true" />
              )}
            </div>
            {isCatB && (
              <p className="text-[11px] font-mono text-amber-700 dark:text-amber-300">
                HIGH_RISK_CUSTOMARY_FLAG: Customary jum/para parcel flagged for VVB heightened scrutiny.
              </p>
            )}
            {blockers.length > 0 && (
              <ul className="list-disc pl-4 space-y-0.5 text-[11px] text-fg-secondary">
                {blockers.map((b) => <li key={b}>{b}</li>)}
              </ul>
            )}
          </div>

          <div className="p-4 rounded-xl border border-border-subtle bg-bg-surface space-y-2">
            <div className="flex items-center gap-2 text-fg-primary font-bold">
              <FileSignature className="w-4 h-4 text-emerald" aria-hidden="true" />
              <span>
                {langBn
                  ? 'পরিশিষ্ট-ক: কৃষক চুক্তি সারসংক্ষেপ (বাংলা)'
                  : 'Annex A: Farmer Agreement Summary (English)'}
              </span>
            </div>
            {langBn ? (
              <ul className="space-y-1.5 text-[11px] text-fg-secondary leading-relaxed">
                <li>১. <strong className="text-fg-primary">জমি হস্তান্তর বা ইজারা নয়:</strong> এই চুক্তি কেবল {farmerName} ({district})-এর {cropType} অবশিষ্টাংশ সরবরাহ ও কার্বন সুবিধার জন্য।</li>
                <li>২. <strong className="text-fg-primary">কার্বন অধিকার:</strong> সরবরাহকৃত অবশিষ্টাংশ থেকে প্রাপ্ত কার্বন ক্রেডিট নিবন্ধনের অধিকার বৈচিত্র্য ও কার্বনজিরোর কাছে অর্পিত থাকবে।</li>
                <li>৩. <strong className="text-fg-primary">নিরাপত্তা ও অভিযোগ:</strong> {coolingDays} দিন বিবেচনার পর টিপসই/স্বাক্ষর ও ২ জন সাক্ষীর মাধ্যমে সম্পন্ন; বিনামূল্যে অভিযোগ চ্যানেল।</li>
              </ul>
            ) : (
              <ul className="space-y-1.5 text-[11px] text-fg-secondary leading-relaxed">
                <li>1. <strong className="text-fg-primary">Residue Supply Only — No Land Transfer:</strong> Covers {cropType} residue from {farmerName} ({district}) only; never transfers, leases, or encumbers land.</li>
                <li>2. <strong className="text-fg-primary">Carbon Rights Assignment:</strong> Exclusive, irrevocable assignment of carbon benefits from delivered residue to Boichitra / CarbonZero Proponent.</li>
                <li>3. <strong className="text-fg-primary">FPIC &amp; Grievance:</strong> {coolingDays}-day cooling-off period, read-aloud thumbprint option with 2 witnesses, and free independent grievance mediation.</li>
              </ul>
            )}
          </div>

          <div className="flex flex-wrap items-center justify-between gap-2 pt-1">
            <Button variant="secondary" size="sm" onClick={handleQueueOffline}>
              {langBn ? 'অফলাইন কিউতে সংরক্ষণ (SHA-256)' : 'Save Offline Capture (SHA-256)'}
            </Button>
            <div className="text-[11px] font-mono text-fg-secondary">
              Offline queue: {queueInfo.pending} pending
              {queueInfo.lastHash ? ` · SHA-256 ${queueInfo.lastHash.slice(0, 12)}…` : ''}
              {queueInfo.deduplicated ? ' (deduped)' : ''}
            </div>
          </div>
        </div>
      </div>
    </Card>
  );
}

export default ChtFarmerOnboardingCard;
