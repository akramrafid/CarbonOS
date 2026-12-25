'use client';

// The register of devices. "In service" means that a device may send. Whether it does is read from its messages.
import { useState } from 'react';
import { EvidenceDrawer, EvidenceSection, Fact, FactList } from '../../../../components/ui/EvidenceDrawer';
import { formatDates } from '../../../../lib/format';
import { esgSend } from '../../../../lib/esgApi';
import { Button, Input, Loading, Notice, Panel, Table, personName, useAction, useEsgData } from '../ui';
import { figure, troubleFirst } from './monitoringModel';
import { Chip, OpenIncidents, Simulated } from './parts';
import { Decision } from './Decision';
import { CalibrationForm, DeviceForm, PointForm } from './RegisterForms';
import RetentionPanel from './RetentionPanel';
import { METERS, useMonitoringTexts } from './texts';

export default function DevicesView({ facility, devices, points, zone, can, me, isDemo, reload, choosePoint }) {
  const { M, when } = useMonitoringTexts();
  const [form, setForm] = useState(null);
  const [open, setOpen] = useState(null);
  const [said, setSaid] = useState(null);
  const gateways = devices.filter((d) => d.role === 'GATEWAY');
  const done = (text) => (row) => { setForm(null); setSaid(M(text, { name: row.name })); reload(); };
  const pointOf = Object.fromEntries(points.map((p) => [p.device_id, p]));
  const meters = troubleFirst(devices.filter((d) => d.role === 'METER').map((d) => ({ ...d, contact: pointOf[d.id]?.contact, incidents: pointOf[d.id]?.incidents })));
  const heard = points.filter((p) => p.contact === 'HEARD').length;
  const name = (d) => <><Button variant="link" className="text-left" onClick={() => setOpen(d.id)}>{d.name}</Button>{d.simulated && <Simulated className="ml-2 align-middle" />}{!d.name.includes(d.serial) && <span className="block text-caption text-fg-secondary">{d.maker} {d.model}, {d.serial}</span>}</>;
  return (
    <div className="space-y-10">
      {points.length > 0 && <p className="text-h3 font-semibold tabular-nums text-fg-primary" data-heard>{M('devices.heard', { heard, all: points.length })}</p>}
      <Notice message={said} />
      {can.write && (form === 'device' ? <DeviceForm {...{ facility, devices, isDemo }} onDone={done('devices.registered')} onCancel={() => setForm(null)} />
        : form === 'point' ? <PointForm {...{ facility, isDemo }} onDone={done('devices.pointRegistered')} onCancel={() => setForm(null)} />
          : <div className="flex flex-wrap gap-3"><Button onClick={() => setForm('device')}>{M('form.registerDevice')}</Button><Button onClick={() => setForm('point')}>{M('form.registerPoint')}</Button></div>)}
      <Panel title={M('devices.gateways')} description={M('devices.gatewaysNote')}>
        {gateways.length === 0 ? <p className="text-ui text-fg-secondary">{M('devices.noGateway')}</p> : gateways.map((d) => (
          <article key={d.id} data-gateway-health={d.health.contact} className="grid gap-x-8 gap-y-4 border-t border-border-subtle pt-4 first:border-0 first:pt-0 lg:grid-cols-[16rem_minmax(0,1fr)]">
            <div className="space-y-1">{name(d)}<div className="flex flex-wrap gap-x-4"><Chip group="contact" value={d.health.contact} /><OpenIncidents incidents={d.incidents} /></div></div>
            <dl className="grid grid-cols-2 gap-x-6 gap-y-3 sm:grid-cols-3 xl:grid-cols-5">
              <Fact label={M('devices.permission')}><Chip group="device" value={d.state} /></Fact>
              <Fact label={M('devices.last')}>{d.health.last_message_at ? when(d.health.last_message_at, zone) : M('devices.never')}</Fact>
              <Fact label={M('devices.clock')}>{d.health.clock_offset_s === null ? M('devices.clockUnknown') : M(d.health.clock_wrong ? 'devices.clockWrong' : 'devices.clockRight', { seconds: figure(Math.abs(d.health.clock_offset_s)) })}</Fact>
              <Fact label={M('devices.day')}>{M('devices.dayCounts', { stored: figure(d.health.last_day.stored), refused: figure(d.health.last_day.refused), repeated: figure(d.health.last_day.repeated) })}</Fact>
              <Fact label={M('devices.key')}>{d.health.key_ends_at ? M('devices.keyEnds', { at: when(d.health.key_ends_at, zone, 'full') }) : M('devices.noKey')}</Fact>
            </dl>
          </article>))}
      </Panel>
      <Panel title={M('devices.meters')} description={M('devices.metersNote')}>
        {meters.length === 0 ? <p className="text-ui text-fg-secondary">{M('devices.noMeter')}</p> : (
          <Table caption={M('table', { what: M('devices.meters') })} rows={meters} rowProps={(d) => ({ 'data-device': d.serial })} columns={[
            { key: 'name', label: M('form.name'), render: name },
            { key: 'point', label: M('devices.measures'), render: (d) => (pointOf[d.id] ? <Button variant="link" className="text-left" onClick={() => choosePoint(pointOf[d.id].id)}>{pointOf[d.id].name}</Button> : <span className="text-fg-secondary">{M('devices.nothingYet')}</span>) },
            { key: 'contact', label: M('devices.contact'), render: (d) => (pointOf[d.id] ? <span className="flex flex-wrap gap-x-4 max-sm:justify-end"><Chip group="contact" value={pointOf[d.id].contact} /><OpenIncidents incidents={d.incidents} /></span> : '—') },
            { key: 'last', label: M('devices.lastReading'), render: (d) => <span className="tabular-nums">{pointOf[d.id]?.last_at ? when(pointOf[d.id].last_at, zone) : '—'}</span> },
            ...(gateways.length > 1 ? [{ key: 'gateway', label: M('form.gateway'), render: (d) => gateways.find((g) => g.id === d.gateway_id)?.name || '—' }] : []),
          ]} />)}
      </Panel>
      <p role="note" data-physical-blocked className="max-w-prose border-l-2 border-border-strong pl-4 text-ui text-fg-secondary"><span className="font-semibold text-fg-primary">{M('devices.blockedTitle')}</span> {M('devices.blocked')}</p>
      {!can.facilityOnly && <RetentionPanel {...{ zone, can, me }} />}
      {open && <DeviceDrawer id={open} {...{ zone, can, me, reload }} onClose={() => setOpen(null)} />}
    </div>
  );
}

