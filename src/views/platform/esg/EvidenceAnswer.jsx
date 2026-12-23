import { useRef, useState } from 'react';
import Link from 'next/link';
import { useTranslation } from 'react-i18next';
import { StatusChip } from '../../../components/ui/StatusChip';
import { esgGet } from '../../../lib/esgApi';
import { formatDates } from '../../../lib/format';
import { buildEvidenceRecord, downloadEvidenceRecord } from '../../../lib/evidenceRecord';
import { sectionHref } from '../../../config/workspaceSections';
import { REFUSALS, claimText, noticeText, outcomeKey, reasonText } from './copilot/answerTexts';
import { Button, Notice, useAction } from './ui';

const LINK = 'inline-flex min-h-[44px] items-center text-accent underline underline-offset-4 sm:min-h-0';

/** Where a source comes from: a verified official document, a demonstration summary, or the organisation itself. */
function sourceKind({ namespace, source_status: status }) {
  if (namespace === 'official' || status === 'OFFICIAL_VERBATIM_VERIFIED') return ['badgeOfficial', 'success'];
  if (namespace === 'demo' || status === 'DEMO_SUMMARY_ONLY' || status === 'SUMMARY_ONLY') return ['badgeDemo', 'waiting'];
  return ['badgeTenant', 'neutral'];
}

/** What the claim rests on: a cell of a checked table, a record of the ledger, or words of the source. */
function ClaimBasis({ claim }) {
  const { t } = useTranslation();
  const P = (key, options) => t(`workspace.copilotPage.${key}`, options);
  const cell = claim.table_cell;
  return (
    <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-caption text-fg-secondary">
      {cell && <span>{P('cell', { table: cell.table_id.replace(/^MD:/, ''), page: cell.page ?? P('noPage'), row: [cell.row_group, cell.row_label].filter(Boolean).join(' / '), column: cell.column_header })}</span>}
      {cell && <span>{P(cell.demo ? 'cellDemo' : 'cellReview')}</span>}
      {(claim.records || []).map((record) => (
        <Link key={record.id} href={sectionHref('evidence', { doc: record.id })} className={LINK}>{P('openRecord', { name: record.label, status: t(`workspace.status.${record.status}`, record.status || '') })}</Link>
      ))}
    </div>
  );
}

/** A refusal says what is missing and what would help. It is an outcome of its own, not an empty answer. */
function Refusal({ answer }) {
  const { t, i18n } = useTranslation();
  const P = (key, options) => t(`workspace.copilotPage.${key}`, options);
  const reason = REFUSALS.includes(answer.refusal_reason) ? answer.refusal_reason : 'absent_evidence';
  const options = answer.refusal_details?.options || [];
  return (
    <div data-refusal={answer.refusal_reason} className="max-w-prose space-y-2 border-l-2 border-status-warning py-1 pl-4 text-body text-fg-primary">
      <p>{reasonText(t, answer.refusal_details, i18n.language) || P(`refusal.${reason}`)}</p>
      {options.length > 0 && <ul lang="en" className="list-disc space-y-1 pl-5 text-ui">{options.map((text) => <li key={text} className="break-words">{text.replace(/^MD:/, '')}</li>)}</ul>}
      <p className="text-ui text-fg-secondary">{P(`refusalNext.${reason}`)}</p>
      <p className="text-caption text-fg-secondary">{P('refusalCode')}: <span lang="en" className="font-mono">{[answer.refusal_reason, answer.refusal_details?.code].filter(Boolean).join(' / ')}</span></p>
    </div>
  );
}

