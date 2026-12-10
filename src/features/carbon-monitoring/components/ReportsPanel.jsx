import React from 'react';
import {
  FileText,
  Download,
  ExternalLink,
  ShieldCheck,
  CheckCircle,
  FileCheck,
  Lock,
  Database
} from '@/components/ui/icons';
import { Button } from '../../../components/ui/Button';
import { DataProvenanceBadge, IllustrativeDataWatermark } from '../../../components/ui/DataProvenanceBadge';
import { VvbAuditPortalCard } from './vvb/VvbAuditPortalCard';

export function ReportsPanel(props) {
  const {
    isLight,
    isBn,
    t,
    analysisHistory = [],
    selectedJob,
    setSelectedJob,
    triggerReportDownload,
    triggerDossierDownload,
    setActiveTab,
    loadingHistory = false,
    handleVerifyChain = () => {},
    verifyingLedger = false
  } = props;

  return (
    <div className="space-y-5">
      <IllustrativeDataWatermark
        status="ROADMAP"
        title={
          isBn
            ? 'অডিট ট্রেইল ও খসড়া PDD/MR এক্সপোর্ট (ROADMAP / DRAFT)'
            : 'Audit Trail, Evidence Pack & Draft PDD/MR Export — ROADMAP (Draft Downloads Active)'
        }
        description={
          isBn
            ? 'নিচের PDF/JSON/CSV ডাউনলোডগুলো খসড়া অডিট ডসিয়ার। প্রতিটি সংখ্যার raw ডেটা লিঙ্কেজ, ডকুমেন্ট ভার্সনিং এবং VVB read-only পোর্টাল পূর্ণ পাইলট ডেটার সাথে যুক্ত হবে।'
            : 'Draft PDF, JSON, and CSV exports below reflect recorded analysis jobs with SHA-256 chain verification. Full VVB read-only portal, PDD templates, and clickable raw-artifact evidence packs are scheduled for Phase P2.'
        }
        sourceNote="SHA-256 Immutable Ledger · Draft Export Only (Not Issued Carbon Credits)"
      />
      <div className={`border rounded-3xl p-6 transition-all ${
          isLight ? 'bg-white border-border-subtle shadow-xs' : 'bg-bg-elevated border-border-subtle'
        }`}>
          <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 mb-6">
            <div>
              <h2 className={`text-2xl font-bold font-sans flex items-center space-x-2 ${
                isLight ? 'text-fg-primary' : 'text-white'
              }`}>
                <FileText className="text-emerald" size={24} />
                <span>{isBn ? 'ডিজিটাল এমআরভি এবং ভিভিবি অডিট ওয়ার্কস্পেস' : 'Digital dMRV & VVB Audit Workspace'}</span>
              </h2>
              <p className={`text-xs mt-1 ${isLight ? 'text-fg-secondary' : 'text-mist'}`}>
                {isBn 
                  ? 'ভেরা VM0047 v1.0 ও VM0048 অনুসারে মডেল করা (যাচাই করা হয়নি) মাল্টি-পুল কার্বন স্টক, ডায়নামিক সিন্থেটিক বেসলাইন এবং SHA-256 লেজার অডিট ডসিয়ার।'
                  : 'Multi-pool carbon stocks modelled on Verra VM0047 v1.0 & VM0048 (not validated), dynamic synthetic baselines, and SHA-256 ledger audit dossiers.'}
              </p>
            </div>
            
            <div className="flex items-center space-x-3 self-start md:self-auto">
              <span className={`inline-flex items-center space-x-1.5 px-3 py-1.5 rounded-xl border text-[11px] font-mono ${
                isLight ? 'bg-bg-canvas border-border-subtle text-fg-primary' : 'bg-white/5 border-white/10 text-white'
              }`}>
                <Database size={12} className="text-emerald" />
                <span>{analysisHistory.length} Recorded Blocks</span>
              </span>
              <Button 
                variant="secondary"
                size="sm"
                onClick={typeof handleVerifyChain === 'function' ? handleVerifyChain : undefined}
                loading={typeof verifyingLedger !== 'undefined' ? verifyingLedger : false}
                leftIcon={<Lock size={12} />}
                className="text-xs font-semibold"
                title="Verify cryptographic SHA-256 block succession"
              >
                <span>{typeof verifyingLedger !== 'undefined' && verifyingLedger ? 'Verifying...' : 'Verify Cryptographic Chain'}</span>
              </Button>
            </div>
          </div>

          {loadingHistory ? (
            <div className="space-y-4">
              {Array(3).fill(0).map((_, i) => (
                <div key={i} className={`h-16 rounded-xl animate-pulse ${isLight ? 'bg-bg-muted' : 'bg-white/5'}`}></div>
              ))}
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className={`border-b text-[10px] uppercase tracking-wider font-bold ${
                    isLight ? 'border-border-subtle text-fg-secondary' : 'border-white/10 text-mist'
                  }`}>
                    <th className="pb-4">Job & Ledger ID</th>
                    <th className="pb-4">Project & Stratum</th>
                    <th className="pb-4">Date Run</th>
                    <th className="pb-4">Forest Area</th>
                    <th className="pb-4">Multi-Pool Stock</th>
                    <th className="pb-4">Baseline Additionality</th>
                    <th className="pb-4">Draft Net Est. (Unverified)</th>
                    <th className="pb-4 text-right">Audit & Export Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {analysisHistory.length > 0 ? (
                    analysisHistory.map((job) => {
                      // Centroid and location name extractor helper
                      let lat = 22.1500;
                      let lng = 89.5000;
                      let locationName = job.project_name || "Bangladesh Carbon Project";

                      if (job.polygon_geojson) {
                        try {
                          const poly = typeof job.polygon_geojson === 'string' 
                            ? JSON.parse(job.polygon_geojson) 
                            : job.polygon_geojson;
                          
                          let coords = [];
                          if (poly.type === "Polygon") {
                            coords = poly.coordinates[0];
                          } else if (poly.type === "Feature") {
                            coords = poly.geometry.coordinates[0];
                          }

                          if (coords && coords.length > 0) {
                            const sumLng = coords.reduce((sum, c) => sum + c[0], 0);
                            const sumLat = coords.reduce((sum, c) => sum + c[1], 0);
                            lat = sumLat / coords.length;
                            lng = sumLng / coords.length;

                            if (!job.project_name) {
                              const isNearSundarbans = lat >= 21.5 && lat <= 22.6 && lng >= 89.0 && lng <= 90.0;
                              const isNearHillTracts = lat >= 21.5 && lat <= 23.8 && lng >= 91.5 && lng <= 92.8;

                              if (isNearSundarbans) {
                                locationName = "Sundarbans Delta Mangrove Restoration";
                              } else if (isNearHillTracts) {
                                locationName = "Chittagong Hill Tracts Reserve";
                              } else {
                                if (lat > 25.0) locationName = "Rangpur Agroforestry Carbon Project";
                                else if (lat > 24.0 && lng < 90.0) locationName = "Rajshahi Afforestation Block";
                                else if (lat > 24.0 && lng >= 90.0) locationName = "Sylhet Lowland Rainforest Block";
                                else if (lat < 22.2) locationName = "Barishal Coastal Greenbelt";
                                else locationName = "Dhaka Peri-Urban Forest Corridor";
                              }
                            }
                          }
                        } catch (e) {
                          console.error(e);
                        }
                      }

                      const stratum = job.result?.forest_stratum || 'UNSPECIFIED_STRATUM';
                      const agb = job.result?.carbon_agb_tc_ha ?? job.result?.estimated_carbon ?? null;
                      const bgb = job.result?.carbon_bgb_tc_ha ?? null;
                      const soc = job.result?.carbon_soc_tc_ha ?? null;
                      // A total needs every pool; a missing pool makes the total unknown, not a partial sum.
                      const totalPools = agb !== null && bgb !== null && soc !== null
                        ? Number((agb + bgb + soc).toFixed(1))
                        : null;

                      const counterfactual = job.baseline?.counterfactual_carbon_tc_ha ?? null;
                      const additionalityStock =
                        agb !== null && counterfactual !== null
                          ? Number((agb - counterfactual).toFixed(1))
                          : null;
                      const netCreditable =
                        job.baseline?.net_creditable_tco2e ??
                        job.result?.conservative_creditable_tco2e ??
                        null;
                      const hashDigest = job.provenance?.sha256_hash || job.provenance?.record_hash || job.provenance_hash || null;
                      const rme = job.result?.relative_margin_of_error ?? null;
                      const isLiveRow = job.eo_pixel_verified === true;

                      return (
                        <tr key={job.id} className={`border-b transition-colors ${
                          isLight ? 'border-border-subtle hover:bg-bg-canvas' : 'border-white/5 hover:bg-white/5'
                        }`}>
                          <td className="py-4">
                            <div className="font-mono font-bold text-emerald text-xs">{job.id.slice(0, 10).toUpperCase()}</div>
                            <div className="flex items-center space-x-1 mt-0.5" title={hashDigest || 'No provenance hash recorded'}>
                              <Lock size={10} className="text-emerald shrink-0" />
                              <span className={`font-mono text-[10px] truncate max-w-[100px] ${isLight ? 'text-fg-secondary' : 'text-mist'}`}>
                                {hashDigest ? `${hashDigest.slice(0, 8)}...` : 'Unrecorded'}
                              </span>
                            </div>
                            <div className="mt-1">
                              <DataProvenanceBadge status={isLiveRow ? 'LIVE' : 'SIMULATED'} />
                            </div>
                          </td>

                          <td className="py-4">
                            <div className={`font-bold ${isLight ? 'text-fg-primary' : 'text-white'}`}>{locationName}</div>
                            <div className="flex items-center space-x-1.5 mt-1">
                              <span className={`text-[9px] px-1.5 py-0.5 rounded font-mono font-semibold uppercase ${
                                stratum.includes('MANGROVE') 
                                  ? 'bg-emerald/15 text-emerald border border-emerald/30' 
                                  : 'bg-cyan-500/15 text-cyan-400 border border-cyan-500/30'
                              }`}>
                                {stratum.replace(/_/g, ' ')}
                              </span>
                              <span className={`font-mono text-[10px] ${isLight ? 'text-fg-secondary' : 'text-mist'}`}>
                                {lat.toFixed(3)}°N, {lng.toFixed(3)}°E
                              </span>
                            </div>
                          </td>

                          <td className={`py-4 font-mono text-xs ${isLight ? 'text-fg-secondary' : 'text-mist'}`}>
                            {new Date(job.created_at).toLocaleDateString()}
                          </td>

                          <td className="py-4">
                            <span className={`font-bold font-mono text-xs ${isLight ? 'text-fg-primary' : 'text-white'}`}>
                              {typeof job.result?.forest_area_ha === 'number' ? job.result.forest_area_ha.toFixed(1) : '—'} ha
                            </span>
                            <span className="block text-[10px] font-mono text-emerald mt-0.5">
                              NDVI {typeof job.result?.avg_ndvi === 'number' ? job.result.avg_ndvi.toFixed(3) : '—'}
                            </span>
                          </td>

                          <td className="py-4">
                            <div className={`font-bold font-mono tabular-nums text-xs ${isLight ? 'text-fg-primary' : 'text-white'}`}>
                              {totalPools !== null ? totalPools : '—'} <span className={`text-[10px] font-normal ${isLight ? 'text-fg-secondary' : 'text-mist'}`}>tC/ha</span>
                            </div>
                            <div className={`text-[9px] font-mono tabular-nums mt-0.5 ${isLight ? 'text-fg-secondary' : 'text-mist'}`}>
                              AGB {agb ?? '—'} · BGB {bgb ?? '—'} · SOC {soc ?? '—'}
                            </div>
                          </td>

                          <td className="py-4">
                            <div className="flex items-center space-x-1">
                              <span className="font-bold font-mono tabular-nums text-xs text-emerald">
                                {additionalityStock !== null ? `${additionalityStock > 0 ? '+' : ''}${additionalityStock}` : '—'}
                              </span>
                              <span className={`text-[10px] font-mono ${isLight ? 'text-fg-secondary' : 'text-mist'}`}>tC/ha</span>
                            </div>
                            <div className={`text-[9px] font-mono tabular-nums mt-0.5 ${isLight ? 'text-fg-secondary' : 'text-mist'}`}>
                              Base: {counterfactual !== null ? `${counterfactual} tC/ha` : 'Not computed'}
                            </div>
                          </td>

                          <td className="py-4">
                            <div className={`font-bold font-mono tabular-nums text-xs ${isLight ? 'text-fg-primary' : 'text-white'}`}>
                              {netCreditable !== null ? netCreditable.toLocaleString() : '—'} <span className="text-[10px] text-emerald font-semibold">tCO₂e</span>
                            </div>
                            <div className={`text-[9px] font-mono tabular-nums mt-0.5 ${isLight ? 'text-fg-secondary' : 'text-mist'}`}>
                              Draft · RME: {rme !== null ? `${rme}%` : '—'}
                            </div>
                          </td>

                          <td className="py-4">
                            <div className="flex items-center justify-end space-x-1.5 flex-wrap gap-y-1">
                              <Button 
                                variant="secondary"
                                size="sm"
                                onClick={() => {
                                  setSelectedJob(job);
                                  setActiveTab('verra_audit');
                                }}
                                leftIcon={<ShieldCheck size={12} />}
                                className="font-semibold text-[11px]"
                                title="Open Verra VM0047 VVB Audit Inspector"
                              >
                                Audit Inspector
                              </Button>

                              <Button 
                                variant="secondary"
                                size="sm"
                                onClick={() => triggerDossierDownload(job.id, 'pdf')}
                                leftIcon={<FileCheck size={12} />}
                                className="font-semibold text-[11px]"
                                title="Download VM0047-format audit dossier PDF (draft)"
                              >
                                VM0047 Dossier
                              </Button>

                              <Button 
                                variant="ghost"
                                size="sm"
                                onClick={() => triggerDossierDownload(job.id, 'json')}
                                leftIcon={<Download size={10} />}
                                className="font-bold text-[10px]"
                                title="Download Machine-Readable JSON Telemetry"
                              >
                                JSON
                              </Button>

                              <Button 
                                variant="ghost"
                                size="sm"
                                onClick={() => triggerReportDownload(job.id, 'csv')}
                                className="font-bold text-[10px]"
                                title="Download CSV Log"
                              >
                                CSV
                              </Button>
                            </div>
                          </td>
                        </tr>
                      );
                    })
                  ) : (
                    <tr>
                      <td colSpan={8} className={`text-center py-12 ${isLight ? 'text-fg-secondary' : 'text-mist'}`}>
                        No satellite monitoring analyses found in the historical registry database.
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          )}
        </div>
      <VvbAuditPortalCard isBn={isBn} />
    </div>
  );
}

export default ReportsPanel;
