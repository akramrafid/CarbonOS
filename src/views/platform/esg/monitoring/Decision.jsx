'use client';

import { esgSend } from '../../../../lib/esgApi';
import { Button, Notice, formValues, useAction } from '../ui';
import { Area } from './RegisterForms';
import { useMonitoringTexts } from './texts';

/** A decision by a second person. Who prepared it sees why the buttons are missing. */
export function Decision({ path, own, onDone }) {
  const { M } = useMonitoringTexts();
  const action = useAction();
  const decide = async (e) => {
    e.preventDefault();
    const { comment } = formValues(e.currentTarget);
    if (await action.run(() => esgSend('POST', path, { approve: e.nativeEvent.submitter.value === 'yes', comment }))) onDone();
  };
  if (own) return <p className="text-ui text-fg-secondary">{M('decide.own')}</p>;
  return (
    <form onSubmit={decide} className="space-y-3 border-l-2 border-accent pl-4" data-decision>
      <Area name="comment" label={M('decide.comment')} />
      <Notice error={action.error} />
      <div className="flex flex-wrap gap-3"><Button type="submit" value="yes" variant="primary" disabled={action.busy}>{M('decide.approve')}</Button><Button type="submit" value="no" disabled={action.busy}>{M('decide.reject')}</Button></div>
    </form>
  );
}
