'use client';

// Overview, applicability and worklist. Every state comes from the service; this file counts rows and words them.
import { useState } from 'react';
import { CapabilityStatus } from '../../../../components/ui/CapabilityStatus';
import { FilterBar } from '../../../../components/ui/FilterBar';
import { StatusChip } from '../../../../components/ui/StatusChip';
import { esgSend } from '../../../../lib/esgApi';
import { Button, Input, Loading, Notice, Panel, Select, Table, useAction } from '../ui';
import { API, useComplianceTexts } from './texts';
import { CLASSES, ClassChip, ReviewForm, Reviews, StateChip } from './parts';

// Who can move an open point: the team itself, a second person in the team, or somebody qualified from outside.
const QUALIFIED = ['SOURCE_NOT_VERIFIED', 'OUTSIDE_CAPABILITY', 'CALCULATION_BLOCKED'];
const SECOND = ['SECOND_PERSON', 'REVIEW_PROFILE'];
export const helper = (row) => (QUALIFIED.includes(row.class) ? 'qualified' : SECOND.includes(row.action) ? 'second' : 'now');
export const TIMING_TONE = { IN_FORCE: 'info', EARLY_USE: 'waiting', NOT_YET: 'neutral', ENDED: 'neutral', DATE_MISSING: 'danger' };

export function OverviewView({ state, open }) {
  const { C, own } = useComplianceTexts();
  const d = state.data;
  return (
    <div className="space-y-8">
      <CapabilityStatus id="compliance_preparation" withNote />
      <Loading state={state} tall>
        {d && <>
          <Panel title={C('overview.title')} description={C('overview.note')}>
            {!d.period && <p className="text-ui text-fg-secondary">{C('noPeriod')}</p>}
            <div className="grid gap-x-8 gap-y-5 sm:grid-cols-3">
              {['now', 'second', 'qualified'].map((who) => (
                <div key={who} className="min-w-0 border-t-2 border-border-strong pt-3" data-open-points={who}>
                  <p className="font-display text-h2 font-bold tabular-nums text-fg-primary">{d.worklist.filter((r) => helper(r) === who).length}</p>
                  <p className="text-ui font-semibold text-fg-primary">{C(`helper.${who}`)}</p>
                  <p className="mt-1 text-ui text-fg-secondary">{C(`helper.${who}Note`)}</p>
                  <Button size="sm" className="mt-3" onClick={() => open('worklist', { who })}>{C('overview.show')}<span className="sr-only">: {C(`helper.${who}`)}</span></Button>
                </div>))}
            </div>
          </Panel>
          <Panel title={C('overview.frameworks')} description={C('overview.frameworksNote')}>
            <Table caption={C('asTable', { what: C('overview.frameworks') })} rows={d.frameworks} rowProps={(f) => ({ 'data-framework': f.id, 'data-timing': f.timing.state })} columns={[
              { key: 'name', label: C('framework'), render: (f) => <div className="max-w-md"><span className="font-medium">{own(f, 'name')}</span><span className="block text-caption text-fg-secondary">{own(f, 'note')}</span></div> },
              { key: 'timing', label: C('overview.timing'), render: (f) => <StatusChip tone={TIMING_TONE[f.timing.state]} className="!whitespace-normal">{C(`timing.${f.timing.state}`)}</StatusChip> },
              { key: 'applicable', label: C('overview.applicable'), align: 'right', render: (f) => <span className="tabular-nums">{f.summary.applicable} / {f.summary.requirements}</span> },
              { key: 'classes', label: C('overview.states'), render: (f) => <ul className="space-y-1">{CLASSES.filter((c) => f.summary.classes[c]).map((c) => <li key={c} className="flex justify-between gap-4 max-sm:justify-end"><ClassChip value={c} /><span className="font-semibold tabular-nums">{f.summary.classes[c]}</span></li>)}</ul> },
              { key: 'open', label: C('versions.actions'), hideLabel: true, align: 'right', render: (f) => <Button size="sm" onClick={() => open('requirements', { framework: f.id })}>{C('open')}<span className="sr-only">: {own(f, 'name')}</span></Button> }]} />
          </Panel>
          <p className="max-w-prose border-l-2 border-status-warning py-1 pl-4 text-ui text-fg-secondary">{C('notice')}</p>
        </>}
      </Loading>
    </div>);
}

