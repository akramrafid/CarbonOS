'use client';

// The internal review: who has an interest, who looks at what, and what has to be corrected.
import { esgSend } from '../../../../lib/esgApi';
import { StatusChip } from '../../../../components/ui/StatusChip';
import { Input, Loading, Panel, Select, useEsgData } from '../ui';
import { Area, CommentForm, EvidencePick, Folded, Form, Quiet, RecordLine, grid, ticked } from './parts';
import { CARBON, useCarbonTexts } from './texts';

export default function ReviewPart({ project: p, reload, can, me }) {
  const { C, who, signed } = useCarbonTexts();
  const history = useEsgData(`${CARBON}/projects/${p.id}/history?limit=200`);
  const events = history.data?.items || [];
  const again = () => { history.reload(); reload(); };
  const over = ['WITHDRAWN', 'CLOSED'].includes(p.stage);
  const interests = events.filter((e) => e.code === 'INTEREST_DECLARED');
  const tasks = events.filter((e) => e.code === 'ASSIGNED');
  const comments = events.filter((e) => e.code === 'COMMENT' && e.subject === 'PROJECT');
  const answersTo = (key) => p.answers.filter((a) => a.content.action_key === key);
  return (
    <>
      <Panel title={C('review.interest')} description={C('review.interestNote')}>
        <Loading state={history}><ul className="space-y-2 text-ui text-fg-primary" data-interests>{interests.map((e) => <li key={e.id} data-conflict={e.content.conflict}>{C(e.content.conflict ? 'review.declared' : 'review.declaredNone', { who: who(e.actor) })}. <span className="break-words text-fg-secondary">{e.content.text} ({signed(e)})</span></li>)}</ul></Loading>
        {can.review && !over && (
          <Folded label={C('review.declare')} name="interest">{(close) => (
            <Form name="interest" submit={C('review.declare')} onDone={() => { close(); again(); }} send={(v) => esgSend('POST', `${CARBON}/projects/${p.id}/interest`, { conflict: v.conflict === 'yes', text: v.text })}>
              <fieldset className="space-y-1"><legend className="sr-only">{C('review.interest')}</legend>{['no', 'yes'].map((x) => <label key={x} className="flex items-center gap-3 py-1.5 text-ui text-fg-primary"><input type="radio" name="conflict" value={x} required className="h-5 w-5 accent-accent" />{C(x === 'yes' ? 'review.hasInterest' : 'review.noInterest')}</label>)}</fieldset>
              <Area name="text" label={C('review.interestText')} required minLength={3} />
            </Form>)}</Folded>)}
      </Panel>

      <Panel title={C('review.corrections')} description={C('review.correctionsNote')}>
        {p.actions.length === 0 && <Quiet>{C('review.noCorrections')}</Quiet>}
        <ul className="space-y-8">{p.actions.map((a) => (
          <li key={a.id} className="space-y-3" data-correction={a.open ? 'open' : 'closed'}>
            <p className="flex flex-wrap items-center gap-x-4 gap-y-1"><span className="text-ui font-semibold text-fg-primary">{a.title}</span><StatusChip tone={a.open ? 'waiting' : 'neutral'}>{C(a.open ? 'review.openCorrection' : 'review.closedCorrection')}</StatusChip><span className="text-caption text-fg-secondary">{C(`review.${a.content.severity}`)}, {signed(a)}</span></p>
            <p className="max-w-prose break-words text-ui text-fg-primary">{a.content.text}</p>
            {answersTo(a.record_key).map((x) => <div key={x.id} className="space-y-2 border-l-2 border-border-strong pl-4"><p className="max-w-prose break-words text-ui text-fg-primary">{x.content.text}</p><RecordLine record={x} title={`${C('review.answer')}: ${a.title}`} {...{ can, me, reload }} /></div>)}
            {a.open && can.write && !over && (
              <Folded label={C('review.answer')} name="answer">{(close) => (
                <Form name="answer" submit={C('review.answerSend')} onDone={() => { close(); again(); }} send={(v, form) => esgSend('POST', `${CARBON}/projects/${p.id}/answers`, { action_key: a.record_key, text: v.text, evidence: ticked(form, 'evidence') })}>
                  <Area name="text" label={C('review.answer')} required minLength={3} /><EvidencePick name="evidence" evidence={p.evidence} />
                </Form>)}</Folded>)}
          </li>))}</ul>
        {can.review && !over && (
          <Folded label={C('review.ask')} name="correction">{(close) => (
            <Form name="correction" submit={C('review.ask')} onDone={() => { close(); again(); }} send={(v) => esgSend('POST', `${CARBON}/projects/${p.id}/actions`, { title: v.title, text: v.text, severity: v.severity, about_key: null })}>
              <div className="grid gap-4 sm:grid-cols-2"><Input name="title" required maxLength={200} label={C('review.titleField')} /><Select name="severity" label={C('review.severity')} options={['MUST_FIX', 'SHOULD_FIX'].map((x) => [x, C(`review.${x}`)])} /></div>
              <Area name="text" label={C('review.text')} required minLength={3} />
            </Form>)}</Folded>)}
      </Panel>

      <Panel title={C('review.tasks')}>
        {tasks.length === 0 ? <Quiet>{C('review.noTasks')}</Quiet> : <ul className="space-y-1 text-ui text-fg-primary">{tasks.map((e) => <li key={e.id} data-task>{C('review.assigned', { who: who(e.content.person), task: e.content.task })} <span className="text-caption text-fg-secondary">{signed(e)}</span></li>)}</ul>}
        {can.admin && !over && <Folded label={C('review.assign')} name="task">{(close) => <TaskForm id={p.id} onDone={() => { close(); again(); }} />}</Folded>}
      </Panel>

      <Panel title={C('record.comments')}>
        {comments.length === 0 ? <Quiet>{C('record.noComments')}</Quiet> : <ul className="space-y-3">{comments.map((e) => <li key={e.id} className="text-ui text-fg-primary"><p className="max-w-prose break-words">{e.content.text}</p><p className="text-caption text-fg-secondary">{signed(e)}</p></li>)}</ul>}
        {(can.write || can.review) && <div className="max-w-prose"><CommentForm projectId={p.id} onDone={again} /></div>}
      </Panel>
    </>);
}

function TaskForm({ id, onDone }) {
  const { C, who } = useCarbonTexts();
  const members = useEsgData('/api/esg/members');
  return (
    <Loading state={members}>{members.data && (
      <Form name="task" submit={C('review.assign')} onDone={onDone} send={(v) => esgSend('POST', `${CARBON}/projects/${id}/assignments`, { person: v.person, task: v.task })}>
        <div className={grid}><Select name="person" label={C('review.person')} options={members.data.map((m) => [m.user_sub, who(m.user_sub)])} /></div>
        <Area name="task" label={C('review.task')} required minLength={3} />
      </Form>)}</Loading>);
}
