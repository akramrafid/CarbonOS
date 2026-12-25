'use client';

// One incident: what was seen, the curve around it, what to look at, the readings behind it, and what people did.
import { useRef, useState } from 'react';
import Link from 'next/link';
import { sectionHref } from '../../../../config/workspaceSections';
import { EvidenceDrawer, EvidenceSection, Fact, FactList } from '../../../../components/ui/EvidenceDrawer';
import { StatusChip } from '../../../../components/ui/StatusChip';
import { formatDates } from '../../../../lib/format';
import { esgSend } from '../../../../lib/esgApi';
import { Button, Field, Loading, Notice, Select, personName, useAction, useEsgData } from '../ui';
import { History } from './DevicesView';
import { TONE, around, figure, localDay, stepFor } from './monitoringModel';
import { Chip, Curve, Simulated, useReports } from './parts';
import { METERS, useMonitoringTexts } from './texts';

export default function IncidentDrawer({ id, list, onMove, points, zone, can, now, choosePoint, chooseRange, onClose, onChanged }) {
  const { M, t, when, code } = useMonitoringTexts();
  const found = useEsgData(`${METERS}/incidents/${id}`);
  const i = found.data?.incident;
  const subject = found.data?.subject;
  const point = points.find((p) => p.id === i?.subject_id);
  const changed = () => { found.reload(); onChanged(); };
  const days = i && around(i, zone, now);
  const place = list.indexOf(id);
  const toMeter = () => { onClose(); chooseRange(days); choosePoint(point.id); };
  return (
    <EvidenceDrawer onClose={onClose} data-incident-drawer title={i ? code('rule', i.rule) : M('incidents.one')} subtitle={subject && `${subject.name}${subject.code ? ` (${subject.code})` : ''}`}>
      <Loading tall state={found}>{i && (
        <div className="space-y-6" key={id}>
          {list.length > 1 && place >= 0 && (
            <nav aria-label={M('incidents.list')} className="flex items-center justify-between gap-3 border-b border-border-subtle pb-3 text-ui text-fg-secondary" data-incident-nav>
              <Button size="sm" disabled={place === 0} onClick={() => onMove(list[place - 1])}>{M('incident.before')}</Button>
              <span className="tabular-nums" role="status">{M('incident.place', { place: place + 1, all: list.length })}</span>
              <Button size="sm" disabled={place === list.length - 1} onClick={() => onMove(list[place + 1])}>{M('incident.after')}</Button>
            </nav>)}
          <div className="flex flex-wrap gap-x-5 gap-y-1">
            <Chip group="incident" value={i.state} data-incident-state={i.state} /><StatusChip tone={TONE.severity[i.severity]}>{M(`severity.${i.severity}`)}</StatusChip>{i.simulated && <Simulated />}
          </div>
          <EvidenceSection title={M('incident.seen')}>
            <p className="text-ui text-fg-primary" data-incident-why>{code('ruleWhy', i.rule)}</p>
            <FactList>
              <Fact label={M('incidents.first')}>{when(i.first_at, zone, 'full')}</Fact><Fact label={M('incidents.last')}>{when(i.last_at, zone, 'full')}</Fact>
              <Fact label={M('incident.detected')}>{when(i.detected_at, zone, 'full')}</Fact><Fact label={M('incident.due')}>{when(i.due_at, zone, 'full')}{i.overdue && <span className="block text-caption font-semibold text-status-danger">{M('incidents.overdue')}</span>}</Fact>
              <Details d={i.details} zone={zone} facilityId={!can.facilityOnly && i.facility_id} />
            </FactList>
          </EvidenceSection>
          {point && point.nature !== 'STATE' && <Around key={`${days.start}${days.end}`} point={point} days={days} onOpen={toMeter} />}
          <EvidenceSection title={M('incident.next')}><p className="text-ui text-fg-primary">{code('ruleNext', i.rule)}</p><p className="text-ui text-fg-secondary">{M('incident.noMachine')}</p></EvidenceSection>
          <Actions key={i.state} {...{ i, can }} onDone={changed} />
          {i.outcome && <EvidenceSection title={M('incident.closed')}><FactList><Fact label={M('incident.outcome')}>{M(`outcome.${i.outcome}`)}</Fact><Fact label={M('incident.by')}>{personName(i.closed_by, t)}</Fact><Fact wide label={M('setup.reason')}>{i.close_reason}</Fact></FactList></EvidenceSection>}
          <History events={found.data.history} {...{ M, t, when, zone, code }} />
          <p className="text-caption text-fg-muted">{M('incident.version', { version: i.rules_version })}</p>
        </div>)}</Loading>
    </EvidenceDrawer>
  );
}