export function WorklistView({ state, open, who: first = '' }) {
  const { C, own, need } = useComplianceTexts();
  const [who, setWho] = useState(first);
  const [framework, setFramework] = useState('');
  const d = state.data;
  const rows = (d?.worklist || []).filter((r) => (!who || helper(r) === who) && (!framework || r.framework === framework));
  return (
    <Panel title={C('worklist.title')} description={C('worklist.note')}>
      <Loading state={state} tall>
        {d && <>
          <FilterBar label={C('worklist.filters')} end={<p role="status" className="text-ui text-fg-secondary">{C('worklist.count', { count: rows.length })}</p>}>
            <Select label={C('worklist.who')} value={who} onChange={(e) => setWho(e.target.value)} options={[['', C('all')], ...['now', 'second', 'qualified'].map((x) => [x, C(`helper.${x}`)])]} />
            <Select label={C('framework')} value={framework} onChange={(e) => setFramework(e.target.value)} options={[['', C('all')], ...d.frameworks.map((f) => [f.id, own(f, 'name')])]} />
          </FilterBar>
          {rows.length === 0 ? <p className="text-ui text-fg-secondary">{C('worklist.none')}</p> : (
            <Table caption={C('asTable', { what: C('worklist.title') })} tall rows={rows} rowProps={(r) => ({ 'data-requirement': r.id })} columns={[
              { key: 'ref', label: C('requirement'), render: (r) => <div className="max-w-xs"><span className="text-caption text-fg-secondary">{r.ref}</span><span className="block font-medium">{own(r, 'title')}</span></div> },
              { key: 'duty', label: C('duty.title'), render: (r) => <div className="max-w-[14rem]">{C(`duty.${r.duty}`)}<span className="block text-caption text-fg-secondary">{C(`addressee.${r.addressee}`)}</span></div> },
              { key: 'class', label: C('state.title'), render: (r) => <ClassChip value={r.class} /> },
              { key: 'missing', label: C('missing'), render: (r) => <div className="max-w-xs text-fg-secondary">{r.missing.map((n) => need(n, d.fields)).join('; ') || '—'}</div> },
              { key: 'action', label: C('worklist.next'), render: (r) => <div className="max-w-[14rem]"><span className="font-medium">{C(`action.${r.action}`)}</span>{r.responsible && <span className="block text-caption text-fg-secondary">{r.responsible}</span>}</div> },
              { key: 'open', label: C('versions.actions'), hideLabel: true, align: 'right', render: (r) => <Button size="sm" onClick={() => open('requirements', { framework: r.framework, requirement: r.id })}>{C('open')}<span className="sr-only">: {r.ref}</span></Button> }]} />)}
        </>}
      </Loading>
    </Panel>);
}

const YES = { '': null, yes: true, no: false };
const answer = (v) => (v === true ? 'yes' : v === false ? 'no' : '');
const PROCESSES = ['spinning', 'knitting_weaving', 'integrated_textile', 'dyeing_printing', 'washing', 'sewing', 'diesel_generator', 'groundwater'];
const AMOUNT = { dyeing_printing: 't/day', washing: 't/day', diesel_generator: 'kVA', groundwater: 'm³/day' };

function ProfileForm({ d, reload }) {
  const { C, word } = useComplianceTexts();
  const action = useAction();
  const saved = d.profile?.content || {};
  const [facts, setFacts] = useState(() => Object.fromEntries(Object.keys(d.facts).map((f) => [f, answer(saved.facts?.[f])])));
  const [processes, setProcesses] = useState(() => ({ ...saved.processes }));
  const save = async (e) => {
    e.preventDefault();
    const data = new FormData(e.currentTarget);
    const body = { facts: Object.fromEntries(Object.entries(facts).map(([f, v]) => [f, YES[v]])), reasons: Object.fromEntries(Object.keys(facts).filter((f) => data.get(`why-${f}`)).map((f) => [f, data.get(`why-${f}`)])),
      processes, publication_date: data.get('publication_date') || null, base_version: d.profile?.version || null };
    if (await action.run(() => esgSend('PUT', `${API}/profile`, body), C('profile.saved'))) reload();
  };
  return (
    <form onSubmit={save} className="space-y-6" data-profile-form>
      <div className="divide-y divide-border-subtle border-y border-border-subtle">
        {Object.entries(d.facts).map(([f, texts]) => (
          <div key={f} className="grid gap-3 py-4 lg:grid-cols-[1fr_9rem_1.2fr] lg:items-end" data-fact={f}>
            <p className="self-center text-ui font-medium text-fg-primary">{word(texts)}</p>
            <Select label={C('profile.answer')} aria-label={`${word(texts)}: ${C('profile.answer')}`} value={facts[f]} onChange={(e) => setFacts((x) => ({ ...x, [f]: e.target.value }))} options={[['', C('profile.unknown')], ['yes', C('profile.yes')], ['no', C('profile.no')]]} />
            <Input label={C('profile.reason')} aria-label={`${word(texts)}: ${C('profile.reason')}`} name={`why-${f}`} required={facts[f] !== ''} defaultValue={saved.reasons?.[f] || ''} maxLength={1000} />
          </div>))}
      </div>
      <fieldset className="space-y-3">
        <legend className="text-base font-semibold text-fg-primary">{C('profile.processes')}</legend>
        <p className="max-w-prose text-ui text-fg-secondary">{C('profile.processesNote')}</p>
        <div className="grid gap-x-6 gap-y-2 sm:grid-cols-2">
          {PROCESSES.map((p) => (
            <div key={p} className="flex min-h-[44px] items-center justify-between gap-4 border-b border-border-subtle py-1">
              <label className="flex items-center gap-2.5 text-ui text-fg-primary"><input type="checkbox" className="h-4 w-4 accent-accent" checked={p in processes} onChange={(e) => setProcesses(({ [p]: _, ...rest }) => (e.target.checked ? { ...rest, [p]: null } : rest))} />{C(`process.${p}`)}</label>
              {p in processes && AMOUNT[p] && <span className="flex items-center gap-2 text-caption text-fg-secondary"><input type="number" min="0" step="any" aria-label={`${C(`process.${p}`)} (${AMOUNT[p]})`} value={processes[p] ?? ''} onChange={(e) => setProcesses((x) => ({ ...x, [p]: e.target.value === '' ? null : Number(e.target.value) }))}
                className="h-10 w-24 rounded-control border border-border-strong bg-bg-surface px-2 text-right text-ui tabular-nums text-fg-primary" />{AMOUNT[p]}</span>}
            </div>))}
        </div>
      </fieldset>
      <div className="sm:max-w-xs"><Input type="date" label={C('profile.publication')} hint={C('profile.publicationNote')} name="publication_date" defaultValue={saved.publication_date || ''} /></div>
      <Notice error={action.error} message={action.message} />
      <Button type="submit" variant="primary" loading={action.busy}>{C('profile.save')}</Button>
    </form>);
}

