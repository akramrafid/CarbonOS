import React, { useState } from 'react';
import {
  CheckCircle2,
  FileUp,
  Layers,
  Mountain,
  Plane,
  ShieldAlert
} from '@/components/ui/icons';
import { Card } from '../../../../components/ui/Card';
import {
  DataProvenanceBadge,
  IllustrativeDataWatermark
} from '../../../../components/ui/DataProvenanceBadge';
import { PROJECT_PROFILES } from '../../constants/projectProfiles';

const SIMULATED_FLIGHT_DATA = {
  MANGROVE: {
    siteName: 'Sundarbans East Low-Tide Transect (Illustrative Sample)',
    sensor: 'DJI Matrice 350 RTK + Multispectral (RGB + Red-Edge + NIR)',
    gsdCm: 3.2,
    overlap: '80% front / 80% side',
    altitudeM: 95,
    gcpCount: 8,
    checkpointRmseCm: 3.8,
    tideStage: 'Low Tide (+0.4 m MSL)',
    treeCount: 4180,
    meanCanopyHeightM: 14.6,
    crownCoverPct: 78.4,
    specificMetricLabel: 'Canopy Gap & Zonation',
    specificMetricValue: '6.2% gap · Sundri-Gewa dominant'
  },
  ARR: {
    siteName: 'CHT Bandarban Compartment 4 ARR Block (Illustrative Sample)',
    sensor: 'DJI Mavic 3 Multispectral RTK (Reflectance Panel Calibrated)',
    gsdCm: 2.6,
    overlap: '80% front / 75% side',
    altitudeM: 85,
    gcpCount: 7,
    checkpointRmseCm: 4.1,
    tideStage: 'N/A (Upland ARR)',
    treeCount: 6420,
    meanCanopyHeightM: 3.4,
    crownCoverPct: 44.8,
    specificMetricLabel: 'Seedling Survival (12 mo)',
    specificMetricValue: '84.5% (Mortality gap map flagged)'
  },
  BIOCHAR: {
    siteName: 'Boichitra CHT Receiving Farm Cluster (Illustrative Sample)',
    sensor: 'RGB RTK Orthomosaic (Parcel Boundary Verification)',
    gsdCm: 2.4,
    overlap: '80% front / 70% side',
    altitudeM: 90,
    gcpCount: 6,
    checkpointRmseCm: 3.9,
    tideStage: 'N/A (Hill Agriculture)',
    treeCount: 0,
    meanCanopyHeightM: 0,
    crownCoverPct: 0,
    specificMetricLabel: 'Mapped Application Area',
    specificMetricValue: '18.4 ha verified parcel contours'
  }
};

