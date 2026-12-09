import React from 'react';
import Link from 'next/link';
import { SolarArrowRight, SolarArrowUpRight } from '../ui/PremiumIcon';

/**
 * Shared building blocks for the public marketing pages (homepage, /solutions, /pilot).
 * No hooks here, so these render on the server or inside client components alike.
 */

/** Section opener: mono eyebrow, display title, lead. `id` labels the section for aria-labelledby. */
export function SectionIntro({ id, eyebrow, title, lead, align = 'left', className = '', titleAs: Title = 'h2' }) {
  const centered = align === 'center' ? 'mx-auto text-center items-center' : '';
  return (
    <div className={`flex flex-col gap-4 max-w-3xl ${centered} ${className}`}>
      {eyebrow && (
        <p className="font-mono text-xs font-semibold uppercase tracking-[0.18em] text-fg-accent">{eyebrow}</p>
      )}
      <Title id={id} className="font-display text-[length:var(--type-h1)] font-bold leading-[1.08] tracking-tight text-fg-primary text-balance">
        {title}
      </Title>
      {lead && <p className="text-[length:var(--type-body)] leading-relaxed text-fg-secondary text-pretty">{lead}</p>}
    </div>
  );
}

const STATUS_STYLES = {
  available: 'border-accent/40 bg-accent/10 text-fg-accent',
  configured: 'border-secondary-accent/40 bg-secondary-accent/10 text-fg-primary',
  planned: 'border-border-strong/60 bg-transparent text-fg-muted',
};

/** Honest capability status: available today, needs credentials/data, or planned. */
export function StatusChip({ status, labels }) {
  const label = {
    available: labels.statusAvailable,
    configured: labels.statusConfigured,
    planned: labels.statusPlanned,
  }[status];
  return (
    <span
      data-capability-status={status}
      className={`inline-flex shrink-0 items-center rounded-full border px-2 py-0.5 font-mono text-[11px] font-semibold uppercase tracking-wider ${STATUS_STYLES[status]}`}
    >
      {label}
    </span>
  );
}

const CTA_STYLES = {
  primary:
    'bg-accent text-fg-inverse hover:bg-accent-hover border border-accent hover:shadow-[0_8px_30px_-10px_rgb(var(--color-accent-default-rgb)/0.55)]',
  secondary: 'border border-border-strong text-fg-primary hover:border-fg-primary hover:bg-fg-primary/5',
  quiet: 'text-fg-primary underline decoration-border-strong underline-offset-[6px] hover:decoration-fg-accent px-0',
};

/** Link-styled call to action. Uses <a> semantics: every CTA here navigates somewhere real. */
export function CtaLink({ href, children, variant = 'primary', external = false, className = '', ...rest }) {
  const Icon = external ? SolarArrowUpRight : SolarArrowRight;
  const base =
    'cos-cta group inline-flex min-h-[48px] items-center justify-center gap-2 rounded-full px-6 text-sm font-semibold transition-[background-color,border-color,box-shadow,color] duration-200 focus-ring-standard';
  const classes = `${base} ${CTA_STYLES[variant]} ${className}`;
  const content = (
    <>
      <span>{children}</span>
      <Icon size={16} aria-hidden="true" className="cos-cta-arrow" />
    </>
  );
  if (href.startsWith('#')) {
    return (
      <a href={href} className={classes} {...rest}>
        {content}
      </a>
    );
  }
  return (
    <Link href={href} className={classes} {...rest}>
      {content}
    </Link>
  );
}

/**
 * Pins a band to the Obsidian Forest tokens in both themes (cinematic storytelling bands).
 * `ed-inverted` is the legacy opt-out from the light-theme heading colour override in index.css; it carries no styles
 * of its own (`keep-white` is not used: it forces every descendant to white and would flatten the token colours).
 */
export function PinnedDark({ as: Tag = 'section', className = '', children, ...rest }) {
  return (
    <Tag data-theme="dark" className={`dark ed-inverted cos-cinematic bg-bg-canvas text-fg-primary ${className}`} {...rest}>
      {children}
    </Tag>
  );
}
