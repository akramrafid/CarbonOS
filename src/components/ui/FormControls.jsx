'use client';

import React, { useId } from 'react';
import { useTranslation } from 'react-i18next';
import { Search, X } from '@/components/ui/icons';

const CONTROL_BASE =
  'w-full rounded-lg border border-border-strong bg-bg-surface text-fg-primary placeholder:text-fg-muted text-sm transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent focus-visible:ring-offset-2 focus-visible:ring-offset-bg-canvas disabled:opacity-50 disabled:cursor-not-allowed';

export function Textarea({
  label,
  helperText,
  error,
  id: providedId,
  rows = 3,
  className = '',
  ...rest
}) {
  const autoId = useId();
  const id = providedId || autoId;
  const descId = error || helperText ? `${id}-desc` : undefined;

  return (
    <div className="space-y-1.5">
      {label && (
        <label htmlFor={id} className="block text-xs font-semibold text-fg-primary">
          {label}
        </label>
      )}
      <textarea
        id={id}
        rows={rows}
        aria-invalid={Boolean(error) || undefined}
        aria-describedby={descId}
        className={`${CONTROL_BASE} px-3 py-2.5 min-h-[88px] ${error ? 'border-rose-600 dark:border-rose-400' : ''} ${className}`}
        {...rest}
      />
      {(error || helperText) && (
        <p
          id={descId}
          role={error ? 'alert' : undefined}
          className={`text-xs ${error ? 'text-rose-700 dark:text-rose-300 font-medium' : 'text-fg-muted'}`}
        >
          {error || helperText}
        </p>
      )}
    </div>
  );
}

export function Select({
  label,
  helperText,
  error,
  options = [],
  id: providedId,
  className = '',
  ...rest
}) {
  const autoId = useId();
  const id = providedId || autoId;
  const descId = error || helperText ? `${id}-desc` : undefined;

  return (
    <div className="space-y-1.5">
      {label && (
        <label htmlFor={id} className="block text-xs font-semibold text-fg-primary">
          {label}
        </label>
      )}
      <select
        id={id}
        aria-invalid={Boolean(error) || undefined}
        aria-describedby={descId}
        className={`${CONTROL_BASE} h-10 min-h-[44px] sm:min-h-[40px] px-3 ${error ? 'border-rose-600 dark:border-rose-400' : ''} ${className}`}
        {...rest}
      >
        {options.map((opt) => (
          <option key={opt.value} value={opt.value} disabled={opt.disabled}>
            {opt.label}
          </option>
        ))}
      </select>
      {(error || helperText) && (
        <p
          id={descId}
          role={error ? 'alert' : undefined}
          className={`text-xs ${error ? 'text-rose-700 dark:text-rose-300 font-medium' : 'text-fg-muted'}`}
        >
          {error || helperText}
        </p>
      )}
    </div>
  );
}

export function Checkbox({ label, description, checked, onChange, disabled = false, id: providedId }) {
  const autoId = useId();
  const id = providedId || autoId;
  return (
    <label
      htmlFor={id}
      className={`inline-flex items-start gap-3 min-h-[44px] py-2 select-none ${disabled ? 'opacity-50 cursor-not-allowed' : 'cursor-pointer'}`}
    >
      <input
        id={id}
        type="checkbox"
        checked={Boolean(checked)}
        onChange={onChange}
        disabled={disabled}
        className="mt-0.5 h-4 w-4 rounded border border-border-strong accent-accent focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent focus-visible:ring-offset-2 focus-visible:ring-offset-bg-canvas"
      />
      <span className="flex flex-col">
        <span className="text-sm font-medium text-fg-primary leading-snug">{label}</span>
        {description && <span className="text-xs text-fg-muted mt-0.5">{description}</span>}
      </span>
    </label>
  );
}

