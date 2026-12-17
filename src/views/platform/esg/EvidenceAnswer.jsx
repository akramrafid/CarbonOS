import { useRef, useState } from 'react';
import Link from 'next/link';
import { useTranslation } from 'react-i18next';
import { esgGet } from '../../../lib/esgApi';
import { buildEvidenceRecord, downloadEvidenceRecord } from '../../../lib/evidenceRecord';
import { Button, Notice, useAction } from './ui';

const NUMERIC_STATUS_TONE = {
  resolved_cell: 'border-emerald-500/40 bg-emerald-500/10 text-emerald-800 dark:text-emerald-300',
  source_only_unresolved: 'border-amber-500/40 bg-amber-500/10 text-amber-800 dark:text-amber-300',
  missing_value: 'border-amber-500/40 bg-amber-500/10 text-amber-800 dark:text-amber-300',
  ambiguous: 'border-amber-500/40 bg-amber-500/10 text-amber-800 dark:text-amber-300',
};

/** Provenance of a number quoted from a verified source table cell; nothing here is computed. */
function CellProvenance({ cell, t }) {
  const row = cell.row_group ? `${cell.row_group} / ${cell.row_label}` : cell.row_label;
  const flag =
    cell.qualifier === 'r'
      ? t('workspace.copilot.cell.flagR', 'r — revised since the 1996 Guidelines')
      : cell.qualifier === 'n'
        ? t('workspace.copilot.cell.flagN', 'n — new since the 1996 Guidelines')
        : null;
  const rows = [
    [t('workspace.copilot.cell.table', 'Table'), `${cell.table_id}${cell.page ? ` · ${t('workspace.copilot.cell.page', 'Page')} ${cell.page}` : ''}`],
    [t('workspace.copilot.cell.row', 'Row'), row],
    [t('workspace.copilot.cell.column', 'Column'), cell.column_header],
    [t('workspace.copilot.cell.value', 'Value as printed'), cell.raw_value],
    [t('workspace.copilot.cell.unit', 'Unit'), cell.unit || t('workspace.copilot.cell.unitNone', 'dimensionless')],
  ];
  if (flag) rows.push([t('workspace.copilot.cell.flag', 'Revision flag'), flag]);
  return (
    <dl
      data-table-cell
      aria-label={t('workspace.copilot.cell.heading', 'Source cell')}
      className="mt-2 grid grid-cols-[auto_1fr] gap-x-3 gap-y-1 rounded border border-border-subtle p-2 text-[11px]"
    >
      {rows.map(([label, value]) => (
        <div key={label} className="contents">
          <dt className="text-fg-secondary">{label}</dt>
          <dd className="break-words font-mono text-fg-primary">{value}</dd>
        </div>
      ))}
      {cell.demo && (
        <dd className="col-span-2 text-amber-800 dark:text-amber-300">
          {t('workspace.copilot.cell.demo', 'Demo fixture value, not an authoritative factor')}
        </dd>
      )}
    </dl>
  );
}

function namespaceBadge(citation, t) {
  const ns = citation.namespace;
  if (ns === 'official' || citation.source_status === 'OFFICIAL_VERBATIM_VERIFIED') {
    return {
      label: t('workspace.copilot.badgeOfficial', 'Official IPCC PDF'),
      tone: 'border-emerald-500/40 bg-emerald-500/10 text-emerald-700 dark:text-emerald-300',
    };
  }
  if (ns === 'demo' || citation.source_status === 'DEMO_SUMMARY_ONLY' || citation.source_status === 'SUMMARY_ONLY') {
    return {
      label: t('workspace.copilot.badgeDemo', 'Demo Summary'),
      tone: 'border-amber-500/40 bg-amber-500/10 text-amber-800 dark:text-amber-300',
    };
  }
  return {
    label: t('workspace.copilot.badgeTenant', 'Tenant Private'),
    tone: 'border-border-subtle bg-bg-canvas text-fg-secondary',
  };
}

