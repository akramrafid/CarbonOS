import React from 'react';
import { showNumber, showValue } from '../../constants/displayValue';
import {
  Trees,
  CloudRain,
  Activity,
  Layers,
  Cpu,
  Navigation,
  CheckCircle,
  Calendar,
  Check
} from '@/components/ui/icons';

export function BiomassStatCards({ isLight, loadingDashboard, dashboardData }) {
  if (loadingDashboard) {
    return (
      <>
        {Array(8).fill(0).map((_, i) => (
          <div
            key={i}
            className={`rounded-2xl p-6 h-36 animate-pulse flex flex-col justify-between border ${
              isLight ? 'bg-white border-border-subtle' : 'bg-bg-elevated border-border-subtle'
            }`}
          >
            <div className={`h-4 rounded w-2/3 ${isLight ? 'bg-bg-muted' : 'bg-white/10'}`}></div>
            <div className={`h-8 rounded w-1/2 ${isLight ? 'bg-bg-muted' : 'bg-white/10'}`}></div>
            <div className={`h-3 rounded w-3/4 ${isLight ? 'bg-bg-muted' : 'bg-white/10'}`}></div>
          </div>
        ))}
      </>
    );
  }

  return (
    <>
      {/* Carbon Estimate Card */}
      <div
        className={`rounded-2xl p-6 relative border transition-all duration-200 hover:border-emerald/40 hover:-translate-y-0.5 ${
          isLight
            ? 'bg-white border-border-subtle shadow-xs'
            : 'bg-bg-elevated border-border-subtle'
        }`}
      >
        <div className="flex items-center justify-between">
          <span
            className={`text-[11px] font-mono font-bold uppercase tracking-wider ${
              isLight ? 'text-fg-secondary' : 'text-fg-secondary'
            }`}
          >
            Current Carbon Estimate
          </span>
          <div
            className={`p-2 rounded-lg border ${
              isLight
                ? 'bg-accent-muted text-accent border-border-subtle'
                : 'bg-emerald/10 text-emerald border-emerald/20'
            }`}
          >
            <Trees size={16} />
          </div>
        </div>
        <div
          className={`text-3xl font-extrabold font-mono tabular-nums tracking-tight mt-3 ${
            isLight ? 'text-fg-primary' : 'text-white'
          }`}
        >
          {showValue(dashboardData.current_carbon_estimate_tC_ha)}{' '}
          <span className={`text-xs font-normal font-sans ${isLight ? 'text-fg-secondary' : 'text-fg-secondary'}`}>
            tC/ha
          </span>
        </div>
        {/* Only the server's own margin of error; none is shown when the run reported none. */}
        <div className={`text-xs mt-3 font-medium ${isLight ? 'text-fg-secondary' : 'text-fg-secondary'}`}>
          <span className="font-mono tabular-nums">
            {typeof dashboardData.relative_margin_of_error === 'number'
              ? `±${dashboardData.relative_margin_of_error}% margin of error (server, unverified)`
              : 'No uncertainty reported'}
          </span>
        </div>
      </div>

      {/* CO2 Storage Card */}
      <div
        className={`rounded-2xl p-6 relative border transition-all duration-200 hover:border-emerald/40 hover:-translate-y-0.5 ${
          isLight
            ? 'bg-white border-border-subtle shadow-xs'
            : 'bg-bg-elevated border-border-subtle'
        }`}
      >
        <div className="flex items-center justify-between">
          <span
            className={`text-[11px] font-mono font-bold uppercase tracking-wider ${
              isLight ? 'text-fg-secondary' : 'text-fg-secondary'
            }`}
          >
            Estimated CO₂ Storage
          </span>
          <div
            className={`p-2 rounded-lg border ${
              isLight
                ? 'bg-accent-muted text-accent border-border-subtle'
                : 'bg-emerald/10 text-emerald border-emerald/20'
            }`}
          >
            <CloudRain size={16} />
          </div>
        </div>
        <div
          className={`text-3xl font-extrabold font-mono tabular-nums tracking-tight mt-3 ${
            isLight ? 'text-fg-primary' : 'text-white'
          }`}
        >
          {showNumber(dashboardData.estimated_co2_storage_tCO2e)}{' '}
          <span className={`text-xs font-normal font-sans ${isLight ? 'text-fg-secondary' : 'text-fg-secondary'}`}>
            tCO₂e
          </span>
        </div>
        <div className={`text-xs mt-3 font-medium ${isLight ? 'text-fg-secondary' : 'text-fg-secondary'}`}>
          Estimated carbon stock as CO₂e; not a credit or a reduction
        </div>
      </div>

      {/* Forest Health Score Card */}
      <div
        className={`rounded-2xl p-6 relative border transition-all duration-200 hover:border-emerald/40 hover:-translate-y-0.5 ${
          isLight
            ? 'bg-white border-border-subtle shadow-xs'
            : 'bg-bg-elevated border-border-subtle'
        }`}
      >
        <div className="flex items-center justify-between">
          <span
            className={`text-[11px] font-mono font-bold uppercase tracking-wider ${
              isLight ? 'text-fg-secondary' : 'text-fg-secondary'
            }`}
          >
            Forest Health Score
          </span>
          <div
            className={`p-2 rounded-lg border ${
              isLight
                ? 'bg-accent-muted text-accent border-border-subtle'
                : 'bg-emerald/10 text-emerald border-emerald/20'
            }`}
          >
            <Activity size={16} />
          </div>
        </div>
        <div
          className={`text-3xl font-extrabold font-mono tabular-nums tracking-tight mt-3 ${
            isLight ? 'text-fg-primary' : 'text-white'
          }`}
        >
          {showValue(dashboardData.forest_health_score, (v) => `${v}%`)}
        </div>
        <div className={`text-xs mt-3 font-medium ${isLight ? 'text-fg-secondary' : 'text-fg-secondary'}`}>
          <span>Mean NDVI × 100 across analysed runs</span>
        </div>
      </div>

      {/* NDVI Card */}
      <div
        className={`rounded-2xl p-6 relative border transition-all duration-200 hover:border-emerald/40 hover:-translate-y-0.5 ${
          isLight
            ? 'bg-white border-border-subtle shadow-xs'
            : 'bg-bg-elevated border-border-subtle'
        }`}
      >
        <div className="flex items-center justify-between">
          <span
            className={`text-[11px] font-mono font-bold uppercase tracking-wider ${
              isLight ? 'text-fg-secondary' : 'text-fg-secondary'
            }`}
          >
            Vegetation Index (NDVI)
          </span>
          <div
            className={`p-2 rounded-lg border ${
              isLight
                ? 'bg-accent-muted text-accent border-border-subtle'
                : 'bg-emerald/10 text-emerald border-emerald/20'
            }`}
          >
            <Layers size={16} />
          </div>
        </div>
        <div
          className={`text-3xl font-extrabold font-mono tabular-nums tracking-tight mt-3 ${
            isLight ? 'text-fg-primary' : 'text-white'
          }`}
        >
          {showValue(dashboardData.vegetation_index_ndvi)}
        </div>
        <div className={`text-xs mt-3 font-medium ${isLight ? 'text-fg-secondary' : 'text-fg-secondary'}`}>
          <span className="font-mono tabular-nums">Mean NDVI reported by the server; source as declared per run</span>
        </div>
      </div>

      {/* Biomass Density Card */}
      <div
        className={`rounded-2xl p-6 relative border transition-all duration-200 hover:border-emerald/40 hover:-translate-y-0.5 ${
          isLight
            ? 'bg-white border-border-subtle shadow-xs'
            : 'bg-bg-elevated border-border-subtle'
        }`}
      >
        <div className="flex items-center justify-between">
          <span
            className={`text-[11px] font-mono font-bold uppercase tracking-wider ${
              isLight ? 'text-fg-secondary' : 'text-fg-secondary'
            }`}
          >
            Estimated Biomass
          </span>
          <div
            className={`p-2 rounded-lg border ${
              isLight
                ? 'bg-accent-muted text-accent border-border-subtle'
                : 'bg-emerald/10 text-emerald border-emerald/20'
            }`}
          >
            <Cpu size={16} />
          </div>
        </div>
        <div
          className={`text-3xl font-extrabold font-mono tabular-nums tracking-tight mt-3 ${
            isLight ? 'text-fg-primary' : 'text-white'
          }`}
        >
          {showValue(dashboardData.estimated_biomass_Mg_ha)}{' '}
          <span className={`text-xs font-normal font-sans ${isLight ? 'text-fg-secondary' : 'text-fg-secondary'}`}>
            Mg/ha
          </span>
        </div>
        <div className={`text-xs mt-3 font-medium ${isLight ? 'text-fg-secondary' : 'text-fg-secondary'}`}>
          Above-ground organic dry mass
        </div>
      </div>

      {/* Area Size Card */}
      <div
        className={`rounded-2xl p-6 relative border transition-all duration-200 hover:border-emerald/40 hover:-translate-y-0.5 ${
          isLight
            ? 'bg-white border-border-subtle shadow-xs'
            : 'bg-bg-elevated border-border-subtle'
        }`}
      >
        <div className="flex items-center justify-between">
          <span
            className={`text-[11px] font-mono font-bold uppercase tracking-wider ${
              isLight ? 'text-fg-secondary' : 'text-fg-secondary'
            }`}
          >
            Total Monitored Area
          </span>
          <div
            className={`p-2 rounded-lg border ${
              isLight
                ? 'bg-accent-muted text-accent border-border-subtle'
                : 'bg-emerald/10 text-emerald border-emerald/20'
            }`}
          >
            <Navigation size={16} />
          </div>
        </div>
        <div
          className={`text-3xl font-extrabold font-mono tabular-nums tracking-tight mt-3 ${
            isLight ? 'text-fg-primary' : 'text-white'
          }`}
        >
          {showNumber(dashboardData.total_area_size_ha)}{' '}
          <span className={`text-xs font-normal font-sans ${isLight ? 'text-fg-secondary' : 'text-fg-secondary'}`}>
            ha
          </span>
        </div>
        <div className={`text-xs mt-3 font-medium ${isLight ? 'text-fg-secondary' : 'text-fg-secondary'}`}>
          Aggregated boundary polygon size
        </div>
      </div>

      {/* Confidence Score Card */}
      <div
        className={`rounded-2xl p-6 relative border transition-all duration-200 hover:border-emerald/40 hover:-translate-y-0.5 ${
          isLight
            ? 'bg-white border-border-subtle shadow-xs'
            : 'bg-bg-elevated border-border-subtle'
        }`}
      >
        <div className="flex items-center justify-between">
          <span
            className={`text-[11px] font-mono font-bold uppercase tracking-wider ${
              isLight ? 'text-fg-secondary' : 'text-fg-secondary'
            }`}
          >
            Model Confidence
          </span>
          <div
            className={`p-2 rounded-lg border ${
              isLight
                ? 'bg-accent-muted text-accent border-border-subtle'
                : 'bg-emerald/10 text-emerald border-emerald/20'
            }`}
          >
            <CheckCircle size={16} />
          </div>
        </div>
        <div
          className={`text-3xl font-extrabold font-mono tabular-nums tracking-tight mt-3 ${
            isLight ? 'text-fg-primary' : 'text-white'
          }`}
        >
          {showValue(dashboardData.confidence_score, (v) => `${(v * 100).toFixed(0)}%`)}
        </div>
        <div className="text-xs font-medium text-emerald mt-3 flex items-center space-x-1.5">
          <Check size={13} />
          <span>Cloud-cover heuristic, not a calibrated confidence</span>
        </div>
      </div>

      {/* Latest Analysis Card */}
      <div
        className={`rounded-2xl p-6 relative border transition-all duration-200 hover:border-emerald/40 hover:-translate-y-0.5 ${
          isLight
            ? 'bg-white border-border-subtle shadow-xs'
            : 'bg-bg-elevated border-border-subtle'
        }`}
      >
        <div className="flex items-center justify-between">
          <span
            className={`text-[11px] font-mono font-bold uppercase tracking-wider ${
              isLight ? 'text-fg-secondary' : 'text-fg-secondary'
            }`}
          >
            Last Analysis Run
          </span>
          <div
            className={`p-2 rounded-lg border ${
              isLight
                ? 'bg-accent-muted text-accent border-border-subtle'
                : 'bg-emerald/10 text-emerald border-emerald/20'
            }`}
          >
            <Calendar size={16} />
          </div>
        </div>
        <div
          className={`text-2xl font-bold font-mono tabular-nums tracking-tight mt-3.5 ${
            isLight ? 'text-fg-primary' : 'text-white'
          }`}
        >
          {dashboardData.last_analysis_date || 'Not recorded'}
        </div>
        <div className={`text-xs mt-3 font-mono ${isLight ? 'text-fg-secondary' : 'text-fg-secondary'}`}>
          Pass: {dashboardData.latest_satellite_date || 'Not recorded'}
        </div>
      </div>
    </>
  );
}

export default BiomassStatCards;
