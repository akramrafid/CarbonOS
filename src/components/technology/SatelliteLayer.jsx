import React from 'react';

const SatelliteLayer = () => {
  const satellites = [
    {
      name: "Google Earth Engine (Sentinel-2 + Landsat 8/9)",
      use: "Land use change detection, NDVI time series, forest cover monitoring",
      resolution: "10m (Sentinel-2) / 30m (Landsat)",
      revisit: "5 days",
      integration: "Earth Engine Python API, when credentials are configured",
      status: "Optional",
      logoText: "GEE"
    },
    {
      name: "NASA GEDI (Global Ecosystem Dynamics)",
      use: "Canopy height (GEDI L2A rh100) as a model input when Earth Engine is configured; otherwise a formula proxy is used and recorded in each run",
      resolution: "25m footprint",
      revisit: "Non-sun-synchronous, ~8 days",
      integration: "Earth Engine GEDI monthly rasters; NASA Earthdata CMR granule search",
      status: "Optional",
      logoText: "NASA"
    },
    {
      name: "ESA Copernicus Climate Change Service",
      use: "Historical climate baselines, reference period temp/precip",
      resolution: "0.1° grid",
      revisit: "Daily",
      integration: "CDS API (cdsapi library)",
      status: "Planned",
      logoText: "ESA"
    },
    {
      name: "Planet Labs (PlanetScope)",
      use: "3m daily imagery for high-frequency crop monitoring",
      resolution: "3m",
      revisit: "Daily",
      integration: "Planet API (commercial tier)",
      status: "Phase 2",
      logoText: "PLANET"
    }
  ];

  return (
    <div className="overflow-x-auto pb-4">
      <div className="flex space-x-6 min-w-max">
        {satellites.map((sat, idx) => (
          <div key={idx} className="w-80 bg-bg-surface border border-border-subtle rounded-xl overflow-hidden shadow-sm flex flex-col shrink-0">
              <div className="h-32 bg-slate-900 keep-white relative p-4 flex flex-col justify-between">
                <div className="absolute inset-0 opacity-20 bg-[radial-gradient(ellipse_at_center,_var(--tw-gradient-stops))] from-white via-transparent to-transparent"></div>
                <div className="relative z-10 flex justify-between items-start">
                  <div className="font-mono font-bold text-white tracking-widest">{sat.logoText}</div>
                  <span className={`text-[10px] uppercase font-bold tracking-wider px-2 py-1 rounded-full ${sat.status === 'Live' ? 'bg-accent text-fg-inverse' :
                      sat.status === 'Optional' ? 'bg-white/20 text-white backdrop-blur-sm' :
                        'bg-white/20 text-white backdrop-blur-sm'
                    }`}>
                    {sat.status}
                  </span>
                </div>
                <h3 className="relative z-10 text-white font-bold text-lg leading-tight mt-auto">{sat.name}</h3>
              </div>

              <div className="p-5 flex-1 flex flex-col space-y-4">
                <div>
                  <p className="text-[10px] uppercase font-semibold text-fg-secondary mb-1">Primary Use</p>
                  <p className="text-sm text-fg-primary">{sat.use}</p>
                </div>
                <div className="grid grid-cols-2 gap-4 pt-4 border-t border-border-subtle mt-auto">
                  <div>
                    <p className="text-[10px] uppercase font-semibold text-fg-secondary mb-1">Resolution</p>
                    <p className="text-xs font-mono text-accent">{sat.resolution}</p>
                  </div>
                  <div>
                    <p className="text-[10px] uppercase font-semibold text-fg-secondary mb-1">Revisit</p>
                    <p className="text-xs font-mono text-accent">{sat.revisit}</p>
                  </div>
                </div>
                <div className="pt-4 border-t border-border-subtle">
                  <p className="text-[10px] uppercase font-semibold text-fg-secondary mb-1">Integration</p>
                  <p className="text-xs font-mono text-fg-secondary bg-bg-muted p-2 rounded">{sat.integration}</p>
                </div>
              </div>
            </div>
        ))}
          </div>
    </div>
      );
};

      export default SatelliteLayer;
