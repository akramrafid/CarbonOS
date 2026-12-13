import React, { useState } from 'react';
import {
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  HelpCircle,
  ListChecks
} from '@/components/ui/icons';
import { Card } from '../../../../components/ui/Card';
import { DataProvenanceBadge } from '../../../../components/ui/DataProvenanceBadge';

const GAP_MATRIX = [
  {
    stream: 'Satellite (S2 Optical + S1 SAR)',
    built: 'STAC & GEE ingestion pipeline, cloud masking, NDVI/EVI/SAR backscatter, AOI overlap check',
    needed: 'Ground validation plots & multi-epoch baseline verification',
    demoStatus: 'LIVE',
    roadmap: 'Automated periodic monitoring composites'
  },
  {
    stream: 'Drone (RGB / Multispectral / LiDAR)',
    built: 'COG ingestion schema, CHM = DSM - DTM spec & GCP RMSE <= 5 cm gate',
    needed: 'CAAB/Forest Dept flight clearance & field drone partner dataset',
    demoStatus: 'SIMULATED',
    roadmap: 'Pilot baseline & annual survival flights'
  },
  {
    stream: 'Field Plot Inventory',
    built: 'Offline plot form prototype, DBH/species/GPS validation & 5-10% QA audit rule',
    needed: 'Real permanent sample plot measurements with Forest Dept teams',
    demoStatus: 'MOCK',
    roadmap: 'Pilot stratum plot inventory (90% CI, +/-10% precision)'
  },
  {
    stream: 'Soil Core & Lab Analysis',
    built: 'Depth-wise core template (0-100 cm), QR chain-of-custody & SOC = BD x depth x C%',
    needed: 'ISO 17025 lab MoU (BCSIR / SRDI / University) & physical core reports',
    demoStatus: 'SIMULATED',
    roadmap: 'Accredited lab API / signed CSV import'
  },
  {
    stream: 'Biochar Traceability (VM0044 / Puro)',
    built: 'Serial batch data model & fail-closed H/C_org <= 0.70 permanence gate',
    needed: 'Partner pyrolysis kiln telemetry, weighbridge logs & lab certs',
    demoStatus: 'MOCK',
    roadmap: 'Boichitra CHT live pilot rollout'
  },
  {
    stream: 'Legal, Land Tenure & Safeguards',
    built: 'Structured FPIC, benefit-sharing & AOI double-counting overlap checklist',
    needed: 'Government land tenure confirmation, stakeholder consultation & MoU',
    demoStatus: 'ROADMAP',
    roadmap: 'Formal Forest Dept / CHT Headman sign-off workflow'
  },
  {
    stream: 'Baseline, Additionality & VVB Export',
    built: 'Synthetic control counterfactual, Monte Carlo uncertainty, SHA-256 ledger, Draft PDF/JSON/JCM/BTR',
    needed: 'Methodology-specific full PDD & accredited VVB third-party audit',
    demoStatus: 'ROADMAP',
    roadmap: 'Read-only VVB portal & formal registry submission'
  }
];

const OFFICIAL_QA = [
  {
    q: 'Who owns the land, carbon rights, and data?',
    a: 'Land ownership stays 100% with the Government / Forest Department (or verified CHT holders). CarbonZero provides the digital MRV infrastructure; raw data stays tenant-isolated with auditable read-only access for Forest Dept and VVBs.'
  },
  {
    q: 'Are any carbon credit numbers shown today already verified?',
    a: 'No. Every estimate in this demo is labeled LIVE (Pending VVB), SIMULATED (Illustrative), MOCK, or ROADMAP. Credits are only issuable after real field plots, multi-epoch deltas, and independent VVB validation/verification.'
  },
  {
    q: 'Why show both ARR (VM0047) and Mangrove (VM0033) on one platform?',
    a: 'The core audit spine (AOI, satellite, provenance, uncertainty, VVB dossier) is identical. Only the soil core depth (30 cm vs 100 cm+), hydrology/salinity CH4-N2O rules, and allometry (Chave 2014 vs Komiyama) switch by profile.'
  },
  {
    q: 'How is AI kept honest and auditable for VVBs?',
    a: 'Carbon accounting equations are 100% deterministic. AI only supports biomass upscaling, crown detection, and QA anomaly flagging — always with spatial cross-validation, confidence intervals, and mandatory human expert sign-off.'
  },
  {
    q: 'What is our specific ask from the Forest Department for Phase 1?',
    a: '(1) Designate one pilot site (ARR or Mangrove), (2) joint collaboration on field plot measurement & historical inventory access, and (3) guidance on flight/sampling permits and benefit-sharing governance.'
  }
];