export function ApplicabilityView({ state, bangladesh, me, can }) {
  const { C, own, word } = useComplianceTexts();
  const d = state.data;
  const p = d?.profile;
  const b = d?.bd_categories;
  return (
    <Loading state={state} tall>
      {d && <div className="space-y-8">
        <Panel title={C('profile.title')} description={C('profile.note')} actions={p && <StateChip value={p.state} />}>
          {can.write ? <ProfileForm key={p?.id || 'new'} d={d} reload={state.reload} /> : (
            <Table caption={C('asTable', { what: C('profile.title') })} rows={Object.entries(d.facts).map(([id, x]) => ({ id, text: word(x), value: answer(p?.content.facts[id]), why: p?.content.reasons[id] }))} rowProps={(r) => ({ 'data-fact': r.id })} columns={[
              { key: 'text', label: C('profile.statement') }, { key: 'value', label: C('profile.answer'), render: (r) => C(`profile.${r.value || 'unknown'}`) }, { key: 'why', label: C('profile.reason') }]} />)}
          {p && <Reviews items={p.reviews} />}
          {p && can.review && p.created_by !== me && !p.reviews.length && <ReviewForm record={p} onDone={state.reload} />}
        </Panel>
        <Panel title={C('schedule.title')} description={C('schedule.note')}>
          {b.matches.length > 0 ? (
            <Table caption={C('asTable', { what: C('schedule.title') })} rowKey="key" rows={b.matches.map((m) => ({ ...m, key: m.process + m.category }))} columns={[
              { key: 'process', label: C('profile.processes'), render: (m) => C(`process.${m.process}`) }, { key: 'value', label: C('schedule.amount'), align: 'right', render: (m) => (m.unit ? `${m.value} ${m.unit}` : '—') },
              { key: 'category', label: C('schedule.category'), render: (m) => <span data-category={m.category}>{C(`schedule.${m.category}`)}</span> }, { key: 'schedule1_no', label: C('schedule.entry') }]} />)
            : <p className="text-ui text-fg-secondary">{C('schedule.none')}</p>}
          {b.unlisted.length > 0 && <p className="text-ui text-fg-secondary">{C('schedule.unlisted', { list: b.unlisted.map((x) => C(`process.${x}`)).join('; ') })}</p>}
        </Panel>
        <Panel title={C('whom.title')} description={C('whom.note')}>
          <Loading state={bangladesh} tall>
            <Table caption={C('asTable', { what: C('whom.title') })} rows={bangladesh.data?.requirements || []} rowProps={(r) => ({ 'data-requirement': r.id })} columns={[
              { key: 'ref', label: C('requirement'), render: (r) => <div className="max-w-xs"><span className="text-caption text-fg-secondary">{r.ref}</span><span className="block font-medium">{own(r, 'title')}</span></div> },
              { key: 'addressee', label: C('whom.binds'), render: (r) => <span data-addressee={r.addressee}>{C(`addressee.${r.addressee}`)}</span> }, { key: 'duty', label: C('duty.title'), render: (r) => C(`duty.${r.duty}`) },
              { key: 'class', label: C('state.title'), render: (r) => <ClassChip value={r.class} /> }]} />
          </Loading>
        </Panel>
      </div>}
    </Loading>);
}
