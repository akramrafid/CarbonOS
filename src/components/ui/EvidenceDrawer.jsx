// Where a figure comes from: facts, source, calculation, history. Used by the ledger, the factor register and the
// command center, so evidence always reads the same way.
import { Dialog } from './Dialog';

export const EvidenceDrawer = (props) => <Dialog side="right" {...props} />;

/** A missing fact shows a dash; `hideEmpty` on the list leaves it out instead. */
export function Fact({ label, children, wide = false }) {
  return (
    <div className={`min-w-0 ${wide ? 'sm:col-span-2' : ''}`}>
      <dt className="text-caption text-fg-muted">{label}</dt>
      <dd className="mt-0.5 break-words text-ui text-fg-primary">{children ?? '—'}</dd>
    </div>
  );
}

export const FactList = ({ children }) => <dl className="grid gap-x-5 gap-y-3 sm:grid-cols-2">{children}</dl>;

export function EvidenceSection({ title, children, ...rest }) {
  return (
    <section aria-label={title} className="space-y-3 border-t border-border-subtle pt-5 first:border-0 first:pt-0" {...rest}>
      <h3 className="text-base font-semibold text-fg-primary">{title}</h3>
      {children}
    </section>
  );
}
