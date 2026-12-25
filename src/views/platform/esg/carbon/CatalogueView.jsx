'use client';

import { Loading, Panel, Table, useEsgData } from '../ui';
import { Chip, Quiet } from './parts';
import { CARBON, useCarbonTexts } from './texts';

export default function CatalogueView() {
  const { C, own, day } = useCarbonTexts();
  const state = useEsgData(`${CARBON}/methods`);
  const d = state.data;
  const span = (m) => { const s = m.states.find((x) => x.state === m.state); return s && [s.from && C('catalogue.since', { day: day(s.from) }), s.until && C('catalogue.until', { day: day(s.until) })].filter(Boolean).join(', '); };
  return (
    <Panel title={C('catalogue.title')} description={C('catalogue.note')}>
      <Loading state={state} tall>{d && (
        <>
          <Table caption={C('asTable', { title: C('catalogue.title') })} rows={d.items} rowProps={(m) => ({ 'data-method': m.id, 'data-method-state': m.state })} columns={[
            { key: 'name', label: C('catalogue.name'), render: (m) => <span className="block max-w-[26rem]"><a href={m.url} target="_blank" rel="noreferrer" className="font-medium text-accent underline underline-offset-4">{m.name}</a><span className="block text-caption text-fg-muted">{m.version}, {m.publisher}</span>{m.note && <span className="mt-1 block text-caption text-fg-secondary">{own(m.note)}</span>}</span> },
            { key: 'category', label: C('list.category'), render: (m) => m.categories.map((x) => C(`category.${x}`)).join(', ') },
            { key: 'state', label: C('catalogue.state'), render: (m) => <span><Chip group="methodState" value={m.state} /><span className="block text-caption text-fg-muted">{span(m)}</span></span> },
            { key: 'read', label: C('catalogue.read'), render: (m) => C(m.text_read ? 'yes' : 'no') },
          ]} />
          <Quiet>{C('method.checked', { day: day(d.checked_on) })}. {own(d.note)}</Quiet>
        </>)}</Loading>
    </Panel>);
}