/** The curve of the meter around the incident, with its findings as bands. */
function Around({ point, days, onOpen }) {
  const { M, language } = useMonitoringTexts();
  const [time, setTime] = useState(null);
  const answer = useReports([point.id], days, stepFor(days))[point.id];
  return (
    <EvidenceSection title={M('incident.around')} data-around>
      <Loading state={{ data: answer?.data, error: answer?.error, loading: !answer }}>
        {answer?.data && <Curve report={answer.data} time={time} onTime={setTime} title={M(`kind.${point.kind}`)} period={formatDates(days.start, days.end, language)} label={`${point.name}. ${M('chart.keys')}`} />}
        <Button variant="link" onClick={onOpen}>{M('incident.openMeter')}</Button>
      </Loading>
    </EvidenceSection>
  );
}

/** The numbers the rule kept, in words. Times are on the clocks of the facility. */
function Details({ d, zone, facilityId }) {
  const { M, language, when } = useMonitoringTexts();
  const say = {
    offset_s: (v) => M('detail.seconds', { count: figure(v) }), expected_within_s: (v) => M('minutes', { count: figure(v / 60) }), last_message_at: (v) => when(v, zone, 'full'), last_reading_at: (v) => when(v, zone, 'full'), ends_at: (v) => when(v, zone, 'full'),
    valid_until: (v) => formatDates(v, v, language), amount: figure, rest: figure, meter: figure, bill: figure, difference_pct: (v) => `${figure(v)} %`,
    record_id: facilityId && (() => <Link href={sectionHref('ledger', { facility: facilityId })} className="text-accent underline underline-offset-4">{M('detail.openRecord')}</Link>),
    times: (v) => <ul className="tabular-nums">{v.slice(0, 5).map(([a, b]) => <li key={a}>{when(a, zone)}{b !== a && ` – ${localDay(a, zone) === localDay(b, zone) ? when(b, zone, 'time') : when(b, zone)}`}</li>)}{v.length > 5 && <li className="text-caption text-fg-secondary">{M('detail.more', { count: v.length - 5 })}</li>}</ul>,
  };
  return Object.entries(d || {}).filter(([k, v]) => say[k] && v !== null).map(([k, v]) => <Fact key={k} wide={k === 'times'} label={M(`detail.${k}`)}>{say[k](v)}</Fact>);
}

/** What this person may do now. The service decides again: who set up a meter cannot close an incident about it. */
function Actions({ i, can, onDone }) {
  const { M } = useMonitoringTexts();
  const action = useAction();
  const field = useRef(null);
  const [note, setNote] = useState('');
  const [outcome, setOutcome] = useState('');
  const [document, setDocument] = useState('');
  const works = can.operate;
  const documents = useEsgData(works ? '/api/esg/evidence-documents?status=APPROVED&limit=100' : null).data?.items || [];
  if (!works) return <p className="text-ui text-fg-secondary">{M('act.readOnly')}</p>;
  const closed = ['RESOLVED', 'DISMISSED'].includes(i.state);
  const verbs = ['comment', ...(closed ? [] : [i.state === 'DETECTED' && 'acknowledge', i.state !== 'INVESTIGATING' && 'investigate']), ...(can.review ? (closed ? ['reopen'] : ['resolve', 'dismiss']) : [])].filter(Boolean);
  const act = async (verb) => {
    if (['comment', 'resolve', 'dismiss', 'reopen'].includes(verb) && note.trim().length < 3) { field.current.reportValidity(); field.current.focus(); return; }
    const closing = verb === 'resolve' || verb === 'dismiss';
    const body = { action: verb, comment: note.trim() || undefined, evidence_document_id: document || undefined, outcome: closing ? outcome || undefined : undefined };
    if (await action.run(() => esgSend('POST', `${METERS}/incidents/${i.id}`, body), M('act.saved'))) { setNote(''); setOutcome(''); onDone(); }
  };
  return (
    <EvidenceSection title={M('act.title')} data-incident-actions>
      <Field label={M('act.note')} hint={M('act.noteHint')}>{(props) => <textarea {...props} ref={field} required minLength={3} rows={2} maxLength={2000} value={note} onChange={(e) => setNote(e.target.value)} className="w-full rounded-control border border-border-strong bg-bg-surface px-3 py-2 text-ui text-fg-primary" />}</Field>
      {can.review && !closed && <Select label={M('act.outcome')} hint={M('act.outcomeHint')} value={outcome} onChange={(e) => setOutcome(e.target.value)} options={[['', M('form.choose')], ...['DEFECT_CONFIRMED', 'DATA_FAULT', 'EXPECTED', 'NOT_EXPLAINED'].map((o) => [o, M(`outcome.${o}`)])]} />}
      {documents.length > 0 && <Select label={M('act.document')} value={document} onChange={(e) => setDocument(e.target.value)} options={[['', M('act.noDocument')], ...documents.map((d) => [d.id, d.title || d.original_filename || d.id])]} />}
      <div className="flex flex-wrap gap-2">{verbs.map((v) => <Button key={v} size="sm" data-act={v} disabled={action.busy} onClick={() => act(v)}>{M(`act.${v}`)}</Button>)}</div>
      <p className="text-caption text-fg-secondary">{M('act.other')}</p>
      <Notice error={action.error} message={action.message} />
    </EvidenceSection>
  );
}
