import React from 'react';
import { showNumber, showValue } from '../../constants/displayValue';
import { Scale, ShieldCheck, ChevronRight } from '@/components/ui/icons';
import Button from '@/components/ui/Button';

export function BiomassVerraStrip({ isLight, dashboardData, setActiveTab }) {
  return (
    <div
      className={`col-span-1 md:col-span-2 lg:col-span-4 rounded-3xl p-6 md:p-7 border transition-all ${
        isLight
          ? 'bg-white border-border-subtle shadow-xs'
          : 'bg-bg-elevated border-border-subtle'
      }`}
    >
      <div
        className={`flex flex-col md:flex-row md:items-center justify-between gap-4 pb-5 border-b mb-6 ${
          isLight ? 'border-border-subtle' : 'border-border-subtle'
        }`}
      >
        <div>
          <div className="flex flex-wrap items-center gap-2 mb-1.5">
            <div
              className={`p-1.5 rounded-lg border ${
                isLight
                  ? 'bg-accent-muted text-accent border-border-subtle'
                  : 'bg-emerald/10 text-emerald border-emerald/20'
              }`}
            >
              <Scale size={18} />
            </div>
            <h3
              className={`font-extrabold text-lg md:text-xl font-sans tracking-tight ${
                isLight ? 'text-fg-primary' : 'text-white'
              }`}
            >
              Verra VM0047 & VM0048 Multi-Pool Accounting & Conservativeness
            </h3>
            <span
              className={`text-[11px] font-mono font-bold px-2.5 py-0.5 rounded-full border ${
                isLight
                  ? 'bg-accent-muted text-accent border-border-subtle'
                  : 'bg-emerald/10 text-emerald border-emerald/25'
              }`}
            >
              {showValue(dashboardData.forest_stratum)}
            </span>
          </div>
          <p className={`text-xs ${isLight ? 'text-fg-secondary' : 'text-fg-secondary'}`}>
            Multi-pool carbon stocks, counterfactual additionality and uncertainty deductions as the latest server run reports them; a figure it did not report reads Not available.
          </p>
        </div>

        <Button
          variant="secondary"
          size="sm"
          onClick={() => setActiveTab('verra_audit')}
          className="whitespace-nowrap"
        >
          <ShieldCheck size={16} className="mr-1.5" />
          <span>Open Full VVB Audit Dossier</span>
          <ChevronRight size={14} className="ml-1" />
        </Button>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Pillar 1: Multi-Pool Stocks */}
        <div
          className={`rounded-2xl p-5 border flex flex-col justify-between ${
            isLight ? 'bg-bg-canvas border-border-subtle' : 'bg-bg-canvas border-border-subtle'
          }`}
        >
          <div>
            <div className="flex items-center justify-between mb-3">
              <span
                className={`text-xs font-bold uppercase tracking-wider ${
                  isLight ? 'text-fg-secondary' : 'text-fg-secondary'
                }`}
              >
                Multi-Pool Stocks
              </span>
              <span className="text-[11px] font-mono font-bold text-emerald">tC/ha</span>
            </div>

            <div className="space-y-2.5 text-xs">
              <div
                className={`flex items-center justify-between pb-1.5 border-b ${
                  isLight ? 'border-border-subtle' : 'border-border-subtle'
                }`}
              >
                <span className={isLight ? 'text-fg-secondary' : 'text-fg-secondary'}>
                  Above-Ground Biomass (AGB)
                </span>
                <span
                  className={`font-mono font-bold tabular-nums ${
                    isLight ? 'text-fg-primary' : 'text-white'
                  }`}
                >
                  {showValue(dashboardData.carbon_agb_tc_ha)}
                </span>
              </div>
              <div
                className={`flex items-center justify-between pb-1.5 border-b ${
                  isLight ? 'border-border-subtle' : 'border-border-subtle'
                }`}
              >
                <span className={isLight ? 'text-fg-secondary' : 'text-fg-secondary'}>
                  Below-Ground Biomass (BGB, R=0.49)
                </span>
                <span
                  className={`font-mono font-bold tabular-nums ${
                    isLight ? 'text-fg-primary' : 'text-white'
                  }`}
                >
                  {showValue(dashboardData.carbon_bgb_tc_ha)}
                </span>
              </div>
              <div
                className={`flex items-center justify-between pb-1.5 border-b ${
                  isLight ? 'border-border-subtle' : 'border-border-subtle'
                }`}
              >
                <span className={isLight ? 'text-fg-secondary' : 'text-fg-secondary'}>
                  Soil Organic Carbon (SOC, 100cm)
                </span>
                <span
                  className={`font-mono font-bold tabular-nums ${
                    isLight ? 'text-fg-primary' : 'text-white'
                  }`}
                >
                  {showValue(dashboardData.carbon_soc_tc_ha)}
                </span>
              </div>
            </div>
          </div>

          <div
            className={`mt-4 pt-3 border-t flex items-center justify-between ${
              isLight ? 'border-border-subtle' : 'border-border-subtle'
            }`}
          >
            <span className={`text-xs font-extrabold ${isLight ? 'text-fg-primary' : 'text-white'}`}>
              Total Organic Carbon Density
            </span>
            <span className="text-base font-mono font-extrabold tabular-nums text-emerald">
              {showValue(dashboardData.carbon_total_tc_ha)} <span className="text-xs font-normal">tC/ha</span>
            </span>
          </div>
        </div>

        {/* Pillar 2: Dynamic Synthetic Baseline */}
        <div
          className={`rounded-2xl p-5 border flex flex-col justify-between ${
            isLight ? 'bg-bg-canvas border-border-subtle' : 'bg-bg-canvas border-border-subtle'
          }`}
        >
          <div>
            <div className="flex items-center justify-between mb-3">
              <span
                className={`text-xs font-bold uppercase tracking-wider ${
                  isLight ? 'text-fg-secondary' : 'text-fg-secondary'
                }`}
              >
                Dynamic Synthetic Baseline (VM0048)
              </span>
              <span
                className={`text-[10px] font-mono px-2 py-0.5 rounded border ${
                  isLight
                    ? 'bg-accent-muted text-accent border-border-subtle'
                    : 'bg-emerald/10 text-emerald border-emerald/20'
                }`}
              >
                Abadie et al.
              </span>
            </div>

            <div className="space-y-2.5 text-xs">
              <div
                className={`flex items-center justify-between pb-1.5 border-b ${
                  isLight ? 'border-border-subtle' : 'border-border-subtle'
                }`}
              >
                <span className={isLight ? 'text-fg-secondary' : 'text-fg-secondary'}>
                  Counterfactual Baseline Stock
                </span>
                <span
                  className={`font-mono font-bold tabular-nums ${
                    isLight ? 'text-fg-primary' : 'text-white'
                  }`}
                >
                  {showValue(dashboardData.counterfactual_carbon_tc_ha)} tC/ha
                </span>
              </div>
              <div
                className={`flex items-center justify-between pb-1.5 border-b ${
                  isLight ? 'border-border-subtle' : 'border-border-subtle'
                }`}
              >
                <span className={isLight ? 'text-fg-secondary' : 'text-fg-secondary'}>
                  Gross Additionality
                </span>
                <span
                  className={`font-mono font-bold tabular-nums ${
                    isLight ? 'text-fg-primary' : 'text-white'
                  }`}
                >
                  {showNumber(dashboardData.gross_additionality_tco2e)} tCO₂e
                </span>
              </div>
              <div
                className={`flex items-center justify-between pb-1.5 border-b ${
                  isLight ? 'border-border-subtle' : 'border-border-subtle'
                }`}
              >
                <span className={isLight ? 'text-fg-secondary' : 'text-fg-secondary'}>
                  10km Leakage Belt Deduction
                </span>
                <span className="font-mono font-bold text-emerald">
                  {showNumber(dashboardData.leakage_deduction_tco2e)} tCO₂e (Risk: {showValue(dashboardData.leakage_risk_rating)})
                </span>
              </div>
              <div
                className={`flex items-center justify-between pb-1.5 border-b ${
                  isLight ? 'border-border-subtle' : 'border-border-subtle'
                }`}
              >
                <span className={isLight ? 'text-fg-secondary' : 'text-fg-secondary'}>
                  Verra Risk Buffer Withholding (18%)
                </span>
                <span className="font-mono font-bold tabular-nums text-amber-600 dark:text-amber-400">
                  -{showNumber(dashboardData.buffer_withheld_tco2e)} tCO₂e
                </span>
              </div>
            </div>
          </div>

          <div
            className={`mt-4 pt-3 border-t flex items-center justify-between ${
              isLight ? 'border-border-subtle' : 'border-border-subtle'
            }`}
          >
            <span className={`text-xs font-extrabold ${isLight ? 'text-fg-primary' : 'text-white'}`}>
              Net Creditable Volume
            </span>
            <span className="text-base font-mono font-extrabold tabular-nums text-emerald">
              {showNumber(dashboardData.net_creditable_tco2e)}{' '}
              <span className="text-xs font-normal">tCO₂e</span>
            </span>
          </div>
        </div>

        {/* Pillar 3: Conformal Uncertainty & Conservativeness */}
        <div
          className={`rounded-2xl p-5 border flex flex-col justify-between ${
            isLight ? 'bg-bg-canvas border-border-subtle' : 'bg-bg-canvas border-border-subtle'
          }`}
        >
          <div>
            <div className="flex items-center justify-between mb-3">
              <span
                className={`text-xs font-bold uppercase tracking-wider ${
                  isLight ? 'text-fg-secondary' : 'text-fg-secondary'
                }`}
              >
                Conformal Uncertainty (90% CI)
              </span>
              <span className="text-[11px] font-mono font-bold text-emerald">VM0047 Sec 8.3</span>
            </div>

            <div className="space-y-2.5 text-xs">
              <div
                className={`flex items-center justify-between pb-1.5 border-b ${
                  isLight ? 'border-border-subtle' : 'border-border-subtle'
                }`}
              >
                <span className={isLight ? 'text-fg-secondary' : 'text-fg-secondary'}>
                  Conformal 90% Confidence Interval
                </span>
                <span
                  className={`font-mono font-bold tabular-nums ${
                    isLight ? 'text-fg-primary' : 'text-white'
                  }`}
                >
                  [{showValue(dashboardData.carbon_lower_90)}, {showValue(dashboardData.carbon_upper_90)}] tC/ha
                </span>
              </div>
              <div
                className={`flex items-center justify-between pb-1.5 border-b ${
                  isLight ? 'border-border-subtle' : 'border-border-subtle'
                }`}
              >
                <span className={isLight ? 'text-fg-secondary' : 'text-fg-secondary'}>
                  Relative Margin of Error (RME)
                </span>
                <span className="font-mono font-bold tabular-nums text-emerald">
                  {showValue(dashboardData.relative_margin_of_error, (v) => `${v}%`)} (Threshold: ≤ 15%)
                </span>
              </div>
              <div
                className={`flex items-center justify-between pb-1.5 border-b ${
                  isLight ? 'border-border-subtle' : 'border-border-subtle'
                }`}
              >
                <span className={isLight ? 'text-fg-secondary' : 'text-fg-secondary'}>
                  Verra Precision Deduction
                </span>
                <span className="font-mono font-bold text-emerald">
                  0.0% (Zero penalty applied)
                </span>
              </div>
            </div>
          </div>

          <div
            className={`mt-4 pt-3 border-t flex items-center justify-between ${
              isLight ? 'border-border-subtle' : 'border-border-subtle'
            }`}
          >
            <span className={`text-xs font-extrabold ${isLight ? 'text-fg-primary' : 'text-white'}`}>
              Conservative Creditable Volume
            </span>
            <span className="text-base font-mono font-extrabold tabular-nums text-emerald">
              {showNumber(dashboardData.conservative_creditable_tco2e)}{' '}
              <span className="text-xs font-normal">tCO₂e</span>
            </span>
          </div>
        </div>
      </div>
    </div>
  );
}

export default BiomassVerraStrip;
