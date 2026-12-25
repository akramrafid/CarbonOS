import { useRef, useState } from 'react';
import Link from 'next/link';
import { useTranslation } from 'react-i18next';
import { StatusChip } from '../../../components/ui/StatusChip';
import { esgGet } from '../../../lib/esgApi';
import { buildEvidenceRecord, downloadEvidenceRecord } from '../../../lib/evidenceRecord';
import { Button, Notice, useAction } from './ui';

const REFUSALS = ['injection_blocked', 'absent_evidence', 'unavailable_source', 'ambiguous_question', 'none'];

/** Where a source comes from: a verified official document, a demonstration summary, or the organisation itself. */
function sourceKind({ namespace, source_status: status }) {
  if (namespace === 'official' || status === 'OFFICIAL_VERBATIM_VERIFIED') return ['badgeOfficial', 'success'];
  if (namespace === 'demo' || status === 'DEMO_SUMMARY_ONLY' || status === 'SUMMARY_ONLY') return ['badgeDemo', 'waiting'];
  return ['badgeTenant', 'neutral'];
}

function SourcePassage({ citation, onInspected }) {
  const { t } = useTranslation();
  const P = (key, options) => t(`workspace.copilotPage.${key}`, options);
  const [passage, setPassage] = useState(null);
  const action = useAction();
  const load = async () => {
    const result = await action.run(async () => {
      const source = await esgGet(`/api/esg/documents/${encodeURIComponent(citation.document_id)}/chunks/${encodeURIComponent(citation.chunk_id)}`);
      if (source.document_id !== citation.document_id || source.chunk_id !== citation.chunk_id) throw Object.assign(new Error(P('mismatch')), { fromService: true });
      return source;
    });
    if (result) { setPassage(result); onInspected(result); }
  };
  const hash = 'break-all font-mono text-caption';
  return (
    <details className="text-ui text-fg-secondary">
      <summary className="min-h-[44px] cursor-pointer py-3 sm:min-h-0 sm:py-1.5">{P('provenance')}</summary>
      <dl className="grid gap-x-4 gap-y-1 text-caption sm:grid-cols-[auto_1fr]">
        <dt>{P('document')}</dt><dd className={hash}>{citation.document_id}</dd>
        <dt>{P('passage')}</dt><dd className={hash}>{citation.chunk_id}</dd>
        <dt>{P('fingerprint')}</dt><dd className={hash}>{citation.content_sha256}</dd>
        {citation.edition && <><dt>{P('edition')}</dt><dd>{[citation.edition, citation.jurisdiction].filter(Boolean).join(', ')}</dd></>}
      </dl>
      {citation.document_id && citation.chunk_id ? (
        <div className="mt-3 space-y-3">
          {!passage && <Button size="sm" onClick={load} disabled={action.busy}>{P(action.busy ? 'loadingPassage' : action.error ? 'retryPassage' : 'readPassage')}</Button>}
          <Notice error={action.error} />
          {passage && (
            <section aria-label={P('passageFrom', { source: citation.source })} className="space-y-2">
              {passage.content_sha256 !== citation.content_sha256 ? <Notice error={P('stale')} /> : <p role="status">{P('matches')}</p>}
              <blockquote className="whitespace-pre-wrap break-words border-l-2 border-border-strong pl-3 text-fg-primary">{passage.content}</blockquote>
              <p className="text-caption">{P('passageMeta', { page: passage.page ?? P('noPage'), status: P(`sourceStatus.${passage.source_status}`, passage.source_status) })} {P('passageOnly')}</p>
              <p className="text-caption">{P('fileFingerprint')}: <span className="break-all font-mono">{passage.document_sha256 || P('noPage')}</span></p>
            </section>
          )}
        </div>
      ) : <p className="mt-2">{P('noPassage')}</p>}
    </details>
  );
}

