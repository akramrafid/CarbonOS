'use client';

// Presentation mode: the real pages without their menus, in a fixed order, with a caption. It starts at ?present=<n>
// and stays until it is ended, also when somebody follows a link on a page. PageDown and PageUp are what the usual
// hand-held presenters send.
import { useCallback, useEffect, useState } from 'react';
import { useRouter, useSearchParams } from 'next/navigation';
import { useTranslation } from 'react-i18next';
import { PRESENTATION, STEPS } from '../content/presentation';
import { Button } from './ui/Button';
import { StatusChip } from './ui/StatusChip';
import { PRESENTING_KEY } from '../lib/presenting';
import { getPrefersReducedMotion } from '../lib/motion';

const FORWARD = ['PageDown', 'ArrowRight'];
const BACK = ['PageUp', 'ArrowLeft'];

export default function Presentation({ first, onEnd }) {
  const { i18n } = useTranslation();
  const text = PRESENTATION[i18n.language === 'bn' ? 'bn' : 'en'];
  const router = useRouter();
  const asked = useSearchParams().get('present');
  const [index, setIndex] = useState(first);
  const step = STEPS[index];

  const go = useCallback((next) => {
    if (next < 0 || next >= STEPS.length) return;
    sessionStorage.setItem(PRESENTING_KEY, String(next));
    setIndex(next);
    router.push(STEPS[next].href);
  }, [router]);

  // ?present=<n> chooses the step; the address then loses it, so that a reload keeps the step reached meanwhile.
  useEffect(() => {
    if (asked === null) return;
    const wanted = Math.min(Math.max(Number.parseInt(asked, 10) || 1, 1), STEPS.length) - 1;
    sessionStorage.setItem(PRESENTING_KEY, String(wanted));
    setIndex(wanted);
    router.replace(STEPS[wanted].href);
  }, [asked, router]);

  // The part to look at can arrive after the page, with the data.
  useEffect(() => {
    if (!step.show) return undefined;
    let tries = 0;
    const timer = setInterval(() => {
      const target = document.querySelector(step.show);
      if (target) target.closest('section')?.scrollIntoView({ block: 'start', behavior: getPrefersReducedMotion() ? 'auto' : 'smooth' });
      tries += 1;
      if (target || tries > 40) clearInterval(timer);
    }, 250);
    return () => clearInterval(timer);
  }, [step]);

  useEffect(() => {
    document.documentElement.dataset.presenting = '';
    return () => { delete document.documentElement.dataset.presenting; };
  }, []);

  useEffect(() => {
    const onKey = (e) => {
      if (e.defaultPrevented || e.altKey || e.ctrlKey || e.metaKey || e.shiftKey) return;
      if (e.target.closest?.('input, select, textarea, dialog, [role="tab"], [role="region"]')) return;
      const by = FORWARD.includes(e.key) ? 1 : BACK.includes(e.key) ? -1 : 0;
      if (by) { e.preventDefault(); go(index + by); }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [go, index]);

  const [title, caption] = text[step.id];
  return (
    <aside aria-label={text.label} data-theme="dark" data-presentation-step={step.id}
      className="fixed inset-x-0 bottom-0 z-50 border-t border-border-subtle bg-bg-canvas px-4 py-3 pb-[max(0.75rem,env(safe-area-inset-bottom))] sm:px-6">
      <div className="mx-auto flex max-w-screen-2xl flex-wrap items-center gap-x-8 gap-y-2">
        <div className="min-w-0 flex-1 basis-80" aria-live="polite">
          <p className="flex flex-wrap items-baseline gap-x-3 font-semibold text-fg-primary">
            {title}<span className="text-caption font-normal tabular-nums text-fg-muted">{text.step.replace('{{n}}', String(index + 1)).replace('{{total}}', String(STEPS.length))}</span>
          </p>
          <p className="max-w-3xl text-ui text-fg-secondary">{caption}</p>
        </div>
        <StatusChip tone="waiting">{text.notice}</StatusChip>
        <div className="flex gap-2">
          <Button size="sm" variant="ghost" onClick={onEnd}>{text.end}</Button>
          <Button size="sm" onClick={() => go(index - 1)} disabled={index === 0}>{text.back}</Button>
          <Button size="sm" variant="primary" onClick={() => go(index + 1)} disabled={index === STEPS.length - 1}>{text.next}</Button>
        </div>
      </div>
    </aside>
  );
}
