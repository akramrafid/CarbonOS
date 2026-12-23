// Form fields: a visible label, one hint or one error, and the browser's own controls. The browser's select already is
// a combobox with type-ahead and its date field already is a date picker, in the visitor's language.
import { useId } from 'react';

const control = 'w-full min-h-[44px] sm:min-h-[40px] rounded-control border border-border-strong bg-bg-surface px-3 text-ui text-fg-primary disabled:opacity-60 aria-[invalid=true]:border-status-danger';

export function Field({ label, hint, error, children }) {
  const id = useId();
  const note = `${id}-note`;
  return (
    <div className="flex min-w-0 flex-col gap-1">
      <label htmlFor={id} className="text-caption font-medium text-fg-secondary">{label}</label>
      {children({ id, 'aria-describedby': hint || error ? note : undefined, 'aria-invalid': Boolean(error) })}
      {error ? <span id={note} role="alert" className="text-caption text-status-danger">{error}</span>
        : hint && <span id={note} className="text-caption text-fg-muted">{hint}</span>}
    </div>
  );
}

export function Input({ label, hint, error, ...props }) {
  return <Field label={label} hint={hint} error={error}>{(field) => <input {...field} className={control} {...props} />}</Field>;
}

/** options: [[value, text]] */
export function Combobox({ label, hint, error, options, ...props }) {
  return (
    <Field label={label} hint={hint} error={error}>
      {(field) => (
        <select {...field} className={control} {...props}>
          {options.map(([value, text]) => <option key={value} value={value}>{text}</option>)}
        </select>
      )}
    </Field>
  );
}

/** Two dates that cannot cross. `onChange` receives { start, end }. */
export function DateRangePicker({ startLabel, endLabel, start, end, min, max, onChange, ...props }) {
  return (
    <div className="grid grid-cols-2 gap-3 max-sm:col-span-2">
      <Input type="date" label={startLabel} value={start} min={min} max={end || max} onChange={(e) => onChange({ start: e.target.value, end })} {...props} />
      <Input type="date" label={endLabel} value={end} min={start || min} max={max} onChange={(e) => onChange({ start, end: e.target.value })} {...props} />
    </div>
  );
}