const TO = { REGISTERED: ['IN_SERVICE', 'REMOVED'], IN_SERVICE: ['PAUSED', 'REMOVED'], PAUSED: ['IN_SERVICE', 'REMOVED'], REMOVED: [] };

function DeviceDrawer({ id, zone, can, me, reload, onClose }) {
  const { M, t, language, when, code } = useMonitoringTexts();
  const found = useEsgData(`${METERS}/devices/${id}`);
  const [adding, setAdding] = useState(false);
  const d = found.data;
  const changed = () => { setAdding(false); found.reload(); reload(); };
  return (
    <EvidenceDrawer onClose={onClose} title={d?.name || M('devices.one')} subtitle={d && `${M(`role.${d.role}`)}, ${d.maker} ${d.model}`} data-device-drawer>
      <Loading tall state={found}>{d && (
        <div className="space-y-6">
          <div className="flex flex-wrap items-center gap-x-5 gap-y-1">{d.simulated && <Simulated />}<Chip group="device" value={d.state} />{d.health && <Chip group="contact" value={d.health.contact} />}</div>
          <EvidenceSection title={M('devices.facts')}>
            <FactList>
              <Fact label={M('form.serial')}>{d.serial}</Fact><Fact label={M('form.firmware')}>{d.firmware}</Fact>
              <Fact label={M('devices.enteredBy')}>{personName(d.created_by, t)}</Fact><Fact label={M('devices.stateBy')}>{personName(d.state_by, t)}</Fact>
            </FactList>
            <Move key={d.state} {...{ d, can, me }} onDone={changed} />
          </EvidenceSection>
          {d.role === 'GATEWAY' && <Keys {...{ d, can, zone }} onDone={changed} />}
          {d.role === 'METER' && (
            <EvidenceSection title={M('calibration.title')} data-calibrations>
              {d.simulated ? <p className="text-ui text-fg-secondary">{M('calibration.simulated')}</p> : (
                <>
                  {d.calibrations.length === 0 && <p className="text-ui text-fg-secondary">{M('calibration.none')}</p>}
                  {d.calibrations.map((c) => (
                    <div key={c.id} className="space-y-2 border-l-2 border-border-strong pl-3">
                      <Chip group="decision" value={c.state} />
                      <p className="text-ui text-fg-primary">{M('calibration.line', { number: c.certificate_no, laboratory: c.laboratory, dates: formatDates(c.calibrated_on, c.valid_until, language) })}</p>
                      <p className="text-caption text-fg-secondary">{c.uncertainty_pct ? M('calibration.pct', { value: figure(c.uncertainty_pct) }) : M('calibration.pctUnknown')}</p>
                      {c.state === 'WAITING' && can.review && <Decision path={`${METERS}/calibrations/${c.id}/decision`} own={c.created_by === me} onDone={changed} />}
                    </div>))}
                  {can.write && (adding ? <CalibrationForm device={d} onDone={changed} onCancel={() => setAdding(false)} /> : <Button onClick={() => setAdding(true)}>{M('calibration.add')}</Button>)}
                </>)}
            </EvidenceSection>)}
          <History events={d.history} {...{ M, t, when, zone, code }} />
        </div>)}</Loading>
    </EvidenceDrawer>
  );
}

