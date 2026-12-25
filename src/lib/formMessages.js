// The browser's own messages ("Please fill out this field") are in the language of the browser. Here they get the
// language of the page. The rules stay on the fields, and the browser still decides what is valid and shows the message.

/** The text key and its values for the first rule a field breaks. */
export function invalidText({ validity, type = '', min, max }) {
  if (validity.valueMissing) return [{ checkbox: 'tick', radio: 'choose', 'select-one': 'choose', file: 'file' }[type] ?? 'required'];
  if (type === 'date' || type === 'month') return ['date'];
  if (validity.badInput) return ['number'];
  if (validity.typeMismatch) return [type === 'email' ? 'email' : 'url'];
  if (validity.rangeUnderflow) return ['min', { limit: min }];
  if (validity.rangeOverflow) return ['max', { limit: max }];
  return ['other'];
}

/** Listens on the whole page, dialogs included. Returns the function that stops it. */
export function translateFormMessages(t) {
  const explain = ({ target }) => {
    target.setCustomValidity('');
    const [key, values] = invalidText(target);
    target.setCustomValidity(t(`workspace.common.form.${key}`, values));
  };
  // A message of an earlier attempt must not block the next one.
  const forget = ({ target }) => [...(target.closest?.('button')?.form?.elements ?? [])].forEach((field) => field.setCustomValidity?.(''));
  document.addEventListener('invalid', explain, true);
  document.addEventListener('click', forget, true);
  return () => { document.removeEventListener('invalid', explain, true); document.removeEventListener('click', forget, true); };
}
