// What the sections of the workspace share: reading from the service, running an action, and the parts of a page.
// Every value shown comes from an API response; loading, empty and error states never look like a figure.
import { useCallback, useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import i18n from '../../../i18n';
import { esgGet } from '../../../lib/esgApi';
import { StatusChip } from '../../../components/ui/StatusChip';
import { EmptyState, ErrorState, LoadingState, OfflineState } from '../../../components/ui/States';

export { Button } from '../../../components/ui/Button';
export { Field, Input, Combobox as Select } from '../../../components/ui/Fields';
export { DataTable as Table } from '../../../components/ui/DataTable';
export { formatQuantity, formatTonnes } from '../../../lib/format';

/** What went wrong, in the reader's language. The service explains its own refusals in English; Bangla readers see that said. */
export function errorText(e) {
  const E = (key, options) => i18n.t(`workspace.errors.${key}`, options);
  if (e?.code && i18n.exists(`workspace.errors.${e.code}`)) return E(e.code);
  if (e?.code && i18n.exists(`refusals:${e.code}`)) return i18n.t(`refusals:${e.code}`); // of a section that brings its own (carbon/texts.js)
  if (e?.status === 0) return i18n.t('workspace.common.unreachable');
  if (e?.fromService && e.message) return i18n.language === 'bn' ? E('fromService', { message: e.message }) : e.message;
  return [401, 403, 429, 503].includes(e?.status) ? E(String(e.status)) : E('other', { status: e?.status || '' });
}

/** Keep a choice in the address, so a reload or a shared link shows the same view. */
export function keepInAddress(key, value) {
  const url = new URL(window.location.href);
  if (value) url.searchParams.set(key, value); else url.searchParams.delete(key);
  window.history.replaceState(null, '', url);
}

export function useEsgData(path) {
  const [state, setState] = useState({ path, data: null, error: null, loading: Boolean(path) });
  const reload = useCallback(async () => {
    if (!path) return;
    // An answer to an earlier address is dropped: figures of one period never appear under another.
    const settle = (next) => setState((s) => (s.path === path ? { path, loading: false, ...next } : s));
    setState((s) => ({ path, data: s.path === path ? s.data : null, loading: true, error: null }));
    try {
      const data = await esgGet(path);
      settle({ data, error: null });
    } catch (e) {
      settle({ data: null, error: errorText(e), offline: e?.status === 0 });
    }
  }, [path]);
  useEffect(() => { reload(); }, [reload]);
  return state.path === path ? { ...state, reload } : { data: null, error: null, loading: Boolean(path), reload };
}

// Runs an async action, exposing busy/error/message for the form that triggered it.
export function useAction() {
  const [state, setState] = useState({ busy: false, error: null, message: null, code: null });
  const run = async (fn, success) => {
    setState({ busy: true, error: null, message: null, code: null });
    try {
      const result = await fn();
      setState({ busy: false, error: null, message: typeof success === 'function' ? success(result) : success || null, code: null });
      return result;
    } catch (e) {
      setState({ busy: false, error: errorText(e), message: null, code: e?.code || null });
      return undefined;
    }
  };
  return { ...state, run };
}

/** One part of a section: a heading, one sentence, its actions. Set apart by a line and space, not by a box. */
export function Panel({ title, description, children, actions, className = '', ...rest }) {
  return (
    <section className={`min-w-0 space-y-4 border-t border-border-subtle pt-6 first:border-0 first:pt-0 ${className}`} aria-label={title} {...rest}>
      <header className="flex flex-wrap items-end justify-between gap-x-6 gap-y-3">
        <div className="min-w-0">
          <h2 className="text-h3 font-bold text-fg-primary">{title}</h2>
          {description && <p className="mt-1 max-w-prose text-ui text-fg-secondary">{description}</p>}
        </div>
        {actions}
      </header>
      {children}
    </section>
  );
}

export function Notice({ error, message }) {
  if (error) return <p role="alert" className="border-l-2 border-status-danger bg-status-danger/10 px-3 py-2 text-ui text-status-danger">{error}</p>;
  if (message) return <p role="status" className="border-l-2 border-status-success bg-status-success/10 px-3 py-2 text-ui text-status-success">{message}</p>;
  return null;
}

/** A request that failed, in place of what it was to bring. */
export const Failure = ({ error, onRetry }) => (error?.status === 0 ? <OfflineState onRetry={onRetry} /> : <ErrorState message={errorText(error)} onRetry={onRetry} />);

/** `tall` keeps room for a long table, so that what follows it does not jump when the records arrive. */
export function Loading({ state, empty, tall = false, children }) {
  if (state.loading && !state.data) return <LoadingState rows={tall ? 10 : 3} />;
  if (state.error) return state.offline ? <OfflineState onRetry={state.reload} /> : <ErrorState message={state.error} onRetry={state.reload} />;
  const items = Array.isArray(state.data) ? state.data : state.data?.items;
  if (items && items.length === 0) return <EmptyState>{empty}</EmptyState>;
  return children;
}

// Demo accounts are named by their job; any other account keeps the subject the identity provider gave it.
export function personName(sub, t) {
  if (!sub) return '—';
  if (sub === 'system:document-reader') return t('workspace.person.reader');
  if (!String(sub).startsWith('demo-')) return sub;
  const role = String(sub).match(/-(contributor|reviewer|auditor|steward|supplier)$/)?.[1] || 'owner';
  return t(`workspace.person.${role}`);
}

/** "activity.approve" in words. The code itself stays in the exported audit trail. */
export function auditText(action, t) {
  const [entity, verb] = String(action).split('.');
  return `${t(`workspace.audit.entity.${entity}`, entity)}: ${t(`workspace.audit.verb.${verb}`, verb || '')}`;
}

const STATUS_TONE = {
  APPROVED: 'success', LOCKED: 'success', PUBLISHED: 'success', POSTED: 'success', CALCULATED: 'success', APPLIED: 'success',
  SUBMITTED: 'waiting', UPLOADED: 'waiting', PROCESSING: 'waiting', NEEDS_REVIEW: 'waiting', IN_REVIEW: 'waiting', EXTRACTED: 'waiting', PENDING: 'waiting', PARTIAL: 'waiting',
  REJECTED: 'danger', MISSING_DATA: 'danger', UNKNOWN_PROFILE: 'danger',
};

export function StatusBadge({ status }) {
  const { t } = useTranslation();
  return <StatusChip tone={STATUS_TONE[status]} strike={status === 'SUPERSEDED'} data-status={status}>{t(`workspace.status.${status}`, status)}</StatusChip>;
}

// Read form fields into an object, dropping empty strings so optional API fields stay unset.
export function formValues(form) {
  return Object.fromEntries([...new FormData(form).entries()].filter(([, v]) => v !== ''));
}
