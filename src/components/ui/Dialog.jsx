'use client';

// One dialog for the whole product, on the browser's own <dialog>: it keeps the keyboard inside, closes with Escape and
// makes the page behind it inert. `side="right"` turns it into a drawer (a bottom sheet on phones), `side="left"` into a
// menu.
import { useId, useLayoutEffect, useRef } from 'react';
import { useTranslation } from 'react-i18next';
import { X } from '@/components/ui/icons';
import IconButton from './IconButton';

// `!m-…`: a dialog inside a `space-y-…` parent would otherwise get its margin and stick out below the screen.
const SHAPE = {
  center: 'fixed inset-0 !m-auto h-fit max-h-[88dvh] w-[calc(100vw-2rem)] max-w-lg rounded-surface',
  right: 'cos-dialog-side !m-0 fixed inset-x-0 bottom-0 top-auto max-h-[88dvh] w-full max-w-none rounded-t-surface sm:inset-y-0 sm:left-auto sm:right-0 sm:h-dvh sm:max-h-none sm:w-[34rem] sm:rounded-none',
  left: 'cos-dialog-left !m-0 fixed inset-y-0 left-0 right-auto h-dvh max-h-none w-80 max-w-[85vw]',
};

export function Dialog({ onClose, title, subtitle, side, bodyClass = 'px-5 py-5', footer, children, ...rest }) {
  const { t } = useTranslation();
  const ref = useRef(null);
  const id = useId();
  useLayoutEffect(() => {
    const dialog = ref.current;
    dialog.showModal();
    document.documentElement.style.overflow = 'hidden';
    return () => { document.documentElement.style.overflow = ''; dialog.close(); }; // close() gives the focus back
  }, []);
  return (
    // The click handler only serves the pointer: Escape and the close button do the same for the keyboard.
    // eslint-disable-next-line jsx-a11y/click-events-have-key-events, jsx-a11y/no-noninteractive-element-interactions
    <dialog ref={ref} aria-labelledby={id} onCancel={(e) => { e.preventDefault(); onClose(); }} onClick={(e) => { if (e.target === ref.current) onClose(); }}
      className={`cos-dialog flex-col bg-bg-surface p-0 text-fg-primary shadow-elevated open:flex ${SHAPE[side || 'center']}`} {...rest}>
      <header className="flex shrink-0 items-start justify-between gap-4 border-b border-border-subtle px-5 py-4">
        <div className="min-w-0">
          <h2 id={id} className="text-h3 font-bold">{title}</h2>
          {subtitle && <p className="mt-0.5 text-ui text-fg-secondary">{subtitle}</p>}
        </div>
        <IconButton icon={<X className="h-5 w-5" />} aria-label={t('a11y.closeDrawer')} onClick={onClose} />
      </header>
      <div className={`min-h-0 flex-1 overflow-y-auto overscroll-contain ${bodyClass}`}>{children}</div>
      {footer && <footer className="flex shrink-0 flex-wrap justify-end gap-3 border-t border-border-subtle px-5 py-4">{footer}</footer>}
    </dialog>
  );
}
