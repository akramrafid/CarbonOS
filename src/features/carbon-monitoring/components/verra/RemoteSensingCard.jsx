import React from 'react';
import { Layers } from '@/components/ui/icons';
import { Card } from '@/components/ui/Card';
import { DataProvenanceBadge } from '@/components/ui/DataProvenanceBadge';

// Badges follow what the selected run reports; a sensor is LIVE only when the server extracted its pixels.
export function RemoteSensingCard({ isLight, job = null }) {
  const pixels = Boolean(job?.eo_pixel_verified);
  const source = job?.data_source || null;
  const sceneCount = (job?.provenance?.satellite_scene_ids || []).length;
  const heightSource = job?.provenance?.gedi_tree_height_source || job?.result?.eo_summary?.gedi_tree_height_source || null;
  const gediUsed = heightSource === 'gedi_l2a_rh100_gee';
  const heightNote = !heightSource
    ? 'No canopy height source recorded for this run'
    : heightSource === 'formula_estimate_not_gedi_l2b'
      ? 'Formula proxy from optical and radar indices (formula_estimate_not_gedi_l2b); not a LiDAR reading'
      : gediUsed
        ? 'GEDI L2A rh100 canopy height via Earth Engine, as recorded by the server'
        : `Source recorded by the server: ${heightSource}`;
  const opticalBadge = !job
    ? <DataProvenanceBadge status="ROADMAP" label="NO RUN" />
    : pixels
      ? <DataProvenanceBadge status="LIVE" label={`PIXELS · ${source}`} />
      : <DataProvenanceBadge status="SIMULATED" label="NOT USED" />;
  return (
    <Card className={`rounded-2xl p-5 border transition-all ${
      isLight ? 'bg-white border-border-subtle shadow-xs' : 'bg-bg-elevated border-border-subtle'
    }`}>
      <div className="flex items-center justify-between pb-3 border-b border-inherit mb-3.5">
        <div className="flex items-center space-x-2">
          <Layers size={15} className="text-emerald" />
          <h3 className={`font-bold text-xs uppercase tracking-wider ${isLight ? 'text-fg-primary' : 'text-white'}`}>
            5. Earth Observation &amp; Multi-Sensor Provenance
          </h3>
        </div>
        <span className={`text-[10px] font-mono px-2 py-0.5 rounded font-semibold ${
          isLight ? 'bg-slate-100 text-slate-700' : 'bg-white/10 text-mist'
        }`}>
          {source || 'No data source'}
        </span>
      </div>

      <div className="space-y-2.5 text-xs">
        <div className="flex items-start justify-between gap-2 pb-1.5 border-b border-inherit">
          <div>
            <span className={`font-bold block ${isLight ? 'text-fg-primary' : 'text-white'}`}>
              Sentinel-2 MSI (Level-2A BOA)
            </span>
            <span className={`text-[11px] ${isLight ? 'text-fg-secondary' : 'text-mist'}`}>
              10m optical bands for NDVI/EVI/NDWI{sceneCount ? ` · ${sceneCount} scene(s) recorded` : ' · no scene IDs recorded for this run'}
            </span>
          </div>
          {opticalBadge}
        </div>
        <div className="flex items-start justify-between gap-2 pb-1.5 border-b border-inherit">
          <div>
            <span className={`font-bold block ${isLight ? 'text-fg-primary' : 'text-white'}`}>
              Sentinel-1 C-Band GRD SAR (VV / VH)
            </span>
            <span className={`text-[11px] ${isLight ? 'text-fg-secondary' : 'text-mist'}`}>
              Dual-polarization radar backscatter, used by the server pipeline when its source provides it
            </span>
          </div>
          {opticalBadge}
        </div>
        <div className="flex items-start justify-between gap-2 pb-1.5 border-b border-inherit">
          <div>
            <span className={`font-bold block ${isLight ? 'text-fg-primary' : 'text-white'}`}>
              Canopy Height
            </span>
            <span className={`text-[11px] ${isLight ? 'text-fg-secondary' : 'text-mist'}`}>
              {heightNote}
            </span>
          </div>
          <DataProvenanceBadge status={gediUsed ? 'LIVE' : 'SIMULATED'} label={gediUsed ? 'GEDI' : 'PROXY / NONE'} />
        </div>
        <div className="flex items-start justify-between gap-2">
          <div>
            <span className={`font-bold block ${isLight ? 'text-fg-primary' : 'text-white'}`}>
              Landsat Historical &amp; Copernicus/SRTM 30m DEM
            </span>
            <span className={`text-[11px] ${isLight ? 'text-fg-secondary' : 'text-mist'}`}>
              10-year pre-project land-use eligibility baseline and tidal elevation context
            </span>
          </div>
          <DataProvenanceBadge status="ROADMAP" label="ROADMAP" />
        </div>
      </div>
    </Card>
  );
}

export default RemoteSensingCard;
