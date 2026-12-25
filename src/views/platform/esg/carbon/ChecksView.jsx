'use client';

import { Loading, Panel, useEsgData } from '../ui';
import { Findings, Quiet } from './parts';
import { CARBON, useCarbonTexts } from './texts';

export default function ChecksView({ onOpen }) {
  const { C } = useCarbonTexts();
  const state = useEsgData(`${CARBON}/integrity`);
  const d = state.data;
  return (
    <Panel title={C('checks.title')} description={C('checks.note')}>
      <Loading state={{ ...state, data: d && { found: d.items } }}>{d && (d.items.length ? <Findings items={d.items} names={d.names} onOpen={onOpen} /> : <Quiet data-no-findings>{C('checks.none')}</Quiet>)}</Loading>
      <Quiet data-scope>{C('checks.scope')}</Quiet>
    </Panel>);
}
