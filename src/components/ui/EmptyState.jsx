import React from 'react';
import { Button } from './Button';
import { SolarInbox } from './PremiumIcon';

/**
 * EmptyState (Phase 7.2)
 * Purposeful empty state with an inline vector illustration, clear explanation,
 * and at most ONE primary action.
 */
export function EmptyState({
  title = 'No records found',
  description = 'Get started by creating a new entry or adjusting your active filters.',
  actionLabel,
  onAction,
  icon,
  className = '',
}) {
  return (
    <div
      className={`w-full rounded-2xl border border-border-subtle bg-bg-surface p-8 text-center flex flex-col items-center justify-center space-y-4 ${className}`.trim()}
    >
      <div
        className="w-16 h-16 rounded-2xl bg-bg-elevated border border-border-subtle flex items-center justify-center text-accent"
        aria-hidden="true"
      >
        {icon || <SolarInbox size={36} className="text-accent" />}
      </div>

      <div className="space-y-1.5 max-w-md">
        <h3 className="text-base font-sans font-semibold text-fg-primary">{title}</h3>
        <p className="text-xs sm:text-sm font-sans text-fg-secondary leading-relaxed">
          {description}
        </p>
      </div>

      {actionLabel && onAction && (
        <div className="pt-1">
          <Button variant="primary" size="md" onClick={onAction}>
            {actionLabel}
          </Button>
        </div>
      )}
    </div>
  );
}

export default EmptyState;
