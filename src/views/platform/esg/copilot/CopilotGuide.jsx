'use client';

// Questions to start with. The Copilot quotes documents with their page, and reads stored results of the ledger. It never
// calculates an inventory, changes a record or approves anything.
import { useTranslation } from 'react-i18next';
import { Button } from '../ui';
import { useWorkspace } from '../../../../context/WorkspaceContext';

const QUESTIONS = {
  askRecords: ['scope2Change', 'documents', 'period', 'disclosure'],
  askDocuments: ['ncv', 'factor', 'marketBased', 'policy'],
};

export default function CopilotGuide({ onAsk }) {
  const { t } = useTranslation();
  const workspace = useWorkspace();
  return (
    <div className="space-y-4" data-copilot-guide>
      <p className="max-w-prose text-ui text-fg-secondary">
        {workspace?.organizationName
          ? t('workspace.copilot.context', { org: workspace.organizationName })
          : t('workspace.copilot.contextNone')}
      </p>
      <p className="max-w-prose text-ui text-fg-secondary">
        {t('workspace.copilot.readOnly')}
      </p>
      <div className="grid gap-8 lg:grid-cols-2">
        {Object.entries(QUESTIONS).map(([group, questions]) => (
          <section key={group} aria-label={t(`workspace.copilot.${group}`)} className="space-y-2">
            <h2 className="text-base font-semibold text-fg-primary">{t(`workspace.copilot.${group}`)}</h2>
            <p className="max-w-prose text-ui text-fg-secondary">{t(`workspace.copilot.${group}Note`)}</p>
            <ul className="space-y-1">
              {questions.map((id) => (
                <li key={id}><Button variant="link" className="text-left" onClick={() => onAsk(t(`workspace.copilot.q.${id}`))}>{t(`workspace.copilot.q.${id}`)}</Button></li>
              ))}
            </ul>
          </section>
        ))}
      </div>
    </div>
  );
}
