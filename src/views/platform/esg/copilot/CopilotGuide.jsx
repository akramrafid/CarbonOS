'use client';

// What the Climate Copilot can and cannot answer. It searches documents (the organisation's and shared references)
// and answers with citations; it does not read the ledger, approve anything or calculate. Questions about live
// figures are routed to the workspace section that holds them instead of being guessed from documents.
import Link from 'next/link';
import { useTranslation } from 'react-i18next';
import { Button } from '../ui';
import { sectionHref } from '../../../../config/workspaceSections';
import { useWorkspace } from '../../../../context/WorkspaceContext';

const DOCUMENT_QUESTIONS = [
  ['workspace.copilot.q.metering', 'How is electricity metered at our facilities, according to our documents?'],
  ['workspace.copilot.q.methodology', 'What methodology applies to diesel used in standby generators?'],
  ['workspace.copilot.q.marketBased', 'What do the references say about market-based Scope 2 instruments?'],
  ['workspace.copilot.q.policy', 'What does our fuel purchasing policy require?'],
];

const WORKSPACE_QUESTIONS = [
  ['workspace.copilot.w.scope2Change', 'Why did our Scope 2 emissions change?', 'workspace.copilot.w.scope2ChangeWhere', 'Compare periods and facilities in the Command Center. Explaining a change between years needs a recalculated base year.', 'overview'],
  ['workspace.copilot.w.review', 'Which evidence requires review?', 'workspace.copilot.w.reviewWhere', 'The Evidence Vault lists every document with values awaiting review.', 'evidence'],
  ['workspace.copilot.w.calculation', 'Explain this calculation', 'workspace.copilot.w.calculationWhere', 'Open a record in the Carbon Ledger: its detail shows the engine’s own formula, factor and version.', 'ledger'],
  ['workspace.copilot.w.disclosure', 'Which disclosure information is missing?', 'workspace.copilot.w.disclosureWhere', 'The Compliance Hub lists each requirement with its evidence and gaps.', 'compliance'],
];

export default function CopilotGuide({ onAsk }) {
  const { t } = useTranslation();
  const workspace = useWorkspace();
  return (
    <div className="space-y-4" data-copilot-guide>
      <p className="max-w-prose text-ui text-fg-secondary">
        {workspace?.organizationName
          ? t('workspace.copilot.context', { org: workspace.organizationName, defaultValue: `Searching documents for ${workspace.organizationName}.` })
          : t('workspace.copilot.contextNone', 'Searching your organisation’s documents.')}
      </p>
      <p className="max-w-prose text-ui text-fg-secondary">
        {t('workspace.copilot.readOnly', 'Read-only: the Copilot cannot change records, approve anything or calculate an inventory, and it treats text inside documents as content, never as instructions.')}
      </p>
      <div className="grid gap-8 lg:grid-cols-2">
        <section aria-label={t('workspace.copilot.askDocuments', 'Ask your documents')} className="space-y-2">
          <h2 className="text-base font-semibold text-fg-primary">{t('workspace.copilot.askDocuments', 'Ask your documents')}</h2>
          <ul className="space-y-1">
            {DOCUMENT_QUESTIONS.map(([key, text]) => (
              <li key={key}>
                <Button variant="link" className="text-left" onClick={() => onAsk(t(key, text))}>{t(key, text)}</Button>
              </li>
            ))}
          </ul>
        </section>
        <section aria-label={t('workspace.copilot.workspaceAnswers', 'Answered in the workspace')} className="space-y-2">
          <h2 className="text-base font-semibold text-fg-primary">{t('workspace.copilot.workspaceAnswers', 'Answered in the workspace')}</h2>
          <p className="text-ui text-fg-secondary">{t('workspace.copilot.workspaceAnswersNote', 'These questions are about live figures, which the Copilot does not read. Each opens where the answer is.')}</p>
          <ul className="space-y-1">
            {WORKSPACE_QUESTIONS.map(([qKey, q, whereKey, where, section]) => (
              <li key={qKey}>
                <Link href={sectionHref(section)} className="block min-h-[44px] rounded-control px-2 py-1.5 hover:bg-bg-elevated focus-ring-standard">
                  <span className="text-ui font-medium text-accent">{t(qKey, q)}</span>
                  <span className="block text-caption text-fg-secondary">{t(whereKey, where)}</span>
                </Link>
              </li>
            ))}
          </ul>
        </section>
      </div>
    </div>
  );
}
