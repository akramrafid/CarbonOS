// Small accessible primitives for the ESG workspace. Every value shown comes from an API response;
// components render explicit loading, empty and error states instead of placeholder numbers.
import { useCallback, useEffect, useId, useState } from 'react';
import { useTranslation } from 'react-i18next';
import i18n from '../../../i18n';
import { esgGet } from '../../../lib/esgApi';
import { Button as UniversalButton } from '../../../components/ui/Button';

// Status 0: the request never reached the service. Everything else carries the service's own explanation.
export const errorText = (e) => (e?.status === 0 ? i18n.t('workspace.common.unreachable') : e.message);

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
      settle({ data: null, error: errorText(e) });
    }
  }, [path]);
  useEffect(() => { reload(); }, [reload]);
  return state.path === path ? { ...state, reload } : { data: null, error: null, loading: Boolean(path), reload };
}

// Runs an async action, exposing busy/error/message for the form that triggered it.
export function useAction() {
  const [state, setState] = useState({ busy: false, error: null, message: null });
  const run = async (fn, success) => {
    setState({ busy: true, error: null, message: null });
    try {
      const result = await fn();
      setState({ busy: false, error: null, message: typeof success === 'function' ? success(result) : success || null });
      return result;
    } catch (e) {
      setState({ busy: false, error: errorText(e), message: null });
      return undefined;
    }
  };
  return { ...state, run };
}

export function Panel({ title, description, children, actions }) {
  return (
    <section className="min-w-0 rounded-2xl border border-border-subtle bg-bg-surface p-4 sm:p-6 space-y-4" aria-label={title}>
      <header className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 className="font-sans font-bold text-xl sm:text-2xl text-fg-primary">{title}</h2>
          {description && <p className="mt-1 max-w-2xl text-sm text-fg-secondary">{description}</p>}
        </div>
        {actions}
      </header>
      {children}
    </section>
  );
}

export function Notice({ error, message }) {
  if (error) return <p role="alert" className="rounded-lg border border-red-500/40 bg-red-500/10 px-3 py-2 text-sm text-red-700 dark:text-red-300">{error}</p>;
  if (message) return <p role="status" className="rounded-lg border border-emerald-500/40 bg-emerald-500/10 px-3 py-2 text-sm text-emerald-700 dark:text-emerald-300">{message}</p>;
  return null;
}

/** `tall` keeps room for a long table, so that what follows it does not jump when the records arrive. */
export function Loading({ state, empty, tall = false, children }) {
  if (state.loading && !state.data) return <p role="status" className={`text-sm text-fg-secondary ${tall ? 'min-h-[60vh]' : ''}`}>{i18n.t('workspace.common.loading')}</p>;
  if (state.error) return <Notice error={state.error} />;
  const items = Array.isArray(state.data) ? state.data : state.data?.items;
  if (items && items.length === 0) return <p className="rounded-lg border border-dashed border-border-subtle px-3 py-4 text-sm text-fg-secondary">{empty}</p>;
  return children;
}

export function Field({ label, hint, error, children }) {
  const id = useId();
  return (
    <div className="flex flex-col gap-1">
      <label htmlFor={id} className="font-mono text-[11px] uppercase tracking-wider text-fg-secondary">{label}</label>
      {children(id)}
      {hint && !error && <span className="text-xs text-fg-muted">{hint}</span>}
      {error && <span role="alert" className="text-xs text-red-700 dark:text-red-300">{error}</span>}
    </div>
  );
}

const inputCls = 'w-full rounded-lg border border-border-subtle bg-bg-canvas px-3 py-2 text-sm text-fg-primary focus:outline-none focus-visible:ring-2 focus-visible:ring-accent';

export function Input({ label, hint, error, ...props }) {
  return <Field label={label} hint={hint} error={error}>{(id) => <input id={id} className={inputCls} aria-invalid={Boolean(error)} {...props} />}</Field>;
}

export function Select({ label, hint, error, options, ...props }) {
  return (
    <Field label={label} hint={hint} error={error}>
      {(id) => (
        <select id={id} className={inputCls} aria-invalid={Boolean(error)} {...props}>
          {options.map(([value, text]) => <option key={value} value={value}>{text}</option>)}
        </select>
      )}
    </Field>
  );
}

