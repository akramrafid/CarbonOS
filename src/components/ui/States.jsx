'use client';

// What a view shows when it has no figures to show. Each state says what happened and what can be done; none of them
// looks like a result.
import { useTranslation } from 'react-i18next';
import { Button } from './Button';

function State({ kind, title, children, action, role }) {
  return (
    <div role={role} data-state-view={kind} className="max-w-prose border-l-2 border-border-strong py-1 pl-4 text-ui text-fg-secondary">
      {title && <p className="text-base font-semibold text-fg-primary">{title}</p>}
      {children && <div className={title ? 'mt-1' : ''}>{children}</div>}
      {action && <div className="mt-3">{action}</div>}
    </div>
  );
}

/** `rows` keeps room for the content that will arrive, so nothing below it moves. */
export function LoadingState({ label, rows = 0 }) {
  const { t } = useTranslation();
  return (
    <div role="status" data-state-view="loading" className="text-ui text-fg-secondary">
      <p>{label || t('workspace.common.loading')}</p>
      {rows > 0 && (
        <div aria-hidden="true" className="mt-3 divide-y divide-border-subtle border-y border-border-subtle">
          {Array.from({ length: rows }, (_, i) => (
            <div key={i} className="flex h-12 items-center gap-6">
              <span className="h-2.5 w-1/4 rounded bg-bg-muted" /><span className="h-2.5 w-1/3 rounded bg-bg-muted" /><span className="ml-auto h-2.5 w-16 rounded bg-bg-muted" />
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

export const EmptyState = (props) => <State kind="empty" {...props} />;

export function ErrorState({ message, onRetry }) {
  const { t } = useTranslation();
  return (
    <State kind="error" role="alert" title={t('workspace.states.errorTitle')} action={onRetry && <Button variant="secondary" onClick={onRetry}>{t('workspace.states.retry')}</Button>}>
      <p className="text-status-danger">{message}</p>
    </State>
  );
}

/** The service cannot be reached: no figure is shown, and nothing already saved is lost. */
export function OfflineState({ onRetry }) {
  const { t } = useTranslation();
  return (
    <State kind="offline" role="alert" title={t('workspace.states.offlineTitle')} action={onRetry && <Button variant="secondary" onClick={onRetry}>{t('workspace.states.retry')}</Button>}>
      {t('workspace.states.offlineBody')}
    </State>
  );
}

export const PermissionState = ({ title, children, action }) => <State kind="permission" role="note" title={title} action={action}>{children}</State>;
