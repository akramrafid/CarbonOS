import { useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { esgSend } from '../../../lib/esgApi';
import { buildComparisonRecord, downloadEvidenceRecord, validateDocumentAnswer } from '../../../lib/evidenceRecord';
import { Button, Input, Loading, Notice, Panel, Select, errorText, useAction } from './ui';
import EvidenceAnswer from './EvidenceAnswer';

/** The same question put to two documents, each answered from its own source only. */
export default function DocumentComparisonPanel({ documents }) {
  const { t } = useTranslation();
  const D = (key, options) => t(`workspace.comparePage.${key}`, options);
  const [comparison, setComparison] = useState(null);
  const [selectionError, setSelectionError] = useState(null);
  const nextId = useRef(0);
  const action = useAction();
  const sources = documents.data || [];
  const options = [['', D('choose')], ...sources.map((doc) => [doc.id, `${doc.filename} (${doc.id.slice(0, 8)})`])];

  const compare = async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const values = new FormData(form);
    const ids = [values.get('first_document'), values.get('second_document')];
    if (ids[0] === ids[1]) {
      setSelectionError(D('same'));
      form.elements.namedItem('second_document').focus();
      return;
    }
    setSelectionError(null);
    setComparison(null);
    const question = String(values.get('comparison_question'));
    const result = await action.run(async () => {
      const results = await Promise.allSettled(ids.map(async (id) => validateDocumentAnswer(
        await esgSend('POST', '/api/esg/query', { query: question, corpus: 'all', top_k: 5, document_ids: [id] }), id, question)));
      return { id: ++nextId.current, question, receivedAt: new Date().toISOString(), sources: results.map((item, i) => {
        const doc = sources.find((source) => source.id === ids[i]);
        return {
          document: { id: doc.id, filename: doc.filename, corpus: doc.corpus, source_status: doc.meta_info?.source_status || 'UNREVIEWED' },
          response: item.status === 'fulfilled' ? item.value : null,
          error: item.status === 'rejected' ? errorText(item.reason) : null,
        };
      }) };
    });
    if (result) setComparison(result);
  };

  return (
    <Panel title={D('title')} description={D('description')}>
      <Loading state={documents} empty={D('two')}>
        {sources.length < 2 ? <p className="text-ui text-fg-secondary">{D('two')}</p> : (
          <form onSubmit={compare} className="max-w-3xl space-y-4" aria-label={D('title')}>
            <div className="grid gap-4 sm:grid-cols-2">
              <Select label={D('first')} name="first_document" options={options} required disabled={action.busy} />
              <Select label={D('second')} name="second_document" options={options} required disabled={action.busy} error={selectionError} onChange={() => setSelectionError(null)} />
            </div>
            <Input label={t('workspace.copilot.askLabel')} name="comparison_question" required maxLength={2000} pattern=".*\S.*" disabled={action.busy} hint={D('example')} />
            <Button type="submit" variant="secondary" disabled={action.busy}>{D(action.busy ? 'busy' : 'compare')}</Button>
          </form>
        )}
      </Loading>
      <Notice error={action.error} />
      {comparison && (
        <section key={comparison.id} aria-label={D('results')} className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <p role="status" className="text-ui text-fg-primary">{D('received', { count: comparison.sources.filter((source) => source.response).length })}</p>
            <Button size="sm" onClick={() => downloadEvidenceRecord(buildComparisonRecord(comparison), 'CarbonOS-document-comparison.json')}>{D('download')}</Button>
          </div>
          <p className="max-w-prose text-ui text-fg-secondary">{D('note')}</p>
          <div className="grid min-w-0 gap-8 lg:grid-cols-2">
            {comparison.sources.map((source) => (
              <section key={source.document.id} aria-label={source.document.filename} className="min-w-0 space-y-3">
                <h3 className="break-words text-base font-semibold text-fg-primary">{source.document.filename}</h3>
                {source.response ? <EvidenceAnswer answer={source.response} /> : <Notice error={source.error} />}
              </section>
            ))}
          </div>
        </section>
      )}
    </Panel>
  );
}