function SourcePassage({ citation, onInspected }) {
  const { t, i18n } = useTranslation();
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
        {citation.effective_date && <><dt>{P('effective')}</dt><dd>{formatDates(citation.effective_date, null, i18n.language)}</dd></>}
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
  const { t, i18n } = useTranslation();
  const C = (key, options) => t(`workspace.copilot.${key}`, options);
  const P = (key, options) => t(`workspace.copilotPage.${key}`, options);
  const [receivedAt] = useState(() => new Date().toISOString());
  const [passages, setPassages] = useState({});
  const sources = useRef({});
  const show = (id) => { sources.current[id]?.focus(); sources.current[id]?.scrollIntoView({ block: 'nearest' }); };

  const list = (key) => (Array.isArray(answer[key]) ? answer[key] : []);
  const [allClaims, tools, conflicts, disagreements, limitations, citations] = ['claims', 'tool_traces', 'edition_conflicts', 'source_conflicts', 'limitations', 'citations'].map(list);
  const refused = answer.insufficient_data && answer.refusal_reason && answer.refusal_reason !== 'none';
  const claims = refused ? [] : allClaims;
  const removed = limitations.map((text) => /quarantined (\d+)/.exec(text)?.[1]).find(Boolean);
  const heading = 'text-base font-semibold text-fg-primary';

  return (
    <section aria-label={P('answer')} data-evidence-answer className="space-y-5 border-t border-border-subtle pt-5" aria-live="polite">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="space-y-1">
          <h2 className="text-h3 font-bold text-fg-primary">{P(outcomeKey(answer))}</h2>
          <p className="break-words text-ui text-fg-secondary">{C('askLabel')}: {answer.query}</p>
        </div>
        <Button size="sm" onClick={() => downloadEvidenceRecord(buildEvidenceRecord(answer, Object.values(passages), receivedAt), 'CarbonOS-evidence-answer.json')}>{P('download')}</Button>
      </div>

      {(answer.corpus_warning || answer.retrieval_notice || conflicts.length > 0 || disagreements.length > 0 || answer.candidate_limit_reached || removed || answer.numeric_status === 'source_only_unresolved') && (
        <div role="status" className="space-y-1 border-l-2 border-status-warning py-1 pl-4 text-ui text-fg-primary">
          {answer.corpus_warning && <p lang="en">{answer.corpus_warning}</p>}
          {conflicts.length > 0 && <><p className="font-semibold">{C('editionConflictsHeading')}</p><ul className="list-disc space-y-1 pl-4">{conflicts.map((text) => { const known = noticeText(t, text); return <li key={text} lang={known ? undefined : 'en'}>{known || text}</li>; })}</ul></>}
          {answer.numeric_status === 'source_only_unresolved' && <p>{P('notResolved')}</p>}
          {disagreements.map((item) => (
            <p key={item.label}>{P('disagree', { what: item.label })} {item.values.map((v) => `${v.value} (${v.source} [${v.citation_id}])`).join('; ')}. {P('disagreeNote')}</p>
          ))}
          {removed && <p>{P('removed', { count: Number(removed) })}</p>}
          {answer.retrieval_notice && <p>{P('simplerSearch')}</p>}
          {answer.candidate_limit_reached && <p>{P('limit')}</p>}
        </div>
      )}

      {refused ? <Refusal answer={answer} /> : claims.length === 0 && <p className="max-w-prose whitespace-pre-wrap break-words text-body text-fg-primary">{answer.answer}</p>}

      <div className={citations.length > 0 && !refused ? 'grid gap-8 xl:grid-cols-[minmax(0,1.3fr)_minmax(0,1fr)]' : ''}>
      <div className="min-w-0 space-y-5">

      {claims.length > 0 && (
        <section aria-label={C('claimsHeading')} className="space-y-2">
          <h3 className={heading}>{C('claimsHeading')}</h3>
          <ul className="divide-y divide-border-subtle border-y border-border-subtle">
            {claims.map((claim, i) => { const words = claimText(t, claim, i18n.language); return (
              <li key={claim.claim_id || i} data-claim={claim.code || claim.entailment_method} className="space-y-1 py-3 text-body text-fg-primary">
                <p className="flex flex-wrap items-baseline gap-x-3 gap-y-1">
                <span lang={words ? undefined : 'en'} className="min-w-0 max-w-prose whitespace-pre-wrap break-words">{claim.table_cell ? <strong className="text-h3 font-bold tabular-nums">{claim.table_cell.raw_value} {claim.table_cell.unit}</strong> : words || claim.text.replace(/^\[C\d+\]\s*/, '')}</span>
                {(claim.citation_ids || []).map((id) => (
                  <button key={id} type="button" onClick={() => show(id)} aria-label={C('jumpToCitation', { id })}
                    className="min-h-[44px] rounded-control px-2 font-semibold text-accent underline underline-offset-4 sm:min-h-[28px]">[{id}]</button>
                ))}
                </p>
                {(claim.table_cell || claim.records?.length > 0) && <ClaimBasis claim={claim} />}
              </li>
            ); })}
          </ul>
        </section>
      )}

      {tools.length > 0 && (
        <section aria-label={C('toolsUsedHeading')} className="space-y-1">
          <h3 className={heading}>{C('toolsUsedHeading')}</h3>
          <ul className="space-y-1 text-ui text-fg-secondary">
            {tools.map((tool, i) => (
              <li key={`${tool.tool_name}-${i}`}>
                <span className="text-fg-primary">{P(`tool.${tool.tool_name}`, tool.tool_name)}</span>{' '}
                {tool.workspace_route?.startsWith('/platform/esg') && tool.tool_name !== 'retrieve_source_passages' && <Link href={tool.workspace_route} className={LINK}>{C('workspaceLinkLabel')}</Link>}
              </li>
            ))}
          </ul>
        </section>
      )}

      </div>
      {citations.length > 0 && !refused && (
        <section aria-label={P('sources')} data-evidence-sources className="min-w-0 space-y-2">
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
                  {citation.evidence_document_id && <Link href={sectionHref('evidence', { doc: citation.evidence_document_id, page: citation.page })} className={`${LINK} text-ui`}>{P('openPage', { page: citation.page })}</Link>}
                  <SourcePassage citation={citation} onInspected={(passage) => setPassages((all) => ({ ...all, [passage.chunk_id]: passage }))} />
                </li>
              );
            })}
          </ul>
        </section>
      )}

      </div>

      <details className="text-ui text-fg-secondary">
        <summary className="min-h-[44px] cursor-pointer py-3 sm:min-h-0 sm:py-1.5">{P('about')}</summary>
        <div className="max-w-prose space-y-2">
          <p>{P('method', { method: answer.retrieval_method, model: answer.model_used })}{answer.corpus_grounding_status ? ` ${P('grounding')}: ${answer.corpus_grounding_status}.` : ''} {P('scores')}</p>
          <p>{P('checks')}</p>
          <p>{P('recordNote')}</p>
          <p>{P('limits')}</p>
        </div>
      </details>
    </section>
  );
}
