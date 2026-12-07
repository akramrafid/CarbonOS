import React, { useState } from 'react';
import {
  CheckCircle2,
  Eye,
  KeyRound,
  Lock,
  MessageSquarePlus,
  ShieldAlert
} from 'lucide-react';
import { Card } from '../../../../components/ui/Card';
import { Button } from '../../../../components/ui/Button';
import { DataProvenanceBadge } from '../../../../components/ui/DataProvenanceBadge';

const API_BASE = import.meta.env.VITE_CARBON_API_URL || import.meta.env.VITE_API_URL || '';

export function VvbAuditPortalCard({ isBn = false }) {
  const [vvbToken, setVvbToken] = useState('');
  const [auditPack, setAuditPack] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [commentType, setCommentType] = useState('CAR');
  const [commentBody, setCommentBody] = useState('');
  const [commentStatus, setCommentStatus] = useState('');

  const handleLoadPack = async (e) => {
    e.preventDefault();
    const cleaned = vvbToken.trim();
    if (!cleaned.startsWith('vvb_')) {
      setError('Enter a valid time-boxed VVB read-only token (starts with vvb_).');
      return;
    }
    setLoading(true);
    setError('');
    setCommentStatus('');
    try {
      const resp = await fetch(`${API_BASE}/api/dmrv/v2/vvb/audit-pack`, {
        method: 'GET',
        headers: { 'X-VVB-Token': cleaned }
      });
      const data = await resp.json().catch(() => ({}));
      if (!resp.ok) {
        setAuditPack(null);
        setError(data.detail || `Access denied (HTTP ${resp.status}).`);
      } else {
        setAuditPack(data);
      }
    } catch {
      setAuditPack(null);
      setError('Inference API unreachable. Start the dMRV backend service to load live VVB audit packs.');
    } finally {
      setLoading(false);
    }
  };

  const handleSubmitComment = async (e) => {
    e.preventDefault();
    const periodId = auditPack?.monitoring_periods?.[0]?.period_id;
    if (!periodId || !commentBody.trim()) return;
    setCommentStatus('');
    try {
      const resp = await fetch(`${API_BASE}/api/dmrv/v2/vvb/comments`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-VVB-Token': vvbToken.trim()
        },
        body: JSON.stringify({
          period_id: periodId,
          comment_type: commentType,
          body: commentBody.trim()
        })
      });
      if (!resp.ok) {
        const d = await resp.json().catch(() => ({}));
        setCommentStatus(`Error: ${d.detail || resp.status}`);
        return;
      }
      setCommentBody('');
      setCommentStatus('Immutable VVB audit comment recorded.');
      // Refresh pack to display newly appended comment
      await handleLoadPack({ preventDefault: () => {} });
    } catch {
      setCommentStatus('Could not reach backend to record comment.');
    }
  };

  return (
    <Card className="rounded-2xl p-5 border border-border-subtle bg-bg-elevated space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2 pb-3 border-b border-border-subtle">
        <div className="flex items-center gap-2">
          <Eye className="w-4 h-4 text-emerald" aria-hidden="true" />
          <div>
            <h2 className="text-sm font-bold text-fg-primary">
              {isBn
                ? 'ভিভিবি (VVB) রিড-অনলি অডিট পোর্টাল'
                : 'Independent VVB Read-Only Audit Portal (/api/dmrv/v2/vvb)'}
            </h2>
            <p className="text-[11px] text-fg-secondary">
              Time-boxed, SHA-256-hashed reviewer grants. VVBs inspect locked period hashes, evidence integrity, and append CAR/CL/FAR findings without mutating project data.
            </p>
          </div>
        </div>
        <DataProvenanceBadge status="LIVE" label="VVB READ-ONLY API" />
      </div>

      <form onSubmit={handleLoadPack} className="flex flex-col sm:flex-row gap-2.5">
        <div className="relative flex-1">
          <KeyRound className="w-4 h-4 text-fg-muted absolute left-3 top-1/2 -translate-y-1/2" aria-hidden="true" />
          <input
            type="password"
            value={vvbToken}
            onChange={(e) => setVvbToken(e.target.value)}
            placeholder="Paste scoped X-VVB-Token (vvb_...)"
            aria-label="VVB read-only access token"
            className="w-full h-10 pl-9 pr-3 rounded-xl border border-border-subtle bg-bg-surface text-xs font-mono text-fg-primary"
          />
        </div>
        <Button type="submit" variant="primary" size="sm" loading={loading}>
          Open Read-Only Audit Pack
        </Button>
      </form>

      {error && (
        <div className="p-3 rounded-xl border border-amber-500/30 bg-amber-500/10 text-xs text-amber-700 dark:text-amber-300 flex items-center gap-2">
          <ShieldAlert className="w-4 h-4 shrink-0" aria-hidden="true" />
          <span>{error}</span>
        </div>
      )}

      {auditPack && (
        <div className="space-y-4 pt-2">
          <div className="p-3.5 rounded-xl border border-emerald/25 bg-emerald/10 flex flex-wrap items-center justify-between gap-2 text-xs">
            <div>
              <span className="font-bold text-fg-primary block">
                {auditPack.project?.project_name} ({auditPack.project?.methodology_code})
              </span>
              <span className="font-mono text-[11px] text-fg-secondary">
                Grant: {auditPack.grant?.vvb_organization} · Expires {auditPack.grant?.expires_at?.slice(0, 10)}
              </span>
            </div>
            <span className="font-mono text-[10px] font-bold px-2.5 py-1 rounded-lg border border-border-subtle bg-bg-surface text-fg-secondary">
              {auditPack.verification_notice}
            </span>
          </div>

          {(auditPack.monitoring_periods || []).map((p) => (
            <div key={p.period_id} className="p-4 rounded-xl border border-border-subtle bg-bg-surface space-y-2.5 text-xs">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="font-bold text-fg-primary font-mono">
                  Period #{p.period_index} (Rev {p.revision_number}) · {p.start_date} to {p.end_date}
                </span>
                <span className="font-mono text-[10px] px-2 py-0.5 rounded bg-bg-elevated border border-border-subtle text-emerald">
                  {p.state}
                </span>
              </div>
              <div className="font-mono text-[11px] text-fg-secondary flex items-center gap-1.5 break-all">
                <Lock className="w-3.5 h-3.5 text-emerald shrink-0" aria-hidden="true" />
                <span>Lock SHA-256: {p.locked_sha256 || 'Not yet locked'}</span>
              </div>
              <div className="text-[11px] text-fg-secondary">
                Evidence artifacts: <strong className="text-fg-primary font-mono">{(p.evidence || []).length}</strong> ·{' '}
                All SHA-256 intact:{' '}
                <strong className="text-emerald font-mono">
                  {(p.evidence || []).every((e) => e.integrity_check?.intact) ? 'YES' : 'TAMPER WARNING'}
                </strong>
              </div>
            </div>
          ))}

          <form onSubmit={handleSubmitComment} className="p-3.5 rounded-xl border border-border-subtle bg-bg-surface space-y-2.5 text-xs">
            <div className="flex items-center gap-2 font-bold text-fg-primary">
              <MessageSquarePlus className="w-4 h-4 text-emerald" aria-hidden="true" />
              <span>Append Immutable VVB Finding (CAR / CL / FAR)</span>
            </div>
            <div className="flex flex-col sm:flex-row gap-2">
              <select
                value={commentType}
                onChange={(e) => setCommentType(e.target.value)}
                aria-label="VVB finding type"
                className="h-10 px-3 rounded-xl border border-border-subtle bg-bg-elevated font-mono text-fg-primary"
              >
                <option value="CAR">CAR (Corrective Action)</option>
                <option value="CL">CL (Clarification)</option>
                <option value="FAR">FAR (Forward Action)</option>
                <option value="OBSERVATION">OBSERVATION</option>
              </select>
              <input
                type="text"
                value={commentBody}
                onChange={(e) => setCommentBody(e.target.value)}
                placeholder="Enter auditable VVB review observation..."
                aria-label="VVB review finding text"
                className="flex-1 h-10 px-3 rounded-xl border border-border-subtle bg-bg-elevated text-fg-primary"
              />
              <Button type="submit" variant="secondary" size="sm">
                Log Finding
              </Button>
            </div>
            {commentStatus && (
              <div className="flex items-center gap-1.5 text-[11px] font-mono text-emerald">
                <CheckCircle2 className="w-3.5 h-3.5 shrink-0" aria-hidden="true" />
                <span>{commentStatus}</span>
              </div>
            )}
          </form>
        </div>
      )}
    </Card>
  );
}

export default VvbAuditPortalCard;
