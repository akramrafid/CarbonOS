'use client';

import { useState } from 'react';
import { esgSend } from '../../../../lib/esgApi';
import { Button, Panel, Select } from '../ui';
import { StatusChip } from '../../../../components/ui/StatusChip';
import { locked, partFor, path, stepsOf } from './carbonModel';
import ProjectForm from './ProjectForm';
import { Area, Chip, Fact, FactList, Findings, Form, Lock, Quiet, RecordLine } from './parts';
import { CARBON, useCarbonTexts } from './texts';

const MARK = { passed: 'neutral', now: 'waiting', later: 'neutral' };

export default function OverviewPart({ project: p, reload, go, can, me, facilities, onOpen }) {
  const { C, day } = useCarbonTexts();
  const [editing, setEditing] = useState(false);
  const { ahead, others } = stepsOf(p);
  const c = p.project.content;
  const lock = locked(p, can);
  const said = (type) => (p.demonstration ? 'NONE_RECORDED' : p.outside[type]);
  if (editing) return <ProjectForm project={p} can={can} facilities={facilities} onCancel={() => setEditing(false)} onDone={() => { setEditing(false); reload(); }} />;
  return (
    <>
      <Panel title={C('overview.path')}>
        <ol className="grid gap-x-4 gap-y-3 sm:grid-cols-2 xl:grid-cols-3" data-path>
          {path(p.stage).map((s, i) => (
            <li key={s.id} aria-current={s.place === 'now' ? 'step' : undefined} data-step={s.id} data-place={s.place} className={`border-t-2 pt-2 ${s.place === 'now' ? 'border-status-warning' : s.place === 'passed' ? 'border-fg-secondary' : 'border-border-subtle'}`}>
              <p className={`text-ui ${s.place === 'later' ? 'text-fg-secondary' : 'font-semibold text-fg-primary'}`}>{i + 1}. {C(`stage.${s.id}`)}</p>
              <StatusChip tone={MARK[s.place]}>{C(`overview.${s.place}`)}</StatusChip>
            </li>))}
        </ol>
        {ahead && (
          <div className="space-y-3" data-next={ahead.to}>
            <h3 className="text-base font-semibold text-fg-primary">{C('overview.next')}: {C(`stage.${ahead.to}`)}</h3>
            {ahead.blockers.length > 0 ? (
              <>
                <Quiet>{C('overview.blocked', { step: C(`stage.${ahead.to}`) })}</Quiet>
                <ul className="space-y-1" data-blockers>
                  {ahead.blockers.map((b) => { const where = partFor(b); return <li key={b} data-blocker={b} className="border-l-2 border-border-strong pl-3 text-ui text-fg-primary">{C(`block.${b}`)} {where !== 'overview' && <Button variant="link" onClick={() => go(where)}>{C(`part.${where}`)}</Button>}</li>; })}
                </ul>
              </>) : <Quiet>{C('overview.ready')}</Quiet>}
            {!ahead.allowed && <Quiet>{C('overview.notAllowed')}</Quiet>}
            {ahead.allowed && ahead.blockers.length === 0 && <StepForm key={ahead.to} id={p.id} choices={[ahead]} reload={reload} primary />}
          </div>)}
        {others.some((s) => s.allowed) && <details className="text-ui"><summary className="cursor-pointer py-2 font-medium text-fg-primary">{C('overview.otherSteps')}</summary><div className="pt-2"><StepForm id={p.id} choices={others.filter((s) => s.allowed)} reload={reload} /></div></details>}
      </Panel>

      <Panel title={C('overview.facts')} actions={!lock && <Button onClick={() => setEditing(true)}>{C('overview.edit')}</Button>}>
        {c.summary && <p className="max-w-prose whitespace-pre-line break-words text-ui text-fg-primary">{c.summary}</p>}
        <FactList>
          <Fact label={C('overview.category')}>{C(`category.${p.category}`)}</Fact>
          <Fact label={C('overview.facility')}>{facilities.find((f) => f.id === p.facility_id)?.name || C('form.noFacility')}</Fact>
          <Fact label={C('overview.since')}>{day(c.start_date)}</Fact>
          <Fact label={C('overview.until')}>{c.end_date ? day(c.end_date) : C('overview.openEnd')}</Fact>
          <Fact label={C('overview.location')}>{c.hidden ? C('overview.hidden') : c.location || undefined}</Fact>
          <Fact label={C('overview.participants')}><ul>{c.participants.map((x, i) => <li key={i}>{x.name} <span className="text-fg-secondary">({C(`role.${x.role}`)})</span></li>)}</ul></Fact>
        </FactList>
        {lock && lock !== 'readOnly' && <Lock why={lock} />}
        <RecordLine record={p.project} {...{ can, me, reload }} />
      </Panel>

      <Panel title={C('overview.outside')}>
        <FactList>
          {['VALIDATION', 'VERIFICATION'].map((x) => <Fact key={x} label={C(`overview.${x}`)}><Chip group="outsideState" value={said(x)} data-outside={x} /></Fact>)}
          <Fact label={C('overview.amount')} wide><strong className="font-semibold" data-amount="none">{C('overview.noAmount')}</strong> <span className="text-fg-secondary">{C('overview.noAmountNote')}</span></Fact>
        </FactList>
      </Panel>

      <Panel title={C('overview.findings')}>
        {p.findings.length ? <Findings items={p.findings} names={p.names} here={p.id} onOpen={onOpen} /> : <Quiet>{C('overview.noFindings')}</Quiet>}
        <Quiet>{C('checks.scope')}</Quiet>
      </Panel>
    </>);
}

function StepForm({ id, choices, reload, primary = false }) {
  const { C } = useCarbonTexts();
  return (
    <div className="max-w-prose"><Form name={primary ? 'step' : 'other-step'} submit={C('overview.go')} primary={primary} onDone={reload} send={(v) => esgSend('POST', `${CARBON}/projects/${id}/step`, { to: v.to || choices[0].to, reason: v.reason })}>
      {choices.length > 1 && <Select name="to" label={C('overview.to')} options={choices.map((s) => [s.to, C(`stage.${s.to}`)])} />}
      {choices.length === 1 && !primary && <p className="text-ui text-fg-primary">{C('overview.to')}: {C(`stage.${choices[0].to}`)}</p>}
      <Area name="reason" label={C('overview.reason')} required minLength={3} />
    </Form></div>);
}
