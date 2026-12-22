'use client';

import React, { useId, useState } from 'react';
import { useTranslation } from 'react-i18next';
import {
  AlertCircle,
  AlertTriangle,
  CheckCircle2,
  ChevronDown,
  Info,
  RefreshCw,
  WifiOff,
  X,
} from '@/components/ui/icons';
import { Button } from './Button';
import { Modal } from './Modal';
import { MotionDisclosure } from './MotionPrimitives';

const ALERT_TONES = {
  info: {
    icon: Info,
    label: 'Information',
    classes: 'border-border-strong bg-bg-elevated text-fg-primary',
    iconClass: 'text-secondary-accent',
  },
  success: {
    icon: CheckCircle2,
    label: 'Confirmed',
    classes: 'border-accent/40 bg-accent/10 text-fg-primary',
    iconClass: 'text-accent',
  },
  warning: {
    icon: AlertTriangle,
    label: 'Notice',
    classes: 'border-amber-600/40 dark:border-amber-400/40 bg-amber-500/10 text-fg-primary',
    iconClass: 'text-amber-800 dark:text-amber-300',
  },
  error: {
    icon: AlertCircle,
    label: 'Error',
    classes: 'border-rose-600/40 dark:border-rose-400/40 bg-rose-500/10 text-fg-primary',
    iconClass: 'text-rose-700 dark:text-rose-300',
  },
};

export function Alert({ variant = 'info', title, children, action, className = '' }) {
  const tone = ALERT_TONES[variant] || ALERT_TONES.info;
  const Icon = tone.icon;
  const isAssertive = variant === 'error';

  return (
    <div
      role={isAssertive ? 'alert' : 'status'}
      className={`rounded-xl border p-4 flex items-start gap-3 ${tone.classes} ${className}`}
    >
      <Icon className={`w-5 h-5 shrink-0 mt-0.5 ${tone.iconClass}`} aria-hidden="true" />
      <div className="flex-1 min-w-0 space-y-1">
        <div className="flex items-center gap-2 flex-wrap">
          <span className="font-mono text-[10px] font-bold uppercase tracking-wider text-fg-muted">
            {tone.label}
          </span>
          {title && <h4 className="text-sm font-semibold text-fg-primary">{title}</h4>}
        </div>
        {children && <div className="text-xs text-fg-secondary leading-relaxed">{children}</div>}
      </div>
      {action && <div className="shrink-0">{action}</div>}
    </div>
  );
}

export function Accordion({ items = [], defaultOpenId = null }) {
  const [openId, setOpenId] = useState(defaultOpenId);
  const baseId = useId();

  return (
    <div className="divide-y divide-border-subtle rounded-xl border border-border-subtle bg-bg-surface">
      {items.map((item) => {
        const isOpen = openId === item.id;
        const panelId = `${baseId}-panel-${item.id}`;
        const triggerId = `${baseId}-trigger-${item.id}`;
        return (
          <div key={item.id}>
            <button
              id={triggerId}
              type="button"
              aria-expanded={isOpen}
              aria-controls={panelId}
              onClick={() => setOpenId(isOpen ? null : item.id)}
              className="w-full flex items-center justify-between gap-4 px-4 py-3.5 min-h-[44px] text-left text-sm font-semibold text-fg-primary hover:bg-bg-elevated transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent"
            >
              <span>{item.title}</span>
              <ChevronDown
                className={`w-4 h-4 text-fg-muted shrink-0 transition-transform duration-200 ${
                  isOpen ? 'rotate-180' : ''
                }`}
                aria-hidden="true"
              />
            </button>
            <MotionDisclosure open={isOpen}>
              <div
                id={panelId}
                role="region"
                aria-labelledby={triggerId}
                className="px-4 pb-4 text-xs text-fg-secondary leading-relaxed"
              >
                {item.content}
              </div>
            </MotionDisclosure>
          </div>
        );
      })}
    </div>
  );
}

export function ConfirmDialog({
  isOpen,
  onClose,
  onConfirm,
  title,
  description,
  confirmLabel = 'Confirm',
  cancelLabel = 'Cancel',
  destructive = false,
  loading = false,
}) {
  return (
    <Modal isOpen={isOpen} onClose={onClose} title={title} size="sm">
      <div className="space-y-5">
        <p className="text-sm text-fg-secondary leading-relaxed">{description}</p>
        <div className="flex items-center justify-end gap-3 pt-2 border-t border-border-subtle">
          <Button variant="secondary" size="sm" onClick={onClose} disabled={loading}>
            {cancelLabel}
          </Button>
          <Button
            variant={destructive ? 'destructive' : 'primary'}
            size="sm"
            onClick={onConfirm}
            loading={loading}
          >
            {confirmLabel}
          </Button>
        </div>
      </div>
    </Modal>
  );
}

