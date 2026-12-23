// One way to show a state. The word carries the meaning; the mark differs in shape as well as colour, so the state can
// be told apart without colour.

const TONE = {
  success: ['text-status-success', <path key="m" d="M2.5 6.5 5 9l4.5-6" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />],
  waiting: ['text-status-warning', <g key="m"><circle cx="6" cy="6" r="4.2" fill="none" stroke="currentColor" strokeWidth="1.6" /><path d="M6 1.8a4.2 4.2 0 0 1 0 8.4z" fill="currentColor" /></g>],
  danger: ['text-status-danger', <path key="m" d="M6 1.2 11.2 10.6H.8z" fill="currentColor" />],
  info: ['text-status-info', <rect key="m" x="2" y="2" width="8" height="8" rx="1.5" fill="currentColor" transform="rotate(45 6 6)" />],
  neutral: ['text-fg-muted', <circle key="m" cx="6" cy="6" r="3.8" fill="none" stroke="currentColor" strokeWidth="1.6" />],
};

export function StatusChip({ tone = 'neutral', children, strike = false, className = '', ...rest }) {
  const [color, mark] = TONE[tone] || TONE.neutral;
  return (
    <span className={`inline-flex items-center gap-1.5 whitespace-nowrap text-ui font-medium text-fg-primary ${className}`} {...rest}>
      <svg viewBox="0 0 12 12" aria-hidden="true" className={`h-3 w-3 shrink-0 ${color}`}>{mark}</svg>
      <span className={strike ? 'text-fg-muted line-through' : ''}>{children}</span>
    </span>
  );
}
