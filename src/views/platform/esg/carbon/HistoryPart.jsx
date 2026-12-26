'use client';

import { useState } from 'react';
import { formatMoment } from '../../../../lib/format';
import { Button, Loading, Panel, Table, useEsgData } from '../ui';
import { CARBON, useCarbonTexts } from './texts';

const PAGE = 50;

export default function HistoryPart({ project: p }) {
  const { C, who, language, code } = useCarbonTexts();
  const [offset, setOffset] = useState(0);
  const state = useEsgData(`${CARBON}/projects/${p.id}/history?limit=${PAGE}&offset=${offset}`);
  const d = state.data;
  const what = (e) => (e.code.startsWith('TO_') ? C('history.to', { stage: C(`stage.${e.code.slice(3)}`) }) : code('history.code', e.code));
  const about = (e) => (e.about.kind ? `${C(`history.kind.${e.about.kind}`)}${e.about.title && e.about.kind !== 'METHOD' ? `: ${e.about.kind === 'BASELINE' || e.about.kind === 'ADDITIONALITY' || e.about.kind === 'RISK' ? '' : e.about.title}` : ''}`.replace(/: $/, '') : C(`history.subject.${e.subject}`));
  const words = (e) => e.content.comment || e.content.reason || e.content.text || e.content.task;
  return (
    <Panel title={C('history.title')} description={C('history.note')}>
      <Loading state={state} tall>{d && (
        <>
          <Table caption={C('asTable', { title: C('history.title') })} rows={d.items} rowProps={(e) => ({ 'data-event': e.code })} columns={[
            { key: 'when', label: C('history.when'), render: (e) => <span className="whitespace-nowrap">{formatMoment(e.created_at, language)}</span> },
            { key: 'what', label: C('history.what'), render: what }, { key: 'about', label: C('history.about'), render: (e) => <span className="break-words">{about(e)}</span> },
            { key: 'who', label: C('history.who'), render: (e) => who(e.actor) }, { key: 'comment', label: C('history.comment'), render: (e) => <span className="block max-w-[24rem] break-words">{words(e) || '—'}</span> },
          ]} />
          {d.total > PAGE && <div className="flex flex-wrap items-center gap-3 text-ui text-fg-secondary"><span>{C('place', { from: offset + 1, to: Math.min(offset + PAGE, d.total), all: d.total })}</span><Button size="sm" disabled={!offset} onClick={() => setOffset(Math.max(0, offset - PAGE))}>{C('before')}</Button><Button size="sm" disabled={offset + PAGE >= d.total} onClick={() => setOffset(offset + PAGE)}>{C('more')}</Button></div>}
        </>)}</Loading>
    </Panel>);
}
