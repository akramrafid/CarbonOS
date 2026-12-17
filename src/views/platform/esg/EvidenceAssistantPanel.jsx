import { useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { esgFetch } from '../../../lib/esgApi';
import { useWorkspace } from '../../../context/WorkspaceContext';
import { Button, Input, Loading, Notice, Panel, Select, useAction, useEsgData } from './ui';
import BenchmarkPanel from './BenchmarkPanel';
import EvidenceAnswer from './EvidenceAnswer';
import DocumentComparisonPanel from './DocumentComparisonPanel';
import CopilotGuide from './copilot/CopilotGuide';

export default function EvidenceAssistantPanel({ canWrite, isDemoWorkspace = false }) {
  const { t } = useTranslation();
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

  const activePeriodName = workspace?.activePeriod?.name || workspace?.periods?.[0]?.name || null;
  const activePeriodId = workspace?.activePeriod?.id || workspace?.periods?.[0]?.id || null;

  const cancelSearch = () => {
    if (abortRef.current) {
      abortRef.current.abort();
      abortRef.current = null;
      setStatusMessage(t('workspace.copilot.searchCancelled', 'Search cancelled.'));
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
            ...(activePeriodId ? { reporting_period_id: activePeriodId } : {}),
          }),
        });
      } catch (err) {
        if (err?.name === 'AbortError' || controller.signal.aborted) {
          setStatusMessage(t('workspace.copilot.searchCancelled', 'Search cancelled.'));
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
      (r) => `${r.filename}: ${r.chunks_created} indexed passage(s).`,
    );
    if (result) {
      form.reset();
      await documents.reload();
    }
  };

  const coverage = copilotStatus.data?.corpus_coverage;
  const missingOfficial = coverage?.official_missing_filenames || [];

  return (
    <div className="space-y-6" data-copilot-panel>
      <Panel
        title={t('workspace.sections.copilot', 'Climate Copilot')}
        description={t(
          'workspace.sections.copilotSummary',
          "Search your organization's documents and shared references, with citations. Answers support review; they cannot change activities, approve factors, or calculate an inventory.",
        )}
      >
        <div className="flex flex-wrap items-center gap-2 text-xs" data-copilot-governance-bar>
          <span className="rounded-full border border-emerald-500/40 bg-emerald-500/10 px-2.5 py-1 font-mono font-semibold text-emerald-700 dark:text-emerald-300">
            {t('workspace.copilot.readOnlyBadge', 'READ-ONLY ADVISORY')}
          </span>
          {workspace?.organizationName && (
            <span className="rounded-full border border-border-subtle bg-bg-canvas px-2.5 py-1 text-fg-secondary">
              {workspace.organizationName}
            </span>
          )}
          {activePeriodName && (
            <span className="rounded-full border border-border-subtle bg-bg-canvas px-2.5 py-1 text-fg-secondary">
              {t('workspace.copilot.periodContext', {
                period: activePeriodName,
                defaultValue: `Active reporting period: ${activePeriodName}`,
              })}
            </span>
          )}
          {isDemoWorkspace && (
            <span className="rounded-full border border-amber-500/40 bg-amber-500/10 px-2.5 py-1 font-mono font-semibold text-amber-800 dark:text-amber-300">
              {t('workspace.copilot.badgeDemo', 'Demo Summary')}
            </span>
          )}
        </div>

        <CopilotGuide onAsk={setQuestion} />

        {(coverage || corpusStatus.data) && (
          <aside
            aria-label={t('workspace.copilot.corpusCoverageTitle', 'Active corpus & readiness')}
            data-copilot-corpus-status
            className={`rounded-xl border p-3 text-xs ${
              coverage?.is_official_complete || corpusStatus.data?.grounding_readiness === 'READY_OFFICIAL_CORPUS'
                ? 'border-emerald-500/30 bg-emerald-500/10 text-emerald-700 dark:text-emerald-300'
                : 'border-amber-500/40 bg-amber-500/10 text-amber-800 dark:text-amber-300'
            }`}
          >
            <div className="flex flex-wrap items-center gap-2 font-mono text-[11px] font-semibold">
              <span>
                {t('workspace.copilot.corpusCoverageTitle', 'Active corpus & readiness').toUpperCase()}:{' '}
                {coverage?.official_readiness || corpusStatus.data?.grounding_readiness}
              </span>
              {coverage && (
                <span>
                  · Official PDFs: {coverage.official_present_verified}/{coverage.official_expected}
                </span>
              )}
              {copilotStatus.data?.active_retrieval_method && (
                <span>
                  · {t('workspace.copilot.methodLabel', 'Retrieval method')}: {copilotStatus.data.active_retrieval_method}
                </span>
              )}
              {corpusStatus.data && (
                <span>· Tenant docs: {corpusStatus.data.tenant_documents_count}</span>
              )}
            </div>
            <p className="mt-1">
              {coverage
                ? coverage.is_official_complete
                  ? t('workspace.copilot.corpusOfficialComplete', {
                      present: coverage.official_present_verified,
                      expected: coverage.official_expected,
                      defaultValue: `Official corpus verified (${coverage.official_present_verified}/${coverage.official_expected}).`,
                    })
                  : coverage.official_present_verified > 0
                    ? t('workspace.copilot.corpusOfficialPartial', {
                        present: coverage.official_present_verified,
                        expected: coverage.official_expected,
                        defaultValue: `Partial official corpus: ${coverage.official_present_verified}/${coverage.official_expected} IPCC PDFs verified (4 primary regulatory standards awaiting owner PDFs).`,
                      })
                    : t(
                        'workspace.copilot.corpusDemoOnly',
                        'Demo sources only — synthetic/summary fixtures, not official regulatory gazettes.',
                      )
                : corpusStatus.data?.guidance}
            </p>
            {missingOfficial.length > 0 && (
              <p className="mt-1 font-mono text-[11px] opacity-90">
                {t('workspace.copilot.missingOfficialLabel', 'Awaiting official PDFs')}: {missingOfficial.join(', ')}
              </p>
            )}
            <p className="mt-1 text-[11px] opacity-90">
              {t(
                'workspace.copilot.generationFallbackBadge',
                'Deterministic extractive fallback (external LLM disabled)',
              )}
            </p>
          </aside>
        )}

        <form onSubmit={ask} className="space-y-4" aria-label="Ask about evidence">
          <Input
            label={t('workspace.copilot.askLabel', 'Question')}
            name="question"
            required
            minLength={1}
            maxLength={2000}
            placeholder={t(
              'workspace.copilot.askPlaceholder',
              'What does IPCC Table 1.2 specify for diesel net calorific value?',
            )}
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
          />
          <div className="grid items-end gap-3 sm:grid-cols-2">
            <Select
              label={t('workspace.copilot.sourcesLabel', 'Sources to search')}
              name="corpus"
              options={[
                ['tenant_docs', 'My organization documents'],
                ['all', 'My documents and shared references'],
                ['regulatory', 'Shared regulatory references'],
                ['emission_factors', 'Shared factor references'],
              ]}
            />
            <div className="flex flex-wrap items-center gap-2">
              <Button type="submit" disabled={query.busy}>
                {query.busy
                  ? t('workspace.copilot.searching', 'Searching evidence…')
                  : t('workspace.copilot.askSubmit', 'Ask with sources')}
              </Button>
              {query.busy && (
                <Button type="button" variant="secondary" onClick={cancelSearch}>
                  {t('workspace.copilot.cancelSearch', 'Cancel search')}
                </Button>
              )}
            </div>
          </div>
        </form>

        <div role="status" aria-live="polite" className="text-xs text-mist">
          {statusMessage}
        </div>
        <Notice error={query.error} />

        {answers.length > 0 && (
          <section aria-label="Answer history" className="space-y-3 border-t border-mist/20 pt-4">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <h3 className="font-serif text-xl text-registry">Recent answers</h3>
              <Button
                variant="secondary"
                disabled={query.busy}
                onClick={() => {
                  setAnswers([]);
                  setSelectedId(null);
                }}
              >
                Clear recent answers
              </Button>
            </div>
            <p className="text-xs text-mist">
              Up to 10 answers stay in this view’s memory. Each question searches independently. Clearing this view does
              not delete server audit records.
            </p>
            <ol className="grid max-h-72 gap-2 overflow-y-auto sm:grid-cols-2">
              {answers.map((entry) => (
                <li key={entry.id} className="min-w-0">
                  <Button
                    type="button"
                    variant="ghost"
                    aria-pressed={selectedId === entry.id}
                    onClick={() => setSelectedId(entry.id)}
                    className={`h-auto w-full flex-col items-start justify-start rounded-lg border p-3 text-left text-sm ${
                      selectedId === entry.id
                        ? 'border-emerald-500/60 bg-emerald-500/10 text-fg-primary'
                        : 'border-border-subtle bg-bg-canvas text-fg-primary'
                    }`}
                  >
                    <span className="line-clamp-2 break-words">{entry.response.query}</span>
                    <span className="mt-1 block text-xs text-fg-secondary">
                      {selectedId === entry.id ? 'Viewing · ' : ''}
                      {entry.response.insufficient_data
                        ? `Insufficient evidence${entry.response.refusal_reason && entry.response.refusal_reason !== 'none' ? ` (${entry.response.refusal_reason})` : ''}`
                        : entry.response.answer_mode === 'supported_synthesis'
                          ? 'AI synthesis · review required'
                          : 'Grounded extractive answer'}{' '}
                      · {(entry.response.citations || []).length} source(s)
                    </span>
                  </Button>
                </li>
              ))}
            </ol>
          </section>
        )}

        {answers.map((entry) => (
          <div key={entry.id} hidden={selectedId !== entry.id}>
            <EvidenceAnswer answer={entry.response} />
          </div>
        ))}
      </Panel>

      <DocumentComparisonPanel documents={documents} />

      <Panel
        title="Indexed evidence"
        description="Uploads stay in your organization's private corpus. Shared references can only be published by platform operators."
      >
        <a href="/samples/factory-policy-demo.txt" download className="inline-block text-sm text-emerald underline">
          Download synthetic policy for RAG rehearsal
        </a>
        {canWrite && (
          <form onSubmit={addDocument} className="space-y-3" aria-label="Index a source document">
            <Input label="Source document" name="file" type="file" required accept=".txt,.md,.pdf,.csv,.xlsx,.xls,.docx" />
            <p className="text-xs text-mist">
              {isDemoWorkspace
                ? 'Demo sandbox (max 5 uploads, 5 MB each) — do not upload confidential or personal documents.'
                : 'Supported text documents, up to 20 MB. Scanned images require manual text entry; OCR is not implemented.'}
            </p>
            <Button type="submit" disabled={upload.busy}>
              {upload.busy ? 'Indexing document…' : 'Index source document'}
            </Button>
          </form>
        )}
        <Notice error={upload.error} message={upload.message} />
        <Loading state={documents} empty="No source documents indexed yet.">
          <ul className="space-y-2 text-sm text-mist">
            {(documents.data || []).map((doc) => (
              <li key={doc.id} className="break-words">
                {doc.filename} · {doc.chunk_count} passage(s) · {doc.corpus} · {doc.meta_info?.source_status || 'UNREVIEWED'} · ID {doc.id.slice(0, 8)}
              </li>
            ))}
          </ul>
        </Loading>
      </Panel>
      <BenchmarkPanel />
    </div>
  );
}