export function ErrorState({
  title = 'Unable to load data',
  message = 'The service returned an unexpected error. Your existing records have not been altered.',
  onRetry,
  retryLabel = 'Retry request',
}) {
  return (
    <div
      role="alert"
      className="rounded-2xl border border-rose-600/30 dark:border-rose-400/30 bg-bg-surface p-6 text-center space-y-3"
    >
      <div className="w-10 h-10 rounded-xl bg-rose-500/10 border border-rose-500/25 mx-auto flex items-center justify-center">
        <AlertCircle className="w-5 h-5 text-rose-700 dark:text-rose-300" aria-hidden="true" />
      </div>
      <h3 className="text-base font-bold text-fg-primary">{title}</h3>
      <p className="text-xs text-fg-secondary max-w-md mx-auto leading-relaxed">{message}</p>
      {onRetry && (
        <div className="pt-1">
          <Button
            variant="secondary"
            size="sm"
            onClick={onRetry}
            leftIcon={<RefreshCw className="w-3.5 h-3.5" />}
          >
            {retryLabel}
          </Button>
        </div>
      )}
    </div>
  );
}

export function OfflineState({
  title = 'Backend connection unavailable',
  message = 'Live verification APIs cannot be reached right now. No live observations are being fabricated.',
  onRetry,
  onLaunchDemo,
}) {
  return (
    <div
      role="status"
      className="rounded-2xl border border-border-strong bg-bg-surface p-6 text-center space-y-3"
    >
      <div className="w-10 h-10 rounded-xl bg-bg-muted border border-border-subtle mx-auto flex items-center justify-center">
        <WifiOff className="w-5 h-5 text-fg-secondary" aria-hidden="true" />
      </div>
      <h3 className="text-base font-bold text-fg-primary">{title}</h3>
      <p className="text-xs text-fg-secondary max-w-md mx-auto leading-relaxed">{message}</p>
      <div className="flex items-center justify-center gap-3 flex-wrap pt-1">
        {onRetry && (
          <Button variant="secondary" size="sm" onClick={onRetry}>
            Retry connection
          </Button>
        )}
        {onLaunchDemo && (
          <Button variant="ghost" size="sm" onClick={onLaunchDemo}>
            Open labeled demo sample
          </Button>
        )}
      </div>
    </div>
  );
}

export function FilterChips({ chips = [], onRemove, onClearAll }) {
  const { t } = useTranslation();
  if (!chips.length) return null;
  return (
    <div className="flex flex-wrap items-center gap-2" role="region" aria-label={t('a11y.activeFilters')}>
      {chips.map((chip) => (
        <span
          key={chip.id}
          className="inline-flex items-center gap-1.5 rounded-full border border-border-strong bg-bg-elevated px-3 py-1 text-xs font-medium text-fg-primary"
        >
          <span>{chip.label}</span>
          {onRemove && (
            <button
              type="button"
              onClick={() => onRemove(chip.id)}
              aria-label={`Remove filter ${chip.label}`}
              className="rounded-full p-0.5 text-fg-muted hover:text-fg-primary focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent"
            >
              <X className="w-3 h-3" aria-hidden="true" />
            </button>
          )}
        </span>
      ))}
      {onClearAll && (
        <button
          type="button"
          onClick={onClearAll}
          className="text-xs font-semibold text-accent hover:underline min-h-[32px] px-2 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent rounded"
        >
          Clear all
        </button>
      )}
    </div>
  );
}

export function Pagination({ page = 1, totalPages = 1, onPageChange }) {
  const { t } = useTranslation();
  const safeTotal = Math.max(1, totalPages);
  return (
    <nav aria-label={t('a11y.pagination')} className="flex items-center justify-between gap-4 pt-3 border-t border-border-subtle">
      <span className="text-xs font-mono tabular-nums text-fg-muted">
        Page {page} of {safeTotal}
      </span>
      <div className="flex items-center gap-2">
        <Button
          variant="secondary"
          size="sm"
          disabled={page <= 1}
          onClick={() => onPageChange?.(page - 1)}
        >
          Previous
        </Button>
        <Button
          variant="secondary"
          size="sm"
          disabled={page >= safeTotal}
          onClick={() => onPageChange?.(page + 1)}
        >
          Next
        </Button>
      </div>
    </nav>
  );
}

export function AuditTimeline({ events = [] }) {
  if (!events.length) {
    return <p className="text-xs text-fg-muted py-4">No audit events recorded for this scope.</p>;
  }
  return (
    <ol className="relative border-l border-border-strong ml-2 space-y-4">
      {events.map((ev) => (
        <li key={ev.id} className="pl-5 relative">
          <span
            aria-hidden="true"
            className="absolute -left-1.5 top-1.5 w-3 h-3 rounded-full bg-accent border-2 border-bg-surface"
          />
          <div className="flex flex-wrap items-baseline justify-between gap-2">
            <span className="font-mono text-xs font-semibold text-fg-primary">{ev.action}</span>
            <time className="font-mono text-[11px] tabular-nums text-fg-muted">{ev.timestamp}</time>
          </div>
          <p className="text-xs text-fg-secondary mt-0.5">{ev.detail}</p>
          {ev.actor && (
            <p className="font-mono text-[11px] text-fg-muted mt-0.5">Actor: {ev.actor}</p>
          )}
        </li>
      ))}
    </ol>
  );
}