export function DroneModulePanel({ isBn = false, projectType = 'MANGROVE' }) {
  const [uploadedFileMeta, setUploadedFileMeta] = useState(null);
  const profile = PROJECT_PROFILES[projectType] || PROJECT_PROFILES.MANGROVE;
  const sample = SIMULATED_FLIGHT_DATA[projectType] || SIMULATED_FLIGHT_DATA.MANGROVE;

  const handleLocalCogInspect = (event) => {
    const file = event.target.files?.[0];
    if (!file) return;
    setUploadedFileMeta({
      name: file.name,
      sizeMb: (file.size / (1024 * 1024)).toFixed(2),
      lastModified: new Date(file.lastModified).toISOString().split('T')[0],
      formatOk: /\.(tif|tiff|cog|geojson|zip)$/i.test(file.name)
    });
  };

  return (
    <div className="space-y-5">
      <IllustrativeDataWatermark
        status="SIMULATED"
        title={
          isBn
            ? 'ড্রোন মডিউল — নমুনা ডেটা (ILLUSTRATIVE DATA)'
            : 'Drone Survey Module — ILLUSTRATIVE DATA (No Field Flight Ingested Yet)'
        }
        description={
          isBn
            ? 'বাস্তব ড্রোন সার্ভে ডেটা এখনো সংগ্রহ করা হয়নি। নিচের Orthomosaic, CHM এবং গাছ গণনার মানগুলো প্রোটোটাইপ স্পেসিফিকেশন অনুযায়ী দেখানো হয়েছে।'
            : 'Real UAV flights require CAAB/Forest Dept clearance and a field drone partner. Metrics below demonstrate the Cloud-Optimized GeoTIFF (COG) ingestion schema, DSM/DTM/CHM derivation, and GCP RMSE quality gates.'
        }
        sourceNote="OpenAerialMap / CarbonZero Drone Spec (GSD 2-5 cm, GCP RMSE <= 5 cm, SHA-256 archived)"
      />

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        <Card className="rounded-2xl p-5 border border-border-subtle bg-bg-elevated space-y-4">
          <div className="flex items-center justify-between gap-2 pb-3 border-b border-border-subtle">
            <div className="flex items-center gap-2">
              <Plane className="w-4 h-4 text-emerald" aria-hidden="true" />
              <h2 className="text-sm font-bold text-fg-primary">
                {isBn ? 'ফ্লাইট ও সেন্সর মেটাডেটা' : 'Flight & Sensor Specification'}
              </h2>
            </div>
            <DataProvenanceBadge status="SIMULATED" />
          </div>

          <dl className="space-y-2.5 text-xs">
            <div className="flex justify-between gap-2">
              <dt className="text-fg-secondary">Profile</dt>
              <dd className="font-mono font-semibold text-fg-primary text-right">{profile.methodologyCode}</dd>
            </div>
            <div className="flex justify-between gap-2">
              <dt className="text-fg-secondary">Site</dt>
              <dd className="font-medium text-fg-primary text-right">{sample.siteName}</dd>
            </div>
            <div className="flex justify-between gap-2">
              <dt className="text-fg-secondary">Sensor</dt>
              <dd className="text-fg-primary text-right">{sample.sensor}</dd>
            </div>
            <div className="flex justify-between gap-2">
              <dt className="text-fg-secondary">GSD / Altitude</dt>
              <dd className="font-mono tabular-nums text-fg-primary">{sample.gsdCm} cm · {sample.altitudeM} m AGL</dd>
            </div>
            <div className="flex justify-between gap-2">
              <dt className="text-fg-secondary">Overlap</dt>
              <dd className="font-mono text-fg-primary">{sample.overlap}</dd>
            </div>
            <div className="flex justify-between gap-2">
              <dt className="text-fg-secondary">GCPs / Checkpoint RMSE</dt>
              <dd className="font-mono tabular-nums text-emerald font-semibold">
                {sample.gcpCount} GCPs · {sample.checkpointRmseCm} cm (&le; 5 cm target)
              </dd>
            </div>
            <div className="flex justify-between gap-2">
              <dt className="text-fg-secondary">Tide / Window</dt>
              <dd className="font-mono text-fg-primary">{sample.tideStage}</dd>
            </div>
          </dl>
        </Card>

        <Card className="rounded-2xl p-5 border border-border-subtle bg-bg-elevated space-y-4">
          <div className="flex items-center justify-between gap-2 pb-3 border-b border-border-subtle">
            <div className="flex items-center gap-2">
              <Mountain className="w-4 h-4 text-emerald" aria-hidden="true" />
              <h2 className="text-sm font-bold text-fg-primary">
                {isBn ? 'CHM = DSM − DTM ও গাছ গণনা' : 'Derived Canopy Metrics (CHM = DSM − DTM)'}
              </h2>
            </div>
            <DataProvenanceBadge status="SIMULATED" />
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div className="p-3 rounded-xl border border-border-subtle bg-bg-surface">
              <span className="text-[11px] font-mono text-fg-secondary block">Detected Trees</span>
              <span className="text-xl font-bold font-mono tabular-nums text-fg-primary mt-1 block">
                {sample.treeCount > 0 ? sample.treeCount.toLocaleString() : 'N/A'}
              </span>
              <span className="text-[10px] text-fg-muted">Illustrative crown count</span>
            </div>
            <div className="p-3 rounded-xl border border-border-subtle bg-bg-surface">
              <span className="text-[11px] font-mono text-fg-secondary block">Mean CHM Height</span>
              <span className="text-xl font-bold font-mono tabular-nums text-fg-primary mt-1 block">
                {sample.meanCanopyHeightM > 0 ? `${sample.meanCanopyHeightM} m` : 'N/A'}
              </span>
              <span className="text-[10px] text-fg-muted">DSM − DTM surface</span>
            </div>
            <div className="p-3 rounded-xl border border-border-subtle bg-bg-surface">
              <span className="text-[11px] font-mono text-fg-secondary block">Canopy Cover</span>
              <span className="text-xl font-bold font-mono tabular-nums text-emerald mt-1 block">
                {sample.crownCoverPct > 0 ? `${sample.crownCoverPct}%` : 'Parcel Only'}
              </span>
              <span className="text-[10px] text-fg-muted">Multispectral NDVI/Red-Edge</span>
            </div>
            <div className="p-3 rounded-xl border border-border-subtle bg-bg-surface">
              <span className="text-[11px] font-mono text-fg-secondary block">{sample.specificMetricLabel}</span>
              <span className="text-xs font-semibold text-fg-primary mt-1.5 block leading-snug">
                {sample.specificMetricValue}
              </span>
            </div>
          </div>

          <p className="text-[11px] text-fg-secondary border-t border-border-subtle pt-3">
            <strong className="text-fg-primary">Methodology focus:</strong> {profile.droneFocus}
          </p>
        </Card>

        <Card className="rounded-2xl p-5 border border-border-subtle bg-bg-elevated space-y-4">
          <div className="flex items-center justify-between gap-2 pb-3 border-b border-border-subtle">
            <div className="flex items-center gap-2">
              <Layers className="w-4 h-4 text-emerald" aria-hidden="true" />
              <h2 className="text-sm font-bold text-fg-primary">
                {isBn ? 'COG আপলোড ও অনুমতি চেক' : 'COG Intake & Pre-Flight Gate'}
              </h2>
            </div>
            <DataProvenanceBadge status="ROADMAP" label="INGEST PIPELINE" />
          </div>

          <label className="block p-4 rounded-xl border border-dashed border-border-subtle bg-bg-surface hover:border-accent cursor-pointer transition-colors">
            <input
              type="file"
              accept=".tif,.tiff,.cog,.geojson,.zip"
              onChange={handleLocalCogInspect}
              className="sr-only"
              aria-label="Inspect local drone orthomosaic or GeoTIFF file"
            />
            <div className="flex items-center gap-3">
              <FileUp className="w-5 h-5 text-emerald shrink-0" aria-hidden="true" />
              <div className="text-xs">
                <span className="font-semibold text-fg-primary block">
                  Inspect Local COG / GeoTIFF Header
                </span>
                <span className="text-fg-secondary">
                  OpenDroneMap / Pix4D / Metashape Cloud-Optimized GeoTIFF
                </span>
              </div>
            </div>
          </label>

          {uploadedFileMeta && (
            <div className="p-3 rounded-xl border border-border-subtle bg-bg-surface text-xs font-mono space-y-1">
              <div className="flex items-center justify-between">
                <span className="font-bold text-fg-primary truncate">{uploadedFileMeta.name}</span>
                <span className={uploadedFileMeta.formatOk ? 'text-emerald' : 'text-red-500'}>
                  {uploadedFileMeta.formatOk ? 'FORMAT OK' : 'INVALID EXT'}
                </span>
              </div>
              <div className="text-fg-secondary">
                Size: {uploadedFileMeta.sizeMb} MB · Modified: {uploadedFileMeta.lastModified}
              </div>
              <div className="text-[10px] text-fg-muted">
                Local preview only — full SHA-256 archival runs on backend ingestion.
              </div>
            </div>
          )}

          <ul className="space-y-2 text-xs text-fg-secondary">
            <li className="flex items-start gap-2">
              <CheckCircle2 className="w-3.5 h-3.5 text-emerald shrink-0 mt-0.5" aria-hidden="true" />
              <span>CAAB, Forest Department &amp; local administration flight clearance logged</span>
            </li>
            <li className="flex items-start gap-2">
              <CheckCircle2 className="w-3.5 h-3.5 text-emerald shrink-0 mt-0.5" aria-hidden="true" />
              <span>5-10 GCPs + independent checkpoint RMSE verified (&le; 5 cm)</span>
            </li>
            <li className="flex items-start gap-2">
              <ShieldAlert className="w-3.5 h-3.5 text-amber-600 dark:text-amber-400 shrink-0 mt-0.5" aria-hidden="true" />
              <span>LiDAR recommended under dense Sundarbans canopy for accurate DTM ground surface</span>
            </li>
          </ul>
        </Card>
      </div>
    </div>
  );
}

export default DroneModulePanel;
