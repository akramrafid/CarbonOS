import React from 'react';

/** A button with only an icon: the accessible name is required, the target is 44 px. */
export const IconButton = React.forwardRef(function IconButton({ icon, 'aria-label': ariaLabel, bordered = false, className = '', type = 'button', ...props }, ref) {
  if (!ariaLabel) console.warn('IconButton rendered without an aria-label. Accessible name is mandatory.');
  return (
    <button ref={ref} type={type} aria-label={ariaLabel}
      className={`relative inline-flex min-h-[44px] min-w-[44px] select-none items-center justify-center rounded-control text-fg-secondary transition-colors duration-micro hover:bg-bg-elevated hover:text-fg-primary disabled:cursor-not-allowed disabled:opacity-50 ${bordered ? 'border border-border-subtle' : ''} ${className}`}
      {...props}>
      <span className="pointer-events-none inline-flex">{icon}</span>
    </button>
  );
});

export default IconButton;
