'use client';

// Lazy-loaded review-only Document Intelligence suggestions panel for Evidence Vault.
// Displays strict typed extraction proposals (`human_verification_status === "unverified"`),
// explicit missing/invalid/ambiguous/abstained states, engine readiness, and optional
// human-confirmed manual entry via existing POST /api/esg/bills/{id}/values.
import { useMemo, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { esgSend } from '../../../../lib/esgApi';
import { Button, Input, Notice, Panel, Table, useAction, useEsgData } from '../ui';
import { formatSuggestionConfidence, isManualEntryEligible } from './evidenceModel';

const FIELD_STATE_KEYS = {
  extracted: ['workspace.evidence.suggestionStateExtracted', 'Unverified proposal'],
  missing: ['workspace.evidence.suggestionStateMissing', 'Missing in document'],
  invalid: ['workspace.evidence.suggestionStateInvalid', 'Invalid value or unit'],
  ambiguous: ['workspace.evidence.suggestionStateAmbiguous', 'Ambiguous conflict'],
  abstained: ['workspace.evidence.suggestionStateAbstained', 'Abstained (low OCR confidence)'],
};

export default function ExtractionSuggestionsPanel({
  billId,
  billStatus,
  existingValues = [],
  canWrite,
  onLocate,
  onEntered,
}) {
  const { t } = useTranslation();
  const suggestions = useEsgData(`/api/esg/bills/${billId}/extraction-suggestions`);
  const readiness = useEsgData('/api/esg/document-intelligence/status');
  const action = useAction();
  const [draft, setDraft] = useState(null);

  const liveKeys = useMemo(() => {
    const s = new Set();
    (existingValues || []).forEach((v) => {
      if (v.parameter_key && ['extracted', 'confirmed', 'corrected', 'entered'].includes(String(v.status))) {
        s.add(v.parameter_key);
      }
    });
    return s;
  }, [existingValues]);

  const data = suggestions.data;
  const fields = data?.fields || [];
  const engines = readiness.data?.engines || [];

  const submitEntry = async () => {
    if (!draft || !draft.value.trim()) return;
    const ok = await action.run(
      () => esgSend('POST', `/api/esg/bills/${billId}/values`, {
        parameter_key: draft.parameter_key,
        value: draft.value.trim(),
        unit: draft.unit.trim() || undefined,
        group_index: draft.group_index || '',
        comment: draft.comment.trim() || 'Reviewed from unverified extraction suggestion',
      }),
      t('workspace.evidence.manualEntrySaved', 'Manual value recorded for human review.'),
    );
    if (ok) {
      setDraft(null);
      if (onEntered) onEntered();
    }
  };

  return (
    <Panel
      title={t('workspace.evidence.suggestionsTitle', 'Extraction suggestions (review only)')}
      description={t(
        'workspace.evidence.suggestionsDescription',
        'Unverified proposals from the local extractor. Suggestions never verify values, approve factors, or post to the ledger.',
      )}
    >
      <div className="space-y-4" data-extraction-suggestions={billId}>
        {suggestions.loading && !data && (
          <p role="status" className="text-ui text-fg-secondary">
            {t('workspace.evidence.loadingSuggestions', 'Loading extraction suggestions…')}
          </p>
        )}
        {suggestions.error && <Notice error={suggestions.error} />}

        {data && (
          <>
            <div className="flex flex-wrap items-center gap-2 rounded-control border border-border-subtle bg-bg-canvas px-3 py-2 text-caption text-fg-secondary">
              <span className="font-semibold text-fg-primary" data-suggestion-status={data.status}>
                {t('workspace.evidence.extractionStatus', 'Status')}: {data.status}
              </span>
              <span>·</span>
              <span className="font-mono" data-suggestion-method={data.extraction_method}>
                {data.extraction_method} v{data.extraction_version}
              </span>
              <span>·</span>
              <span>{t('workspace.evidence.coordSpace', 'Coordinates')}: {data.coord_space}</span>
              <span>·</span>
              <span className="font-medium text-status-warning" data-unverified-notice>
                {t('workspace.evidence.unverifiedOnly', 'Unverified — human confirmation required')}
              </span>
            </div>

            {Array.isArray(data.warnings) && data.warnings.length > 0 && (
              <ul className="space-y-1 rounded-control border border-status-warning bg-bg-canvas px-3 py-2 text-caption text-fg-secondary">
                {data.warnings.map((w, idx) => (
                  <li key={idx}>{w}</li>
                ))}
              </ul>
            )}

            {data.status === 'unavailable' || data.status === 'failed' ? (
              <p className="rounded-control border border-dashed border-border-subtle p-3 text-ui text-fg-secondary" data-suggestions-unavailable>
                {t(
                  'workspace.evidence.suggestionsUnavailable',
                  'Automated suggestions are unavailable for this document. Continue using the verified manual review workflow above.',
                )}
              </p>
            ) : (
              <Table
                caption={t('workspace.evidence.suggestionsTitle', 'Extraction suggestions (review only)')}
                rows={fields}
                columns={[
                  {
                    key: 'parameter_key',
                    label: t('workspace.evidence.parameter', 'Parameter'),
                    render: (f) => (
                      <span className="font-mono text-caption text-fg-primary">
                        {f.parameter_key}
                        {f.group_index ? <span className="block text-fg-muted">{f.group_index}</span> : null}
                      </span>
                    ),
                  },
                  {
                    key: 'state',
                    label: t('workspace.evidence.suggestionState', 'Proposal state'),
                    render: (f) => {
                      const pair = FIELD_STATE_KEYS[f.state] || FIELD_STATE_KEYS.abstained;
                      return (
                        <div className="text-caption">
                          <span className="font-medium text-fg-primary" data-proposal-state={f.state}>
                            {t(pair[0], pair[1])}
                          </span>
                          {f.abstain_reason ? (
                            <span className="block font-mono text-fg-secondary">{f.abstain_reason}</span>
                          ) : null}
                          {Array.isArray(f.candidates_observed) && f.candidates_observed.length > 1 ? (
                            <span className="block text-fg-secondary">
                              {t('workspace.evidence.candidates', 'Observed')}: {f.candidates_observed.join(' / ')}
                            </span>
                          ) : null}
                        </div>
                      );
                    },
                  },
                  {
                    key: 'value',
                    label: t('workspace.evidence.value', 'Value'),
                    render: (f) => (
                      <span className="text-caption tabular-nums text-fg-primary">
                        {f.value ?? '—'} {f.value && f.unit ? f.unit : ''}
                      </span>
                    ),
                  },
                  {
                    key: 'raw_text',
                    label: t('workspace.evidence.found', 'Found in document'),
                    render: (f) => <q className="text-caption text-fg-secondary">{f.raw_text || '—'}</q>,
                  },
                  {
                    key: 'model_confidence',
                    label: t('workspace.evidence.modelConfidence', 'Model confidence'),
                    render: (f) => {
                      const pct = formatSuggestionConfidence(f.model_confidence);
                      return <span className="font-mono text-caption">{pct === null ? '—' : `${pct}%`}</span>;
                    },
                  },
                  {
                    key: 'actions',
                    label: '',
                    render: (f) => (
                      <div className="flex flex-wrap gap-2">
                        {f.page && Array.isArray(f.bbox) && onLocate ? (
                          <Button variant="link" size="sm" onClick={() => onLocate(f)}>
                            {t('workspace.evidence.locatePage', { page: f.page, defaultValue: `Locate p.${f.page}` })}
                          </Button>
                        ) : null}
                        {isManualEntryEligible(f, { canWrite, billStatus, liveKeys }) ? (
                          <Button
                            variant="secondary"
                            size="sm"
                            onClick={() => setDraft({
                              parameter_key: f.parameter_key,
                              group_index: f.group_index || '',
                              value: f.value || '',
                              unit: f.unit || '',
                              comment: '',
                            })}
                          >
                            {t('workspace.evidence.prefillManual', 'Prefill entry')}
                          </Button>
                        ) : null}
                      </div>
                    ),
                  },
                ]}
              />
            )}

            {draft && (
              <div className="space-y-3 rounded-surface border border-border-subtle bg-bg-canvas p-3" data-suggestion-entry-form>
                <p className="text-caption font-medium text-fg-primary">
                  {t('workspace.evidence.confirmManualEntry', 'Review and confirm before recording')}:{' '}
                  <span className="font-mono">{draft.parameter_key}</span>
                </p>
                <Notice error={action.error} message={action.message} />
                <div className="grid gap-2 sm:grid-cols-3">
                  <Input
                    label={t('workspace.evidence.value', 'Value')}
                    value={draft.value}
                    onChange={(e) => setDraft((d) => ({ ...d, value: e.target.value }))}
                  />
                  <Input
                    label={t('workspace.evidence.unit', 'Unit')}
                    value={draft.unit}
                    onChange={(e) => setDraft((d) => ({ ...d, unit: e.target.value }))}
                  />
                  <Input
                    label={t('workspace.evidence.comment', 'Comment')}
                    value={draft.comment}
                    maxLength={2000}
                    onChange={(e) => setDraft((d) => ({ ...d, comment: e.target.value }))}
                  />
                </div>
                <div className="flex flex-wrap gap-2">
                  <Button onClick={submitEntry} disabled={action.busy || !draft.value.trim()}>
                    {t('workspace.evidence.submitManualEntry', 'Save manual entry')}
                  </Button>
                  <Button variant="ghost" onClick={() => setDraft(null)} disabled={action.busy}>
                    {t('workspace.evidence.cancelEntry', 'Cancel')}
                  </Button>
                </div>
              </div>
            )}
          </>
        )}

        {engines.length > 0 && (
          <div className="rounded-control border border-border-subtle bg-bg-canvas p-3 text-caption text-fg-secondary" data-engine-readiness>
            <p className="font-semibold text-fg-primary">
              {t('workspace.evidence.engineReadinessTitle', 'Local engine availability & evaluation scope')}
            </p>
            <p className="mt-1">
              {t(
                'workspace.evidence.realWorldNotEvaluable',
                'Real-world utility bill accuracy: NOT EVALUABLE (0 consented real bills annotated). Local extraction results remain review-only.',
              )}
            </p>
            <ul className="mt-2 grid gap-1.5 sm:grid-cols-2">
              {engines.map((eng) => (
                <li key={eng.id} className="flex items-start justify-between gap-2 rounded border border-border-subtle px-2.5 py-1.5">
                  <span className="font-medium text-fg-primary">{eng.label}</span>
                  <span className="shrink-0 font-mono text-fg-secondary">{eng.status}</span>
                </li>
              ))}
            </ul>
          </div>
        )}
      </div>
    </Panel>
  );
}