/** Putting a device into service is for somebody who did not enter it; real devices are not released. */
function Move({ d, can, me, onDone }) {
  const { M } = useMonitoringTexts();
  const action = useAction();
  const [reason, setReason] = useState('');
  const own = d.created_by === me;
  const to = TO[d.state].filter((x) => (x === 'IN_SERVICE' ? can.review && !own && d.simulated : can.write));
  if (!to.length) return d.state !== 'REMOVED' && !d.simulated ? <p className="text-ui text-fg-secondary">{M('devices.blocked')}</p> : null;
  const move = async (state) => { if (await action.run(() => esgSend('POST', `${METERS}/devices/${d.id}/state`, { state, reason }))) onDone(); };
  return (
    <div className="space-y-3" data-move>
      <Input label={M('setup.reason')} value={reason} onChange={(e) => setReason(e.target.value)} maxLength={2000} />
      <div className="flex flex-wrap gap-2">{to.map((x) => <Button key={x} size="sm" variant={x === 'REMOVED' ? 'destructive' : 'secondary'} disabled={action.busy || reason.trim().length < 3} onClick={() => move(x)}>{M(`move.${x}`)}</Button>)}</div>
      {own && can.review && d.state !== 'IN_SERVICE' && <p className="text-caption text-fg-secondary">{M('devices.otherStarts')}</p>}
      <Notice error={action.error} />
    </div>
  );
}

/** A key is shown once. The service keeps only its fingerprint. */
function Keys({ d, can, zone, onDone }) {
  const { M, when } = useMonitoringTexts();
  const action = useAction();
  const [key, setKey] = useState(null);
  const [days, setDays] = useState(90);
  const [reason, setReason] = useState('');
  const create = async () => { const made = await action.run(() => esgSend('POST', `${METERS}/devices/${d.id}/keys`, { days: Number(days) })); if (made) { setKey(made.key); onDone(); } };
  const revoke = async (id) => { if (await action.run(() => esgSend('POST', `${METERS}/keys/${id}/revoke`, { reason }), M('keys.revoked'))) { setKey(null); setReason(''); onDone(); } };
  const usable = d.keys.filter((k) => k.usable);
  return (
    <EvidenceSection title={M('keys.title')} data-keys>
      <p className="text-ui text-fg-secondary">{M('keys.note')}</p>
      {key && <div role="status" className="space-y-2 border-l-2 border-status-warning pl-3"><p className="text-ui font-semibold text-fg-primary">{M('keys.once')}</p><p data-new-key className="select-all break-all font-mono text-ui text-fg-primary">{key}</p><Button size="sm" onClick={() => setKey(null)}>{M('keys.hide')}</Button></div>}
      {d.keys.length === 0 ? <p className="text-ui text-fg-secondary">{M('keys.none')}</p> : (
        <ul className="space-y-2 text-ui">{d.keys.map((k) => <li key={k.id} className="flex flex-wrap items-center justify-between gap-3"><span><span className="font-mono">…{k.last4}</span>, {k.revoked_at ? M('keys.revokedAt', { at: when(k.revoked_at, zone, 'full') }) : k.usable ? M('devices.keyEnds', { at: when(k.expires_at, zone, 'full') }) : M('keys.ended')}</span>
          {can.admin && k.usable && <Button size="sm" variant="destructive" disabled={action.busy || reason.trim().length < 3} onClick={() => revoke(k.id)}>{M('keys.revoke')}</Button>}</li>)}</ul>)}
      {can.admin && usable.length > 0 && <Input label={M('keys.reason')} value={reason} onChange={(e) => setReason(e.target.value)} maxLength={2000} />}
      {can.admin && d.state === 'IN_SERVICE' && d.simulated && <div className="flex flex-wrap items-end gap-3"><div className="w-32"><Input type="number" min={1} max={365} label={M('keys.days')} value={days} onChange={(e) => setDays(e.target.value)} /></div><Button disabled={action.busy} onClick={create}>{M('keys.create')}</Button></div>}
      {!can.admin && <p className="text-caption text-fg-secondary">{M('keys.admin')}</p>}
      <Notice error={action.error} message={action.message} />
    </EvidenceSection>
  );
}

export function History({ events, M, t, when, zone, code }) {
  return (
    <EvidenceSection title={M('history.title')} data-history>
      {events.length === 0 ? <p className="text-ui text-fg-secondary">{M('history.none')}</p> : (
        <ol className="space-y-2 text-ui">{events.map((e) => (
          <li key={e.id} data-event={e.action}><span className="text-fg-primary">{code('subject', e.subject)}: {code('did', e.action)}</span> <span className="text-caption text-fg-muted">{personName(e.person, t)}, {when(e.at, zone, 'full')}</span>
            {e.reason && <span className="block text-fg-secondary">{e.reason}</span>}</li>))}</ol>)}
    </EvidenceSection>
  );
}
