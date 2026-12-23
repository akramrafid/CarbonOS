/** One row of filters above the content they change (two columns on a phone). Fields keep their own labels; `end` holds what is not a filter. */
export function FilterBar({ label, children, end, className = '' }) {
  return (
    <div role="group" aria-label={label} className={`grid grid-cols-2 items-end gap-3 sm:flex sm:flex-wrap sm:[&>*]:min-w-[11rem] ${className}`}>
      {children}
      {end && <div className="flex items-end gap-2 sm:ml-auto max-sm:col-span-2 sm:!min-w-0">{end}</div>}
    </div>
  );
}