export default function EvidenceAnswer({ answer }) {
  const { t } = useTranslation();
  const C = (key, options) => t(`workspace.copilot.${key}`, options);
  const P = (key, options) => t(`workspace.copilotPage.${key}`, options);
  const [receivedAt] = useState(() => new Date().toISOString());
  const [passages, setPassages] = useState({});
  const sources = useRef({});
  const show = (id) => { sources.current[id]?.focus(); sources.current[id]?.scrollIntoView({ block: 'nearest' }); };

  const list = (key) => (Array.isArray(answer[key]) ? answer[key] : []);
  const [claims, tools, conflicts, limitations, citations] = ['claims', 'tool_traces', 'edition_conflicts', 'limitations', 'citations'].map(list);
  const refused = answer.insufficient_data && answer.refusal_reason && answer.refusal_reason !== 'none';
  const heading = 'text-base font-semibold text-fg-primary';

  return (
    <section aria-label={P('answer')} data-evidence-answer className="space-y-5 border-t border-border-subtle pt-5" aria-live="polite">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="space-y-1">
          <h2 className="text-h3 font-bold text-fg-primary">{P(answer.insufficient_data ? 'insufficient' : answer.answer_mode === 'supported_synthesis' ? 'synthesis' : 'grounded')}</h2>
          <p className="break-words text-ui text-fg-secondary">{C('askLabel')}: {answer.query}</p>
          {refused && <p className="text-ui text-fg-primary">{C('refusalLabel')}: {REFUSALS.includes(answer.refusal_reason) ? P(`refusal.${answer.refusal_reason}`) : ''} <span lang="en" className="font-mono text-caption text-fg-secondary">({answer.refusal_reason})</span></p>}
        </div>
        <Button size="sm" onClick={() => downloadEvidenceRecord(buildEvidenceRecord(answer, Object.values(passages), receivedAt), 'CarbonOS-evidence-answer.json')}>{P('download')}</Button>
      </div>

      {(answer.corpus_warning || conflicts.length > 0 || answer.candidate_limit_reached) && (
        <div role="status" className="space-y-1 border-l-2 border-status-warning py-1 pl-4 text-ui text-fg-primary">
          {answer.corpus_warning && <p lang="en">{answer.corpus_warning}</p>}
          {conflicts.length > 0 && <><p className="font-semibold">{C('editionConflictsHeading')}</p><ul lang="en" className="list-disc space-y-1 pl-4">{conflicts.map((text) => <li key={text}>{text}</li>)}</ul></>}
          {answer.candidate_limit_reached && <p>{P('limit')}</p>}
        </div>
      )}

      <p className="max-w-prose whitespace-pre-wrap break-words text-body text-fg-primary">{answer.answer}</p>

      {claims.length > 0 && (
        <section aria-label={C('claimsHeading')} className="space-y-2">
          <h3 className={heading}>{C('claimsHeading')}</h3>
          <ul className="divide-y divide-border-subtle border-y border-border-subtle">
            {claims.map((claim, i) => (
              <li key={claim.claim_id || i} className="flex flex-wrap items-baseline gap-x-3 gap-y-1 py-2 text-ui text-fg-primary">
                <span className="min-w-0 max-w-prose break-words">{claim.text}</span>
                {(claim.citation_ids || []).map((id) => (
                  <button key={id} type="button" onClick={() => show(id)} aria-label={C('jumpToCitation', { id })}
                    className="min-h-[44px] rounded-control px-2 font-semibold text-accent underline underline-offset-4 sm:min-h-[28px]">[{id}]</button>
                ))}
                {claim.limitation_note && <span lang="en" className="text-caption text-fg-secondary">{claim.limitation_note}</span>}
              </li>
            ))}
          </ul>
        </section>
      )}

      {tools.length > 0 && (
        <section aria-label={C('toolsUsedHeading')} className="space-y-1">
          <h3 className={heading}>{C('toolsUsedHeading')}</h3>
          <ul className="space-y-1 text-ui text-fg-secondary">
            {tools.map((tool, i) => (
              <li key={`${tool.tool_name}-${i}`}>
                <span lang="en" className="font-mono text-caption text-fg-primary">{tool.tool_name}</span> ({tool.status}){' '}
                {tool.workspace_route?.startsWith('/platform/esg') && <Link href={tool.workspace_route} className="text-accent underline underline-offset-4">{C('workspaceLinkLabel')}</Link>}
              </li>
            ))}
          </ul>
        </section>
      )}

      {citations.length > 0 && (
        <section aria-label={P('sources')} className="space-y-2">
          <h3 className={heading}>{P('sources')}</h3>
          <ul className="space-y-4">
            {citations.map((citation, i) => {
              const id = citation.citation_id || `C${i + 1}`;
              const [label, tone] = sourceKind(citation);
              return (
                <li key={citation.chunk_id || i} ref={(el) => { sources.current[id] = el; }} tabIndex={-1} className="min-w-0 space-y-1 border-l-2 border-border-strong pl-4">
                  <p className="flex flex-wrap items-center gap-x-3 gap-y-1 break-words text-ui font-medium text-fg-primary">
                    [{id}] {citation.source}, {P('page', { page: citation.page ?? P('noPage') })}{citation.section ? `, ${citation.section}` : ''}<StatusChip tone={tone}>{C(label)}</StatusChip>
                  </p>
                  <blockquote className="max-w-prose break-words text-ui text-fg-secondary">{citation.snippet}</blockquote>
                  <SourcePassage citation={citation} onInspected={(passage) => setPassages((all) => ({ ...all, [passage.chunk_id]: passage }))} />
                </li>
              );
            })}
          </ul>
        </section>
      )}

      <details className="text-ui text-fg-secondary">
        <summary className="min-h-[44px] cursor-pointer py-3 sm:min-h-0 sm:py-1.5">{P('about')}</summary>
        <div className="max-w-prose space-y-2">
          <p>{P('method', { method: answer.retrieval_method, model: answer.model_used })}{answer.corpus_grounding_status ? ` ${P('grounding')}: ${answer.corpus_grounding_status}.` : ''} {P('scores')}</p>
          <p>{P('checks')}</p>
          <p>{P('recordNote')}</p>
          {limitations.length > 0 && <><p className="font-semibold text-fg-primary">{C('limitationsHeading')}</p><ul lang="en" className="list-disc space-y-1 pl-4">{limitations.map((text) => <li key={text}>{text}</li>)}</ul></>}
        </div>
      </details>
    </section>
  );
}
