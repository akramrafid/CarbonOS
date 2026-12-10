import React from 'react';
import { Trees } from '@/components/ui/icons';
import { Card } from '@/components/ui/Card';
import { showNumber } from '../../constants/displayValue';

// Pool notes follow the run's origin; nothing here asserts a sensor or tier the run did not use.
const POOL_NOTES = {
  browser_estimate: {
    agb: 'Eco-zone default biomass range × carbon fraction; no satellite data',
    bgb: 'Root-to-shoot ratio applied to the above-ground estimate',
    soc: 'Not estimated in the browser',
  },
  server: {
    agb: 'Server model estimate; inputs as declared in the run provenance',
    bgb: 'Root-to-shoot ratio by forest stratum (server estimator)',
    soc: 'Modelled from stratum defaults unless a soil core is ingested',
  },
};

export function MultiPoolStockCard({
  isLight,
  agb,
  bgb,
  soc,
  totalPools,
  agbPct,
  bgbPct,
  socPct,
  method = { kind: 'none', label: 'No analysis selected' }
}) {
  const notes = method.kind === 'browser_estimate' ? POOL_NOTES.browser_estimate : POOL_NOTES.server;
  const pct = (v) => (v === null || v === undefined ? 0 : v);
  return (
    <Card className={`rounded-2xl p-5 border transition-all ${isLight ? 'bg-white border-border-subtle shadow-xs' : 'bg-bg-elevated border-border-subtle'
      }`}>
      <div className="flex items-center justify-between pb-3 border-b border-inherit mb-3.5">
        <div className="flex items-center space-x-2">
          <Trees size={15} className="text-emerald" />
          <h3 className={`font-bold text-xs uppercase tracking-wider ${isLight ? 'text-fg-primary' : 'text-white'}`}>
            2. Multi-Pool Carbon Stocks
          </h3>
        </div>
        <span className={`text-[10px] font-mono px-2 py-0.5 rounded font-semibold ${isLight ? 'bg-slate-100 text-slate-700' : 'bg-white/10 text-mist'
          }`}>
          VM0047 Sec 6
        </span>
      </div>

      <p className={`text-[11px] mb-2 ${isLight ? 'text-fg-secondary' : 'text-mist'}`} data-testid="pool-method">
        {method.label}
      </p>
      <div className="space-y-2 text-xs">
        <div className="flex items-center justify-between p-2 rounded-xl bg-inherit border border-inherit">
          <div>
            <span className={`font-bold block ${isLight ? 'text-fg-primary' : 'text-white'}`}>
              Above-Ground Biomass (AGB)
            </span>
            <span className={`text-[11px] ${isLight ? 'text-fg-secondary' : 'text-mist'}`}>
              {notes.agb}
            </span>
          </div>
          <span className="font-mono font-bold text-sm text-emerald tabular-nums">
            {showNumber(agb)} <span className={`text-[10px] font-normal ${isLight ? 'text-fg-secondary' : 'text-mist'}`}>tC/ha</span>
          </span>
        </div>

        <div className="flex items-center justify-between p-2 rounded-xl bg-inherit border border-inherit">
          <div>
            <span className={`font-bold block ${isLight ? 'text-fg-primary' : 'text-white'}`}>
              Below-Ground Biomass (BGB)
            </span>
            <span className={`text-[11px] ${isLight ? 'text-fg-secondary' : 'text-mist'}`}>
              {notes.bgb}
            </span>
          </div>
          <span className="font-mono font-bold text-sm text-emerald tabular-nums">
            {showNumber(bgb)} <span className={`text-[10px] font-normal ${isLight ? 'text-fg-secondary' : 'text-mist'}`}>tC/ha</span>
          </span>
        </div>

        <div className="flex items-center justify-between p-2 rounded-xl bg-inherit border border-inherit">
          <div>
            <span className={`font-bold block ${isLight ? 'text-fg-primary' : 'text-white'}`}>
              Soil Organic Carbon (SOC)
            </span>
            <span className={`text-[11px] ${isLight ? 'text-fg-secondary' : 'text-mist'}`}>
              {notes.soc}
            </span>
          </div>
          <span className="font-mono font-bold text-sm text-emerald tabular-nums">
            {showNumber(soc)} <span className={`text-[10px] font-normal ${isLight ? 'text-fg-secondary' : 'text-mist'}`}>tC/ha</span>
          </span>
        </div>

        {/* VISUAL MULTI-POOL PROPORTION BREAKDOWN BAR */}
        <div className="pt-2">
            <div className={`flex justify-between items-center text-[10px] font-mono mb-1 ${isLight ? 'text-fg-secondary' : 'text-mist'}`}>
              <span>Pool Distribution</span>
              <span>{agbPct === null ? 'Not available' : `AGB ${agbPct}% · BGB ${bgbPct}% · SOC ${socPct}%`}</span>
            </div>
              <div className="w-full h-2 rounded-full overflow-hidden flex bg-bg-muted border border-inherit">
                <div style={{ width: `${pct(agbPct)}%` }} className="bg-emerald-400 transition-all duration-500" title={`AGB: ${agbPct}%`} />
                <div style={{ width: `${pct(bgbPct)}%` }} className="bg-emerald-600 transition-all duration-500" title={`BGB: ${bgbPct}%`} />
                <div style={{ width: `${pct(socPct)}%` }} className="bg-teal-700 transition-all duration-500" title={`SOC: ${socPct}%`} />
              </div>
            </div>

            <div className={`flex items-center justify-between p-2.5 rounded-xl border mt-2.5 ${isLight ? 'bg-accent-muted border-border-subtle' : 'bg-emerald/10 border-emerald/20'
              }`}>
              <span className={`font-extrabold text-xs ${isLight ? 'text-accent' : 'text-emerald'}`}>
                Total Multi-Pool Carbon Density
              </span>
              <span className="font-mono font-extrabold text-base text-emerald tabular-nums">
                {showNumber(totalPools)} <span className="text-xs font-normal">tC/ha</span>
              </span>
            </div>
          </div>
        </Card>
        );
}

        export default MultiPoolStockCard;
