'use client';

// Five distinct steps from prepared data to a compliance outcome, so a generated report is never read as assurance.
import Link from 'next/link';
import { useTranslation } from 'react-i18next';
import { sectionHref } from '../../../../config/workspaceSections';
import { assuranceLadder } from './complianceModel';

const TEXT = {
  prepared: ['workspace.compliance.prepared', 'Report prepared', 'workspace.compliance.preparedHow', 'A locked, reproducible snapshot exists to export from.', 'periods'],
  evidence: ['workspace.compliance.evidence', 'Evidence available', 'workspace.compliance.evidenceHow', 'Each requirement has supporting data or an approved response.', null],
  internalReview: ['workspace.compliance.internalReview', 'Internal review completed', 'workspace.compliance.internalReviewHow', 'Every requirement is addressed and a second person has locked the period.', 'periods'],
  independentVerification: ['workspace.compliance.independent', 'Independent verification', 'workspace.compliance.independentHow', 'Not recorded in CarbonOS. An assurance provider gives its opinion outside the platform.', null],
  regulatoryCompliance: ['workspace.compliance.regulatory', 'Formal regulatory compliance', 'workspace.compliance.regulatoryHow', 'Not determined by CarbonOS. It prepares information; the regulator or your auditor decides.', null],
};

const STATE = {
  done: ['✓', 'text-accent', 'workspace.compliance.stateDone', 'Done'],
  todo: ['○', 'text-fg-muted', 'workspace.compliance.stateTodo', 'Not yet'],
  unknown: ['–', 'text-fg-muted', 'workspace.compliance.stateUnknown', 'Not known yet'],
  outside: ['↗', 'text-fg-secondary', 'workspace.compliance.stateOutside', 'Outside CarbonOS'],
};

export default function AssuranceLadder({ period, report, snapshotCount }) {
  const { t } = useTranslation();
  const steps = assuranceLadder({ period, report, snapshotCount });
  return (
    <section aria-label={t('workspace.compliance.ladderTitle', 'From data to compliance')} className="rounded-2xl border border-border-subtle bg-bg-canvas p-4" data-assurance-ladder>
      <h3 className="text-sm font-bold text-fg-primary">{t('workspace.compliance.ladderTitle', 'From data to compliance')}</h3>
      <p className="mt-1 text-xs text-fg-secondary">{t('workspace.compliance.ladderNote', 'Five separate steps. Completing the first three neither verifies the inventory nor establishes compliance.')}</p>
      <ol className="mt-3 grid gap-2 sm:grid-cols-5">
        {steps.map((step, idx) => {
          const [labelKey, label, howKey, how, section] = TEXT[step.id];
          const [mark, tone, stateKey, stateLabel] = STATE[step.state];
          return (
            <li key={step.id} className="rounded-xl border border-border-subtle bg-bg-surface p-3" data-step={step.id} data-state={step.state}>
              <p className="flex items-center gap-2 text-xs font-semibold text-fg-primary">
                <span aria-hidden="true" className={`font-mono ${tone}`}>{mark}</span>
                <span>{idx + 1}. {t(labelKey, label)}</span>
              </p>
              <p className={`mt-1 font-mono text-[11px] uppercase ${tone}`}>{t(stateKey, stateLabel)}</p>
              {step.id === 'evidence' && step.detail && (
                <p className="mt-1 text-[11px] text-fg-secondary">
                  {t('workspace.compliance.evidenceCount', { n: step.detail.withEvidence, total: step.detail.total, defaultValue: `${step.detail.withEvidence} of ${step.detail.total} requirements` })}
                </p>
              )}
              <p className="mt-1 text-[11px] text-fg-secondary">{t(howKey, how)}</p>
              {section && step.state !== 'done' && (
                <Link href={sectionHref(section)} className="mt-1 inline-flex min-h-[32px] items-center text-[11px] font-semibold text-accent underline-offset-4 hover:underline">
                  {t('workspace.compliance.open', 'Open Reporting Periods')}
                </Link>
              )}
            </li>
          );
        })}
      </ol>
    </section>
  );
}
