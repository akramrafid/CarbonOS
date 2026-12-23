'use client';

// Five distinct steps from prepared data to a compliance outcome, so a generated report is never read as assurance.
import Link from 'next/link';
import { useTranslation } from 'react-i18next';
import { StepFlow } from '../../../../components/ui/StepFlow';
import { sectionHref } from '../../../../config/workspaceSections';
import { assuranceLadder } from './complianceModel';

const TEXT = { prepared: 'prepared', evidence: 'evidence', internalReview: 'internalReview', independentVerification: 'independent', regulatoryCompliance: 'regulatory' };
const LABEL = { done: 'stateDone', todo: 'stateTodo', unknown: 'stateUnknown', outside: 'stateOutside' };

export default function AssuranceLadder({ period, report, snapshotCount }) {
  const { t } = useTranslation();
  const C = (key, options) => t(`workspace.compliance.${key}`, options);
  return (
    <div data-assurance-ladder className="space-y-3">
      <div>
        <h3 className="text-base font-semibold text-fg-primary">{C('ladderTitle')}</h3>
        <p className="max-w-prose text-ui text-fg-secondary">{C('ladderNote')}</p>
      </div>
      <StepFlow columns label={C('ladderTitle')} steps={assuranceLadder({ period, report, snapshotCount }).map((s) => ({
        id: s.id, title: C(TEXT[s.id]), label: C(LABEL[s.state]), state: s.state === 'outside' ? 'unknown' : s.state,
        detail: <>{s.id === 'evidence' && s.detail && <span className="block font-medium text-fg-primary">{C('evidenceCount', { n: s.detail.withEvidence, total: s.detail.total })}</span>}{C(`${TEXT[s.id]}How`)}</>,
        action: s.state === 'todo' && ['prepared', 'internalReview'].includes(s.id) && <Link href={sectionHref('periods', period ? { period: period.id } : {})} className="text-ui font-semibold text-accent underline underline-offset-4">{C('open')}</Link>,
      }))} />
    </div>
  );
}
