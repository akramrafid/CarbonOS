import { useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { esgFetch } from '../../../lib/esgApi';
import { useWorkspace } from '../../../context/WorkspaceContext';
import { StatusChip } from '../../../components/ui/StatusChip';
import { Button, Input, Loading, Notice, Panel, Select, Table, useAction, useEsgData } from './ui';
import BenchmarkPanel from './BenchmarkPanel';
import EvidenceAnswer from './EvidenceAnswer';
import DocumentComparisonPanel from './DocumentComparisonPanel';
import CopilotGuide from './copilot/CopilotGuide';
import { outcomeKey } from './copilot/answerTexts';

export default function EvidenceAssistantPanel({ canWrite, isDemoWorkspace = false }) {
  const { t } = useTranslation();
  const C = (key, options) => t(`workspace.copilot.${key}`, options);
  const P = (key, options) => t(`workspace.copilotPage.${key}`, options);
  const workspace = useWorkspace();
  const documents = useEsgData('/api/esg/documents');
  const corpusStatus = useEsgData('/api/esg/corpus/status');
  const copilotStatus = useEsgData('/api/esg/copilot/status');
  const [answers, setAnswers] = useState([]);
  const [selectedId, setSelectedId] = useState(null);
  const [question, setQuestion] = useState('');
  const [statusMessage, setStatusMessage] = useState('');
  const nextId = useRef(0);
  const abortRef = useRef(null);
  const query = useAction();
  const upload = useAction();

  const period = workspace?.activePeriod || workspace?.periods?.[0] || null;

  const cancelSearch = () => {
    if (abortRef.current) {
      abortRef.current.abort();
      abortRef.current = null;
      setStatusMessage(C('searchCancelled'));
    }
  };

  const ask = async (event) => {
    event.preventDefault();
    const values = new FormData(event.currentTarget);
    const qText = String(values.get('question') || '').trim();
    if (!qText) return;
    if (abortRef.current) abortRef.current.abort();
    const controller = new AbortController();
    abortRef.current = controller;
    setSelectedId(null);
    setStatusMessage('');

    const result = await query.run(async () => {
      try {
        return await esgFetch('/api/esg/copilot/ask', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          signal: controller.signal,
          body: JSON.stringify({
            query: qText,
            corpus: values.get('corpus'),
            top_k: 5,
            ...(period ? { reporting_period_id: period.id } : {}),
          }),
        });
      } catch (err) {
        if (err?.name === 'AbortError' || controller.signal.aborted) {
          setStatusMessage(C('searchCancelled'));
          return null;
        }
        throw err;
      } finally {
        if (abortRef.current === controller) abortRef.current = null;
      }
    });

    if (result) {
      const id = ++nextId.current;
      setAnswers((current) => [{ id, response: result }, ...current].slice(0, 10));
      setSelectedId(id);
    }
  };

  const addDocument = async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const body = new FormData(form);
    const result = await upload.run(
      () => esgFetch('/api/esg/ingest', { method: 'POST', body }),
      (r) => P('indexedDone', { file: r.filename, count: r.chunks_created }),
    );
    if (result) {
      form.reset();
      await documents.reload();
    }
  };

  const coverage = copilotStatus.data?.corpus_coverage;
  const complete = coverage?.is_official_complete || corpusStatus.data?.grounding_readiness === 'READY_OFFICIAL_CORPUS';
  const counts = coverage && { present: coverage.official_present_verified, expected: coverage.official_expected };
  const outcome = ({ response }) => P(outcomeKey(response));

  return (
    <div className="space-y-8" data-copilot-panel>
      <section aria-label={t('workspace.sections.copilot')} className="space-y-6">
        <p data-copilot-governance-bar className="flex flex-wrap items-center gap-x-4 gap-y-2 text-ui text-fg-secondary">
          <StatusChip tone="success">{C('readOnlyBadge')}</StatusChip>
          {isDemoWorkspace && <StatusChip tone="waiting">{C('badgeDemo')}</StatusChip>}
          {period && <span>{C('periodContext', { period: period.name })}</span>}
        </p>

        <form onSubmit={ask} className="max-w-3xl space-y-4" aria-label={P('form')}>
          <Input label={C('askLabel')} name="question" required minLength={1} maxLength={2000} placeholder={C('askPlaceholder')} value={question} onChange={(e) => setQuestion(e.target.value)} />
          <div className="grid items-end gap-4 sm:grid-cols-2">
            <Select label={C('sourcesLabel')} name="corpus" options={['all', 'tenant_docs', 'regulatory', 'emission_factors'].map((id) => [id, P(`corpus.${id}`)])} />
            <div className="flex flex-wrap items-center gap-2">
              <Button type="submit" variant="primary" disabled={query.busy}>{C(query.busy ? 'searching' : 'askSubmit')}</Button>
              {query.busy && <Button onClick={cancelSearch}>{C('cancelSearch')}</Button>}
            </div>
          </div>
        </form>
        <div role="status" aria-live="polite" className="text-ui text-fg-secondary empty:hidden">{statusMessage}</div>
        {query.error && <Notice error={query.error} />}

        {answers.length > 0 && (
          <section aria-label={P('history')} className="space-y-2">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <h2 className="text-base font-semibold text-fg-primary">{P('history')}</h2>
              <Button size="sm" variant="ghost" disabled={query.busy} onClick={() => { setAnswers([]); setSelectedId(null); }}>{P('clear')}</Button>
            </div>
            <ol className="divide-y divide-border-subtle border-y border-border-subtle">
              {answers.map((entry) => (
                <li key={entry.id}>
                  <Button variant="ghost" aria-pressed={selectedId === entry.id} onClick={() => setSelectedId(entry.id)}
                    className={`h-auto w-full justify-between gap-4 whitespace-normal rounded-none py-2 text-left ${selectedId === entry.id ? 'bg-bg-elevated' : ''}`}>
                    <span className="line-clamp-2 min-w-0 break-words">{entry.response.query}</span>
                    <span className="shrink-0 text-caption font-normal text-fg-secondary">{outcome(entry)}</span>
                  </Button>
                </li>
              ))}
            </ol>
            <p className="max-w-prose text-caption text-fg-secondary">{P('historyNote')}</p>
          </section>
        )}
        {answers.map((entry) => <div key={entry.id} hidden={selectedId !== entry.id}><EvidenceAnswer answer={entry.response} /></div>)}

        <CopilotGuide onAsk={setQuestion} />

        {(coverage || corpusStatus.data) && (
          <aside aria-label={C('corpusCoverageTitle')} data-copilot-corpus-status className={`max-w-prose space-y-1 border-l-2 py-1 pl-4 text-ui text-fg-secondary ${complete ? 'border-status-success' : 'border-status-warning'}`}>
            <p className="font-semibold text-fg-primary">{C('corpusCoverageTitle')}</p>
            <p>{coverage ? C(coverage.is_official_complete ? 'corpusOfficialComplete' : coverage.official_present_verified > 0 ? 'corpusOfficialPartial' : 'corpusDemoOnly', counts) : <span lang="en">{corpusStatus.data?.guidance}</span>}</p>
            <p>{C('generationFallbackBadge')}. {corpusStatus.data && P('ownDocuments', { count: corpusStatus.data.tenant_documents_count })}</p>
          </aside>
        )}
      </section>

      {copilotStatus.data?.sources && (
        <Panel title={P('references.title')} description={P('references.description')}>
          <Table caption={P('references.table')} rows={copilotStatus.data.sources} columns={[
            { key: 'title', label: P('document'), render: (doc) => (
              <span className="block max-w-prose break-words" lang={/[ঀ-৿]/.test(doc.title) ? 'bn' : 'en'}>
                {doc.source_url ? <a href={doc.source_url} target="_blank" rel="noreferrer" className="font-medium text-accent underline underline-offset-4">{doc.title}</a> : <span className="font-medium">{doc.title}</span>}
                <span className="block text-caption text-fg-secondary">{doc.publisher}. {doc.edition}</span>
              </span>
            ) },
            { key: 'tier', label: P('references.kind'), render: (doc) => P(`references.tier.${doc.tier}`) },
            { key: 'status', label: t('workspace.common.status'), render: (doc) => <StatusChip tone={doc.citation_eligible ? 'success' : 'waiting'}>{P(`references.status.${doc.status}`)}</StatusChip> },
          ]} />
        </Panel>
      )}

      <DocumentComparisonPanel documents={documents} />

      <Panel title={P('indexed')} description={P('indexedDescription')}>
        {canWrite && (
          <form onSubmit={addDocument} className="max-w-3xl space-y-3" aria-label={P('indexForm')}>
            <Input label={P('file')} hint={P(isDemoWorkspace ? 'fileDemo' : 'fileLimits')} name="file" type="file" required accept=".txt,.md,.pdf,.csv,.xlsx,.xls,.docx" />
            <div className="flex flex-wrap items-center gap-4">
              <Button type="submit" variant="secondary" disabled={upload.busy}>{P(upload.busy ? 'indexing' : 'index')}</Button>
              <a href="/samples/factory-policy-demo.txt" download className="text-ui text-accent underline underline-offset-4">{P('sample')}</a>
            </div>
          </form>
        )}
        <Notice error={upload.error} message={upload.message} />
        <Loading state={documents} empty={P('noDocuments')}>
          <Table caption={P('indexedTable')} rows={documents.data || []} columns={[
            { key: 'filename', label: P('document'), render: (doc) => <span className="break-words font-medium">{doc.filename}</span> },
            { key: 'corpus', label: P('collection'), render: (doc) => P(`corpus.${doc.corpus}`, doc.corpus) },
            { key: 'source_status', label: t('workspace.common.status'), render: (doc) => P(`sourceStatus.${doc.meta_info?.source_status || 'UNREVIEWED'}`, doc.meta_info?.source_status) },
            { key: 'chunk_count', label: P('passages'), align: 'right' },
          ]} />
        </Loading>
      </Panel>
      <BenchmarkPanel />
    </div>
  );
}
