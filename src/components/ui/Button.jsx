import React from 'react';
import { Loader2 } from '@/components/ui/icons';

const SIZE = {
  sm: 'h-8 whitespace-nowrap px-3 text-caption min-h-[44px] sm:min-h-[32px]',
  md: 'h-10 px-4 text-ui min-h-[44px] sm:min-h-[40px]',
  lg: 'h-12 px-6 text-base min-h-[48px]',
};
const VARIANT = {
  primary: 'bg-accent text-fg-inverse font-semibold hover:bg-accent-hover',
  secondary: 'border border-border-strong bg-bg-surface text-fg-primary hover:bg-bg-elevated',
  ghost: 'text-fg-secondary hover:bg-bg-elevated hover:text-fg-primary',
  destructive: 'border border-status-danger/50 text-status-danger hover:bg-status-danger/10',
  link: 'h-auto min-h-6 p-0 font-medium text-accent underline underline-offset-4 decoration-accent/40 hover:decoration-accent',
};

/** One button. At most one `primary` per view; touch targets are 44 px on phones; `loading` keeps the width. */
export const Button = React.forwardRef(function Button(
  { children, variant = 'secondary', size = 'md', loading = false, disabled = false, className = '', leftIcon, rightIcon, type = 'button', ...props }, ref,
) {
  return (
    <button ref={ref} type={type} disabled={disabled || loading} data-variant={variant} aria-busy={loading || undefined}
      className={`relative inline-flex select-none items-center justify-center gap-2 rounded-control font-sans transition-colors duration-micro disabled:cursor-not-allowed disabled:opacity-50 ${variant === 'link' ? 'text-ui' : SIZE[size]} ${VARIANT[variant]} ${className}`}
      {...props}>
      {loading && <span className="absolute inset-0 flex items-center justify-center"><Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" /></span>}
      <span className={`inline-flex items-center gap-2 ${loading ? 'opacity-0' : ''}`}>
        {leftIcon && <span className="inline-flex shrink-0">{leftIcon}</span>}
        {children}
        {rightIcon && <span className="inline-flex shrink-0">{rightIcon}</span>}
      </span>
    </button>
  );
});

export default Button;
