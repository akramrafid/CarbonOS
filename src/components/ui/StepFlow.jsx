'use client';

// A sequence somebody works through, in order. Each step says its state in words, what it needs, and who acts next.
// It only shows what the service reports: a step cannot be ticked here.
import { useTranslation } from 'react-i18next';
import { StatusChip } from './StatusChip';

const TONE = { done: 'success', current: 'waiting', todo: 'neutral', blocked: 'danger', attention: 'waiting', unknown: 'neutral' };

/** steps: [{ id, title, state: done | current | todo | blocked | attention (open points) | unknown, detail, action, label?, roomy? }]
    `label` replaces the word for the state; `roomy` keeps the place of a sentence and a link that arrive later. */
export function StepFlow({ label, steps, columns = false }) {
  const { t } = useTranslation();
  return (
    <ol aria-label={label} className={columns ? 'grid gap-x-6 gap-y-5 sm:grid-cols-2 xl:grid-flow-col xl:auto-cols-fr xl:grid-cols-none' : 'space-y-5'}>
      {steps.map((step, i) => (
        <li key={step.id} data-step={step.id} data-step-state={step.state} aria-current={step.state === 'current' ? 'step' : undefined}
          className={`min-w-0 border-t-2 pt-3 ${step.roomy ? 'min-h-32' : ''} ${step.state === 'done' ? 'border-status-success' : step.state === 'blocked' ? 'border-status-danger' : ['current', 'attention'].includes(step.state) ? 'border-status-warning' : 'border-border-subtle'}`}>
          <p className="flex flex-wrap items-baseline justify-between gap-x-3">
            <span className="font-semibold text-fg-primary"><span className="mr-1.5 tabular-nums text-fg-muted">{i + 1}.</span>{step.title}</span>
            <StatusChip tone={TONE[step.state]}>{step.label || t(`workspace.flow.${step.state}`)}</StatusChip>
          </p>
          {step.detail && <div className="mt-1 text-ui text-fg-secondary">{step.detail}</div>}
          {step.action && <div className="mt-3">{step.action}</div>}
        </li>
      ))}
    </ol>
  );
}
