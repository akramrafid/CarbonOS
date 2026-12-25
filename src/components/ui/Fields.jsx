// Form fields: a visible label, one hint or one error, and the browser's own controls. The browser's select already is
// a combobox with type-ahead and its date field already is a date picker, in the visitor's language.
import { useEffect, useId, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';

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

/** The browser labels its own file field in the browser's language, so the button and the file name are drawn here. */
function FileInput({ label, hint, error, onChange, ...props }) {
  const { t } = useTranslation();
  const [name, setName] = useState('');
  const input = useRef(null);
  useEffect(() => {
    const { form } = input.current;
    const clear = () => setName('');
    form?.addEventListener('reset', clear);
    return () => form?.removeEventListener('reset', clear);
  }, []);
  return (
    <Field label={label} hint={hint} error={error}>
      {(field) => (
        <span className="relative flex min-h-[44px] items-center gap-3 rounded-control border border-border-strong bg-bg-surface pr-3 text-ui focus-within:outline focus-within:outline-2 focus-within:outline-offset-2 focus-within:outline-accent has-[:disabled]:opacity-60">
          <input {...field} {...props} ref={input} className="absolute inset-0 w-full cursor-pointer opacity-0 disabled:cursor-default"
            onChange={(e) => { const { files } = e.target; onChange?.(e); setName(e.target.value && files[0] ? files[0].name : ''); }} />
          <span aria-hidden="true" className="flex min-h-[42px] shrink-0 items-center rounded-l-control border-r border-border-strong bg-bg-elevated px-3 font-medium text-fg-primary">{t('workspace.common.form.chooseFile')}</span>
          <span aria-hidden="true" className="min-w-0 truncate text-fg-secondary">{name || t('workspace.common.form.noFile')}</span>
        </span>
      )}
    </Field>
  );
}

export function Input({ label, hint, error, ...props }) {
  if (props.type === 'file') return <FileInput label={label} hint={hint} error={error} {...props} />;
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
