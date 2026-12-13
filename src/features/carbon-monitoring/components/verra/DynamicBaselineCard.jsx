import React from 'react';
import { Activity } from '@/components/ui/icons';
import { Card } from '@/components/ui/Card';
import { showNumber, showValue } from '../../constants/displayValue';

export function DynamicBaselineCard({
  isLight,
  counterfactual,
  grossAdditionality,
  leakageBelt,
  leakageRisk,
  leakageDeduction,
  bufferPct,
  bufferWithheld,
  netCreditable
}) {
  return (
    <Card className={`rounded-2xl p-5 border transition-all ${
      isLight ? 'bg-white border-border-subtle shadow-xs' : 'bg-bg-elevated border-border-subtle'
    }`}>
      <div className="flex items-center justify-between pb-3 border-b border-inherit mb-3.5">
        <div className="flex items-center space-x-2">
          <Activity size={15} className="text-emerald" />
          <h3 className={`font-bold text-xs uppercase tracking-wider ${isLight ? 'text-fg-primary' : 'text-white'}`}>
            3. Dynamic Baseline & Additionality (VM0048)
          </h3>
        </div>
        <span className={`text-[10px] font-mono px-2 py-0.5 rounded font-semibold ${
          isLight ? 'bg-slate-100 text-slate-700' : 'bg-white/10 text-mist'
        }`}>
          Abadie et al.
        </span>
      </div>

      <div className="space-y-2.5 text-xs">
        <div className="flex items-center justify-between pb-1.5 border-b border-inherit">
          <span className={isLight ? 'text-fg-secondary' : 'text-mist'}>Synthetic Control Counterfactual</span>
          <span className={`font-mono font-bold tabular-nums ${isLight ? 'text-fg-primary' : 'text-white'}`}>
            {showNumber(counterfactual)} tC/ha
          </span>
        </div>
        <div className="flex items-center justify-between pb-1.5 border-b border-inherit">
          <span className={isLight ? 'text-fg-secondary' : 'text-mist'}>Gross Additionality (Actual - Baseline)</span>
          <span className="font-mono font-bold tabular-nums text-emerald">
            {showNumber(grossAdditionality)} tCO₂e
          </span>
        </div>
        <div className="flex items-center justify-between pb-1.5 border-b border-inherit">
          <div>
            <span className={`block font-semibold ${isLight ? 'text-fg-secondary' : 'text-mist'}`}>
              10 km Leakage Belt Area
            </span>
            <span className={`text-[11px] ${isLight ? 'text-fg-secondary' : 'text-mist'}`}>
              {showNumber(leakageBelt)} ha monitored · Activity displacement: {showValue(leakageRisk)}
            </span>
          </div>
          <span className="font-mono font-bold tabular-nums text-emerald">
            {showValue(leakageDeduction, (v) => v.toFixed(1))} tCO₂e deduction
          </span>
        </div>
        <div className="flex items-center justify-between pb-1.5 border-b border-inherit">
          <span className={isLight ? 'text-fg-secondary' : 'text-mist'}>
            Verra AFOLU Risk Buffer Withholding ({showValue(bufferPct)}%)
          </span>
          <span className="font-mono font-bold tabular-nums text-amber-500 dark:text-amber-400">
            {bufferWithheld === null ? '' : '-'}{showNumber(bufferWithheld)} tCO₂e
          </span>
        </div>
        <div className={`flex items-center justify-between p-2.5 rounded-xl border mt-2 ${
          isLight ? 'bg-bg-canvas border-border-subtle' : 'bg-white/5 border-white/10'
        }`}>
          <span className={`font-extrabold ${isLight ? 'text-fg-primary' : 'text-white'}`}>
            Net Creditable Carbon Volume
          </span>
          <span className="font-mono font-extrabold text-base text-emerald tabular-nums">
            {showNumber(netCreditable)} <span className="text-xs font-normal">tCO₂e</span>
          </span>
        </div>
      </div>
    </Card>
  );
}

export default DynamicBaselineCard;