function SourcePassage({ citation, onInspected }) {
  const [passage, setPassage] = useState(null);
  const action = useAction();
  const load = async () => {
    const result = await action.run(async () => {
      const source = await esgGet(
        `/api/esg/documents/${encodeURIComponent(citation.document_id)}/chunks/${encodeURIComponent(citation.chunk_id)}`,
      );
      if (source.document_id !== citation.document_id || source.chunk_id !== citation.chunk_id) {
        throw new Error('The returned passage does not match this citation.');
      }
      return source;
    });
    if (result) {
      setPassage(result);
      onInspected(result);
    }
  };
  return (
    <details className="mt-2 text-xs text-mist">
      <summary className="min-h-[44px] cursor-pointer py-3">Source provenance</summary>
      <p className="break-all">
        Document: {citation.document_id}
        <br />
        Passage: {citation.chunk_id}
        <br />
        Content SHA-256: {citation.content_sha256}
        {citation.edition ? (
          <>
            <br />
            Edition: {citation.edition}
            {citation.jurisdiction ? ` · ${citation.jurisdiction}` : ''}
          </>
        ) : null}
      </p>
      {citation.document_id && citation.chunk_id ? (
        <div className="mt-3 space-y-3">
          {!passage && (
            <Button variant="secondary" onClick={load} disabled={action.busy}>
              {action.busy ? 'Loading passage…' : action.error ? 'Retry passage' : 'Read full indexed passage'}
            </Button>
          )}
          <Notice error={action.error} />
          {passage && (
            <section aria-label={`Full indexed passage from ${citation.source}`} className="space-y-2">
              {passage.content_sha256 !== citation.content_sha256 ? (
                <Notice error="The stored passage differs from the cited hash. Treat this answer as stale and ask again before relying on it." />
              ) : (
                <p role="status">The stored passage hash matches this citation. Source review is still required.</p>
              )}
              <p>
                Current source status: {passage.source_status} · Page {passage.page ?? 'not recorded'} · {passage.corpus}
              </p>
              <blockquote className="whitespace-pre-wrap break-words border-l-2 border-mist/40 pl-3 text-sm text-registry">
                {passage.content}
              </blockquote>
              <p className="break-all">
                Stored passage SHA-256: {passage.content_sha256}
                <br />
                Original file SHA-256: {passage.document_sha256 || 'not recorded'}
              </p>
              <p>This is the full indexed passage, not the entire original file.</p>
            </section>
          )}
        </div>
      ) : (
        <p className="mt-2">This citation has no stored passage identifier to inspect.</p>
      )}
    </details>
  );
}