export function RadioGroup({ legend, name, options = [], value, onChange, disabled = false }) {
  const autoName = useId();
  const groupName = name || autoName;
  return (
    <fieldset className="space-y-2" disabled={disabled}>
      {legend && <legend className="text-xs font-semibold text-fg-primary mb-1">{legend}</legend>}
      <div className="flex flex-col gap-1.5">
        {options.map((opt) => {
          const isChecked = value === opt.value;
          return (
            <label
              key={opt.value}
              className={`flex items-start gap-3 rounded-lg border px-3 py-2.5 min-h-[44px] transition-colors ${
                isChecked
                  ? 'border-accent bg-accent/10'
                  : 'border-border-subtle bg-bg-surface hover:border-border-strong'
              } ${disabled || opt.disabled ? 'opacity-50 cursor-not-allowed' : 'cursor-pointer'}`}
            >
              <input
                type="radio"
                name={groupName}
                value={opt.value}
                checked={isChecked}
                disabled={disabled || opt.disabled}
                onChange={() => onChange?.(opt.value)}
                className="mt-0.5 h-4 w-4 accent-accent focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent"
              />
              <span className="flex flex-col">
                <span className="text-sm font-medium text-fg-primary">{opt.label}</span>
                {opt.description && <span className="text-xs text-fg-muted">{opt.description}</span>}
              </span>
            </label>
          );
        })}
      </div>
    </fieldset>
  );
}

export function Switch({ label, description, checked = false, onChange, disabled = false, id: providedId }) {
  const autoId = useId();
  const id = providedId || autoId;
  return (
    <div className="flex items-center justify-between gap-4 min-h-[44px]">
      <label htmlFor={id} className="flex flex-col cursor-pointer">
        <span className="text-sm font-medium text-fg-primary">{label}</span>
        {description && <span className="text-xs text-fg-muted">{description}</span>}
      </label>
      <button
        id={id}
        type="button"
        role="switch"
        aria-checked={Boolean(checked)}
        disabled={disabled}
        onClick={() => onChange?.(!checked)}
        className={`relative inline-flex h-6 w-11 shrink-0 items-center rounded-full border transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent focus-visible:ring-offset-2 focus-visible:ring-offset-bg-canvas disabled:opacity-50 disabled:cursor-not-allowed ${
          checked ? 'bg-accent border-accent' : 'bg-bg-muted border-border-strong'
        }`}
      >
        <span
          className={`inline-block h-4 w-4 rounded-full transition-transform ${
            checked ? 'translate-x-5 bg-fg-inverse' : 'translate-x-1 bg-fg-secondary'
          }`}
        />
      </button>
    </div>
  );
}

export function Slider({ label, value, min = 0, max = 100, step = 1, unit = '', onChange, id: providedId }) {
  const autoId = useId();
  const id = providedId || autoId;
  return (
    <div className="space-y-1.5">
      <div className="flex items-center justify-between text-xs">
        {label && (
          <label htmlFor={id} className="font-semibold text-fg-primary">
            {label}
          </label>
        )}
        <span className="font-mono tabular-nums text-fg-secondary">
          {value}
          {unit}
        </span>
      </div>
      <input
        id={id}
        type="range"
        min={min}
        max={max}
        step={step}
        value={value}
        onChange={(e) => onChange?.(Number(e.target.value))}
        className="w-full h-2 rounded-full bg-bg-muted accent-accent cursor-pointer focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent"
      />
    </div>
  );
}

export function SearchInput({
  value = '',
  onChange,
  placeholder = 'Search records, facilities, or factors...',
  ariaLabel = 'Search',
  className = '',
}) {
  const { t } = useTranslation();
  return (
    <div className={`relative flex items-center ${className}`}>
      <Search className="w-4 h-4 text-fg-muted absolute left-3 pointer-events-none" aria-hidden="true" />
      <input
        type="search"
        value={value}
        onChange={(e) => onChange?.(e.target.value)}
        placeholder={placeholder}
        aria-label={ariaLabel}
        className={`${CONTROL_BASE} h-10 min-h-[44px] sm:min-h-[40px] pl-9 pr-9`}
      />
      {value && (
        <button
          type="button"
          onClick={() => onChange?.('')}
          aria-label={t('a11y.clearSearch')}
          className="absolute right-1.5 min-w-[36px] min-h-[36px] inline-flex items-center justify-center rounded-md text-fg-muted hover:text-fg-primary focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent"
        >
          <X className="w-4 h-4" aria-hidden="true" />
        </button>
      )}
    </div>
  );
}
