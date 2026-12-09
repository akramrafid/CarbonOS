import React from 'react';
import { Layers } from '@/components/ui/icons';
import { Card } from '@/components/ui/Card';
import { DataProvenanceBadge } from '@/components/ui/DataProvenanceBadge';

export function RemoteSensingCard({ isLight }) {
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
          Copernicus STAC
        </span>
      </div>

      <div className="space-y-2.5 text-xs">
        <div className="flex items-start justify-between gap-2 pb-1.5 border-b border-inherit">
          <div>
            <span className={`font-bold block ${isLight ? 'text-fg-primary' : 'text-white'}`}>
              Sentinel-2 MSI (Level-2A BOA)
            </span>
            <span className={`text-[11px] ${isLight ? 'text-fg-secondary' : 'text-mist'}`}>
              10m optical bands (B02, B03, B04, B08, B11, B12), cloud filter &lt; 20%, NDVI/EVI/NDWI
            </span>
          </div>
          <DataProvenanceBadge status="LIVE" label="LIVE · 10m" />
        </div>
        <div className="flex items-start justify-between gap-2 pb-1.5 border-b border-inherit">
          <div>
            <span className={`font-bold block ${isLight ? 'text-fg-primary' : 'text-white'}`}>
              Sentinel-1 C-Band GRD SAR (VV / VH)
            </span>
            <span className={`text-[11px] ${isLight ? 'text-fg-secondary' : 'text-mist'}`}>
              Dual-polarization radar backscatter for monsoon cloud-penetrating canopy &amp; inundation monitoring
            </span>
          </div>
          <DataProvenanceBadge status="LIVE" label="LIVE · SAR" />
        </div>
        <div className="flex items-start justify-between gap-2 pb-1.5 border-b border-inherit">
          <div>
            <span className={`font-bold block ${isLight ? 'text-fg-primary' : 'text-white'}`}>
              Canopy Height Estimate (Proxy — Not GEDI L2B/L4A)
            </span>
            <span className={`text-[11px] ${isLight ? 'text-fg-secondary' : 'text-mist'}`}>
              Derived via optical+SAR allometry (formula_estimate_not_gedi_l2b); direct GEDI / UAV LiDAR on roadmap
            </span>
          </div>
          <DataProvenanceBadge status="SIMULATED" label="PROXY" />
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