export { UniversalButton as Button };

export function Table({ caption, columns, rows, rowKey = 'id', narrow = false }) {
  return (
    <div role="region" aria-label={caption} tabIndex={0} className="overflow-x-auto rounded-lg border border-border-subtle focus-ring-standard">
      <table className={`w-full text-left text-sm ${narrow ? '' : 'min-w-[600px]'}`}>
        <caption className="sr-only">{caption}</caption>
        <thead className="bg-bg-elevated/70 font-mono text-[11px] uppercase tracking-wider text-fg-secondary">
          <tr>{columns.map((c) => <th key={c.key} scope="col" className="px-3 py-2">{c.label}</th>)}</tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r[rowKey]} className="border-t border-border-subtle align-top">
              {columns.map((c) => <td key={c.key} className="px-3 py-2 text-fg-primary">{c.render ? c.render(r) : r[c.key] ?? '—'}</td>)}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

// Quantities as people read them: Latin digits, grouped, no padding zeros.
export const formatQuantity = (value) => (Number.isFinite(Number(value)) ? Number(value).toLocaleString('en-US', { maximumFractionDigits: 3 }) : value ?? '—');

// Totals always show three decimals, so a column of them lines up.
export const formatTonnes = (kg) => `${(Number(kg) / 1000).toLocaleString('en-US', { minimumFractionDigits: 3, maximumFractionDigits: 3 })} tCO₂e`;

// Demo accounts are named by their job; any other account keeps the subject the identity provider gave it.
export function personName(sub, t) {
  if (!sub) return '—';
  if (!String(sub).startsWith('demo-')) return sub;
  const role = String(sub).match(/-(contributor|reviewer|auditor|steward)$/)?.[1] || 'owner';
  return t(`workspace.person.${role}`);
}

export function StatusBadge({ status }) {
  const { t } = useTranslation();
  const tone = {
    APPROVED: 'bg-emerald-500/15 text-emerald-700 dark:text-emerald-300', LOCKED: 'bg-emerald-500/15 text-emerald-700 dark:text-emerald-300',
    SUBMITTED: 'bg-amber-500/15 text-amber-800 dark:text-amber-300', DRAFT: 'bg-bg-muted text-fg-secondary', OPEN: 'bg-bg-muted text-fg-secondary',
    REJECTED: 'bg-red-500/15 text-red-700 dark:text-red-300', SUPERSEDED: 'bg-bg-muted text-fg-muted line-through', RETIRED: 'bg-bg-muted text-fg-muted',
    PUBLISHED: 'bg-emerald-500/15 text-emerald-700 dark:text-emerald-300', IN_REVIEW: 'bg-amber-500/15 text-amber-800 dark:text-amber-300', MISSING_DATA: 'bg-red-500/15 text-red-700 dark:text-red-300',
    POSTED: 'bg-emerald-500/15 text-emerald-700 dark:text-emerald-300', EXTRACTED: 'bg-amber-500/15 text-amber-800 dark:text-amber-300', UNKNOWN_PROFILE: 'bg-red-500/15 text-red-700 dark:text-red-300',
    CALCULATED: 'bg-emerald-500/15 text-emerald-700 dark:text-emerald-300', APPLIED: 'bg-emerald-500/15 text-emerald-700 dark:text-emerald-300',
    PENDING: 'bg-amber-500/15 text-amber-800 dark:text-amber-300', PARTIAL: 'bg-amber-500/15 text-amber-800 dark:text-amber-300',
    NOT_STARTED: 'bg-bg-muted text-fg-secondary', NOT_APPLICABLE: 'bg-bg-muted text-fg-muted',
  }[status] || 'bg-bg-muted text-fg-secondary';
  return <span data-status={status} className={`inline-block whitespace-nowrap rounded px-2 py-0.5 text-xs font-medium ${tone}`}>{t(`workspace.status.${status}`, status)}</span>;
}

// Read form fields into an object, dropping empty strings so optional API fields stay unset.
export function formValues(form) {
  return Object.fromEntries([...new FormData(form).entries()].filter(([, v]) => v !== ''));
}