export default function EvidenceAnswer({ answer }) {
  const { t } = useTranslation();
  const [receivedAt] = useState(() => new Date().toISOString());
  const [passages, setPassages] = useState({});
  const citationRefs = useRef({});

  const focusCitation = (cid) => {
    const el = citationRefs.current[cid];
    if (el && typeof el.focus === 'function') {
      el.focus();
      if (typeof el.scrollIntoView === 'function') {
        const reduced =
          typeof window !== 'undefined' && window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;
        el.scrollIntoView({ behavior: reduced ? 'auto' : 'smooth', block: 'nearest' });
      }
    }
  };

  const download = () => {
    const record = buildEvidenceRecord(answer, Object.values(passages), receivedAt);
    downloadEvidenceRecord(record, 'CarbonOS-evidence-answer.json');
  };

  const claims = Array.isArray(answer.claims) ? answer.claims : [];
  const toolTraces = Array.isArray(answer.tool_traces) ? answer.tool_traces : [];
  const editionConflicts = Array.isArray(answer.edition_conflicts) ? answer.edition_conflicts : [];
  const limitations = Array.isArray(answer.limitations) ? answer.limitations : [];
  const citations = Array.isArray(answer.citations) ? answer.citations : [];

  return (
    <section
      aria-label="Evidence answer"
      data-evidence-answer
      className="space-y-4 rounded-xl border border-mist/30 p-4"
      aria-live="polite"
    >
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h3 className="font-serif text-xl text-registry">
            {answer.insufficient_data
              ? 'Insufficient evidence'
              : answer.answer_mode === 'supported_synthesis'
                ? 'AI synthesis — review required'
                : 'Grounded advisory response'}
          </h3>
          {answer.insufficient_data && answer.refusal_reason && answer.refusal_reason !== 'none' && (
            <p className="mt-1 inline-block rounded-full border border-amber-500/40 bg-amber-500/10 px-2.5 py-0.5 text-[11px] text-amber-800 dark:text-amber-300">
              {t('workspace.copilot.refusalLabel', 'Reason')}:{' '}
              {t(`workspace.copilot.reasons.${answer.refusal_reason}`, answer.refusal_reason)}{' '}
              <span className="font-mono">({answer.refusal_reason})</span>
            </p>
          )}
        </div>
        <Button variant="secondary" onClick={download}>
          Download answer record
        </Button>
      </div>

      <p className="break-words text-sm text-registry">
        <strong>Question:</strong> {answer.query}
      </p>
      <p className="text-xs text-mist">
        Method: {answer.retrieval_method} · Model: {answer.model_used}
        {answer.corpus_grounding_status ? ` · Grounding: ${answer.corpus_grounding_status}` : ''}
        {answer.generation_mode ? ` · Mode: ${answer.generation_mode}` : ''}
        {answer.retrieval_tier ? ` · ${t('workspace.copilot.tierLabel', 'Retrieval tier')}: ${answer.retrieval_tier}` : ''}.
        Ranking scores are not accuracy or verification.
      </p>
      {answer.retrieval_notice && (
        <p role="status" className="rounded-lg border border-amber-500/40 bg-amber-500/10 p-3 text-xs text-amber-800 dark:text-amber-300">
          {answer.retrieval_notice}
        </p>
      )}

      {answer.numeric_status && NUMERIC_STATUS_TONE[answer.numeric_status] && (
        <p
          role="status"
          data-numeric-status={answer.numeric_status}
          className={`rounded-lg border p-3 text-xs ${NUMERIC_STATUS_TONE[answer.numeric_status]}`}
        >
          {t(`workspace.copilot.numeric.${answer.numeric_status}`, answer.numeric_status)}
        </p>
      )}

      {answer.corpus_warning && (
        <p
          role="status"
          className="rounded-lg border border-amber-500/40 bg-amber-500/10 p-3 text-xs text-amber-800 dark:text-amber-300"
        >
          {answer.corpus_warning}
        </p>
      )}

      {editionConflicts.length > 0 && (
        <div
          role="status"
          className="rounded-lg border border-amber-500/40 bg-amber-500/10 p-3 text-xs text-amber-800 dark:text-amber-300"
        >
          <p className="font-semibold">{t('workspace.copilot.editionConflictsHeading', 'Edition & source notices')}</p>
          <ul className="mt-1 list-disc space-y-1 pl-4">
            {editionConflicts.map((msg, idx) => (
              <li key={idx}>{msg}</li>
            ))}
          </ul>
        </div>
      )}

      {answer.candidate_limit_reached && (
        <p role="status" className="esg-notice esg-tone-warning rounded-lg p-3 text-sm">
          The search reached its candidate limit. Narrow the selected corpus; this result may omit older passages.
        </p>
      )}

      <p className="whitespace-pre-wrap break-words text-sm text-registry">{answer.answer}</p>

      {claims.length > 0 && (
        <section aria-label={t('workspace.copilot.claimsHeading', 'Grounded claims')} className="space-y-2">
          <h4 className="text-xs font-semibold uppercase tracking-wide text-mist">
            {t('workspace.copilot.claimsHeading', 'Grounded claims')}
          </h4>
          <ul className="space-y-2">
            {claims.map((cl, idx) => (
              <li key={cl.claim_id || idx} className="rounded-lg border border-border-subtle bg-bg-canvas p-3 text-xs">
                <p className="break-words text-fg-primary">{cl.text}</p>
                <div className="mt-1.5 flex flex-wrap items-center gap-2">
                  {(cl.citation_ids || []).map((cid) => (
                    <button
                      key={cid}
                      type="button"
                      onClick={() => focusCitation(cid)}
                      aria-label={t('workspace.copilot.jumpToCitation', {
                        id: cid,
                        defaultValue: `Inspect citation ${cid}`,
                      })}
                      className="min-h-[32px] rounded border border-emerald-500/40 bg-emerald-500/10 px-2 py-0.5 font-mono text-[11px] font-semibold text-emerald-700 hover:bg-emerald-500/20 focus-ring-standard dark:text-emerald-300"
                    >
                      [{cid}]
                    </button>
                  ))}
                  {cl.limitation_note && <span className="text-fg-secondary">{cl.limitation_note}</span>}
                </div>
                {cl.table_cell && <CellProvenance cell={cl.table_cell} t={t} />}
              </li>
            ))}
          </ul>
        </section>
      )}

      {toolTraces.length > 0 && (
        <section aria-label={t('workspace.copilot.toolsUsedHeading', 'Read-only tools invoked')} className="space-y-2">
          <h4 className="text-xs font-semibold uppercase tracking-wide text-mist">
            {t('workspace.copilot.toolsUsedHeading', 'Read-only tools invoked')}
          </h4>
          <ul className="flex flex-wrap gap-2">
            {toolTraces.map((tr, idx) => (
              <li
                key={`${tr.tool_name}-${idx}`}
                className="flex flex-wrap items-center gap-2 rounded-lg border border-border-subtle bg-bg-canvas px-2.5 py-1.5 text-xs text-fg-secondary"
              >
                <span className="font-mono font-semibold text-fg-primary">{tr.tool_name}</span>
                <span>({tr.status})</span>
                {tr.workspace_route && tr.workspace_route.startsWith('/platform/esg') && (
                  <Link href={tr.workspace_route} className="text-accent underline focus-ring-standard">
                    {t('workspace.copilot.workspaceLinkLabel', 'Open in workspace')}
                  </Link>
                )}
              </li>
            ))}
          </ul>
        </section>
      )}

      {citations.length > 0 && (
        <ul className="space-y-3" aria-label="Answer sources">
          {citations.map((citation, i) => {
            const cid = citation.citation_id || `C${i + 1}`;
            const badge = namespaceBadge(citation, t);
            return (
              <li
                key={citation.chunk_id || i}
                ref={(el) => {
                  citationRefs.current[cid] = el;
                }}
                tabIndex={-1}
                className="min-w-0 rounded-lg bg-carbon/60 p-3 focus:outline-none focus:ring-2 focus:ring-emerald"
              >
                <div className="flex flex-wrap items-center gap-2">
                  <span className="font-mono text-xs font-semibold text-emerald">[{cid}]</span>
                  <span className={`rounded-full border px-2 py-0.5 font-mono text-[10px] font-semibold ${badge.tone}`}>
                    {badge.label}
                  </span>
                  <p className="break-words text-sm text-emerald">
                    {citation.source} · Page {citation.page ?? 'not recorded'}
                    {citation.section ? ` · ${citation.section}` : ''}
                  </p>
                </div>
                <blockquote className="mt-2 break-words text-sm text-mist">{citation.snippet}</blockquote>
                <SourcePassage
                  citation={citation}
                  onInspected={(passage) => setPassages((current) => ({ ...current, [passage.chunk_id]: passage }))}
                />
              </li>
            );
          })}
        </ul>
      )}

      {limitations.length > 0 && (
        <details className="text-xs text-mist">
          <summary className="cursor-pointer py-1 font-semibold">
            {t('workspace.copilot.limitationsHeading', 'Limitations & scope')} ({limitations.length})
          </summary>
          <ul className="mt-1 list-disc space-y-1 pl-4">
            {limitations.map((lim, idx) => (
              <li key={idx}>{lim}</li>
            ))}
          </ul>
        </details>
      )}

      <p className="text-xs text-mist">
        Citation and quote checks do not establish that a claim is correct. Review the original source and its
        applicability before relying on an answer.
      </p>
      <p className="text-xs text-mist">
        The local download includes your question, answer, citations and passages you inspected. It is a review record,
        not a signed or approved report.
      </p>
    </section>
  );
}