export function ReadinessChecklistPanel({ isBn = false }) {
  const [openQaIdx, setOpenQaIdx] = useState(0);

  return (
    <div className="space-y-5">
      <Card className="rounded-2xl p-5 border border-border-subtle bg-bg-elevated space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2 pb-3 border-b border-border-subtle">
          <div className="flex items-center gap-2">
            <ListChecks className="w-5 h-5 text-emerald" aria-hidden="true" />
            <div>
              <h2 className="text-base font-bold text-fg-primary">
                {isBn ? 'প্রস্তুতি ও গ্যাপ অ্যানালাইসিস চেকলিস্ট' : 'Honest Readiness & Gap Analysis Checklist'}
              </h2>
              <p className="text-xs text-fg-secondary">
                Transparent breakdown of what is built today vs. what field, lab, and institutional inputs are needed for VVB-auditable issuance.
              </p>
            </div>
          </div>
          <span className="font-mono text-[11px] px-2.5 py-1 rounded-lg border border-border-subtle bg-bg-surface text-fg-secondary">
            Screen #10 · Forest Dept Demo Ask
          </span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-border-subtle text-[10px] uppercase tracking-wider text-fg-secondary">
                <th className="pb-2.5 pr-3">Data Stream</th>
                <th className="pb-2.5 pr-3">Demo Tag</th>
                <th className="pb-2.5 pr-3">Built Today</th>
                <th className="pb-2.5 pr-3">Needed for Pilot</th>
                <th className="pb-2.5">Pilot Roadmap</th>
              </tr>
            </thead>
            <tbody>
              {GAP_MATRIX.map((row) => (
                <tr key={row.stream} className="border-b border-border-subtle/60 align-top">
                  <td className="py-3 pr-3 font-bold text-fg-primary whitespace-nowrap">{row.stream}</td>
                  <td className="py-3 pr-3">
                    <DataProvenanceBadge status={row.demoStatus} />
                  </td>
                  <td className="py-3 pr-3 text-fg-secondary">{row.built}</td>
                  <td className="py-3 pr-3 text-fg-primary font-medium">{row.needed}</td>
                  <td className="py-3 text-fg-secondary">{row.roadmap}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>

      {/* Anticipated Forest Official Q&A */}
      <Card className="rounded-2xl p-5 border border-border-subtle bg-bg-elevated space-y-3">
        <div className="flex items-center gap-2 pb-2 border-b border-border-subtle">
          <HelpCircle className="w-4 h-4 text-emerald" aria-hidden="true" />
          <h3 className="text-sm font-bold text-fg-primary">
            {isBn ? 'বন কর্মকর্তাদের সম্ভাব্য প্রশ্ন ও উত্তর' : 'Anticipated Reviewer & Forest Department Q&A'}
          </h3>
        </div>

        <div className="space-y-2">
          {OFFICIAL_QA.map((item, idx) => {
            const open = openQaIdx === idx;
            return (
              <div key={item.q} className="rounded-xl border border-border-subtle bg-bg-surface overflow-hidden">
                <button
                  type="button"
                  aria-expanded={open}
                  onClick={() => setOpenQaIdx(open ? -1 : idx)}
                  className="w-full px-4 py-3 text-left flex items-center justify-between gap-3 text-xs font-semibold text-fg-primary hover:bg-bg-elevated transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent"
                >
                  <span className="flex items-center gap-2">
                    <CheckCircle2 className="w-3.5 h-3.5 text-emerald shrink-0" aria-hidden="true" />
                    <span>{item.q}</span>
                  </span>
                  {open ? (
                    <ChevronUp className="w-4 h-4 text-fg-muted shrink-0" aria-hidden="true" />
                  ) : (
                    <ChevronDown className="w-4 h-4 text-fg-muted shrink-0" aria-hidden="true" />
                  )}
                </button>
                {open && (
                  <div className="px-4 pb-3.5 pt-1 text-xs text-fg-secondary leading-relaxed border-t border-border-subtle/60">
                    {item.a}
                  </div>
                )}
              </div>
            );
          })}
        </div>
      </Card>
    </div>
  );
}

export default ReadinessChecklistPanel;
