'use client';

// Forms of the register. The service checks everything again; a proposal counts only after a second person decided.
import { useState } from 'react';
import { esgSend } from '../../../../lib/esgApi';
import { Button, Field, Input, Notice, Select, formValues, useAction, useEsgData } from '../ui';
import { instantIn, localDay, rateUnit, shownUnit } from './monitoringModel';
import { METERS, useMonitoringTexts } from './texts';

const grid = 'grid gap-4 sm:grid-cols-2 lg:grid-cols-3';
const NUMBER = '-?[0-9]{1,12}([.][0-9]{1,6})?';

/** One form: fields, a primary button, cancel, and the answer. `make` turns the fields into the request; what it returns is kept. */
function Form({ name, make, submit, onDone, onCancel, children }) {
  const { M } = useMonitoringTexts();
  const action = useAction();
  const send = async (e) => { e.preventDefault(); const form = e.currentTarget; const done = await action.run(() => make(formValues(form), form)); if (done) onDone(done); };
  return (
    <form onSubmit={send} className="space-y-4 border-l-2 border-accent pl-4" data-form={name}>
      {children}
      <Notice error={action.error} />
      <div className="flex flex-wrap gap-3"><Button type="submit" variant="primary" loading={action.busy}>{submit}</Button>{onCancel && <Button onClick={onCancel}>{M('form.cancel')}</Button>}</div>
    </form>
  );
}

export const Area = ({ label, hint, name, ...rest }) => (
  <Field label={label} hint={hint}>{(props) => <textarea {...props} name={name} required rows={2} minLength={3} maxLength={2000} className="w-full rounded-control border border-border-strong bg-bg-surface px-3 py-2 text-ui text-fg-primary" {...rest} />}</Field>);

const originsFor = (isDemo, M) => [...(isDemo ? [['SIMULATED', M('origin.SIMULATED')]] : []), ['PHYSICAL', M('origin.PHYSICAL')]];

export function DeviceForm({ facility, devices, isDemo, onDone, onCancel }) {
  const { M } = useMonitoringTexts();
  const [role, setRole] = useState('METER');
  const [origin, setOrigin] = useState(isDemo ? 'SIMULATED' : 'PHYSICAL');
  const gateways = devices.filter((d) => d.role === 'GATEWAY' && d.origin === origin && d.state !== 'REMOVED');
  return (
    <Form name="device" submit={M('form.registerDevice')} onDone={onDone} onCancel={onCancel} make={(v) => esgSend('POST', `${METERS}/devices`, { ...v, facility_id: facility.id, role, origin })}>
      <div className={grid}>
        <Select label={M('form.role')} value={role} onChange={(e) => setRole(e.target.value)} options={['METER', 'GATEWAY'].map((r) => [r, M(`role.${r}`)])} />
        <Select label={M('form.origin')} hint={M('form.originHint')} value={origin} onChange={(e) => setOrigin(e.target.value)} options={originsFor(isDemo, M)} />
        {role === 'METER' && <Select name="gateway_id" label={M('form.gateway')} options={[['', M('form.noGateway')], ...gateways.map((g) => [g.id, g.name])]} />}
        <Input name="name" label={M('form.name')} required maxLength={120} />
        <Input name="maker" label={M('form.maker')} required maxLength={120} />
        <Input name="model" label={M('form.model')} required maxLength={120} />
        <Input name="serial" label={M('form.serial')} required maxLength={120} />
        <Input name="firmware" label={M('form.firmware')} maxLength={60} />
      </div>
    </Form>
  );
}

export function PointForm({ facility, isDemo, onDone, onCancel }) {
  const { M } = useMonitoringTexts();
  const kinds = useEsgData(`${METERS}/kinds`).data || {};
  const [kind, setKind] = useState('electricity_energy');
  return (
    <Form name="point" submit={M('form.registerPoint')} onDone={onDone} onCancel={onCancel} make={(v) => esgSend('POST', `${METERS}/points`, { ...v, facility_id: facility.id })}>
      <div className={grid}>
        <Input name="code" label={M('form.code')} hint={M('form.codeHint')} required pattern="[A-Za-z0-9._\-]{1,60}" />
        <Input name="name" label={M('form.pointName')} required maxLength={200} />
        <Select name="origin" label={M('form.origin')} hint={M('form.originHint')} options={originsFor(isDemo, M)} />
        <Select name="kind" label={M('form.kind')} value={kind} onChange={(e) => setKind(e.target.value)} options={Object.keys(kinds).length ? Object.keys(kinds).map((k) => [k, M(`kind.${k}`)]) : [[kind, M(`kind.${kind}`)]]} />
        <Select key={kind} name="unit" label={M('form.unit')} hint={M('form.unitHint')} options={(kinds[kind]?.units || []).map((u) => [u, shownUnit(u)])} />
      </div>
    </Form>
  );
}

/** What is known about a measuring point from a day on. Empty means "not known": the rule that needs it is not applied. */
export function SettingForm({ point, points, devices, zone, now, last, onDone, onCancel }) {
  const { M } = useMonitoringTexts();
  const old = last?.content || {};
  const rate = rateUnit(point.nature, point.base);
  const meters = devices.filter((d) => d.role === 'METER' && d.origin === point.origin && d.state !== 'REMOVED');
  const above = points.filter((p) => p.id !== point.id && p.kind === point.kind && p.origin === point.origin);
  const fields = point.nature === 'COUNTER' ? ['ratio', 'transformer_pct', 'digits', 'most'] : point.nature === 'MOMENTARY' ? ['ratio', 'least', 'most', 'step', 'stuck_min'] : [];
  const limits = point.nature === 'STATE' ? [] : ['high', 'low', 'idle'];
  const units = { transformer_pct: '%', most: rate, least: rate, step: `${rate}/min`, stuck_min: 'min', high: rate, low: rate, idle: rate };
  const before = (k) => (k === 'stuck_min' ? old.stuck_after_s && old.stuck_after_s / 60 : old[k]) ?? '';
  const number = (k) => <Input key={k} name={k} label={`${M(`content.${k}`)}${units[k] ? ` (${units[k]})` : ''}`} hint={M(`contentHint.${k}`)} defaultValue={before(k)} inputMode="decimal" pattern={k === 'digits' || k === 'stuck_min' ? '[0-9]{1,5}' : NUMBER} />;
  const make = (v, form) => {
    const text = Object.fromEntries([...fields, ...limits].filter((k) => v[k] !== undefined && !['digits', 'stuck_min'].includes(k)).map((k) => [k, v[k]]));
    const content = { ...text, every_s: Math.round(Number(v.every_min) * 60), unusual: Boolean(v.unusual), days_off: new FormData(form).getAll('days_off').map(Number), holidays: old.holidays || [],
      ...(v.digits ? { digits: Number(v.digits) } : {}), ...(v.stuck_min ? { stuck_after_s: Number(v.stuck_min) * 60 } : {}), ...(v.opens ? { opens: Number(v.opens) } : {}), ...(v.closes ? { closes: Number(v.closes) } : {}), ...(v.meter_ref ? { meter_ref: v.meter_ref } : {}) };
    return esgSend('POST', `${METERS}/points/${point.id}/settings`, { valid_from: instantIn(zone, v.valid_from), device_id: v.device_id, parent_id: v.parent_id || null, content, reason: v.reason });
  };
  return (
    <Form name="setting" submit={M('form.propose')} onDone={onDone} onCancel={onCancel} make={make}>
      <p className="max-w-prose text-ui text-fg-secondary">{M('form.settingNote')}</p>
      <div className={grid}>
        <Input type="datetime-local" name="valid_from" label={M('form.validFrom')} hint={M('clocks', { zone })} required defaultValue={`${localDay(now, zone)}T00:00`} />
        <Select name="device_id" label={M('setup.device')} defaultValue={last?.device_id} options={meters.map((d) => [d.id, d.name])} required />
        <Select name="parent_id" label={M('setup.above')} defaultValue={last?.parent_id || ''} options={[['', M('setup.supply')], ...above.map((p) => [p.id, p.name])]} />
        <Input name="every_min" label={M('form.every')} required defaultValue={(old.every_s || 900) / 60} inputMode="decimal" pattern="[0-9]{1,4}([.][0-9]{1,2})?" />
        {fields.map(number)}
        <Input name="meter_ref" label={M('content.meter_ref')} hint={M('contentHint.meter_ref')} defaultValue={old.meter_ref || ''} maxLength={100} />
      </div>
      {limits.length > 0 && (
        <fieldset className="space-y-4 border-t border-border-subtle pt-4">
          <legend className="text-ui font-semibold text-fg-primary">{M('form.limits')}</legend>
          <div className={grid}>{limits.map(number)}
            <Input name="opens" label={M('content.opens')} type="number" min={0} max={23} defaultValue={old.opens ?? ''} /><Input name="closes" label={M('content.closes')} type="number" min={1} max={24} defaultValue={old.closes ?? ''} /></div>
          <div className="flex flex-wrap gap-x-5 gap-y-1 text-ui text-fg-primary" role="group" aria-label={M('content.days_off')}><span className="text-fg-secondary">{M('content.days_off')}:</span>
            {[5, 6, 0, 1, 2, 3, 4].map((d) => <label key={d} className="inline-flex min-h-[44px] items-center gap-2 sm:min-h-[24px]"><input type="checkbox" name="days_off" value={d} defaultChecked={(old.days_off || []).includes(d)} className="h-4 w-4" />{M(`weekday.${d}`)}</label>)}</div>
          <label className="flex items-start gap-2 text-ui text-fg-primary"><input type="checkbox" name="unusual" value="1" defaultChecked={Boolean(old.unusual)} className="mt-1 h-4 w-4" /><span>{M('content.unusual')}<span className="block max-w-prose text-caption text-fg-secondary">{M('contentHint.unusual')}</span></span></label>
        </fieldset>)}
      <Area name="reason" label={M('setup.reason')} />
    </Form>
  );
}

export function CalibrationForm({ device, onDone, onCancel }) {
  const { M } = useMonitoringTexts();
  const documents = useEsgData('/api/esg/evidence-documents?limit=100').data?.items || [];
  return (
    <Form name="calibration" submit={M('form.propose')} onDone={onDone} onCancel={onCancel} make={(v) => esgSend('POST', `${METERS}/devices/${device.id}/calibrations`, v)}>
      <p className="text-ui text-fg-secondary">{M('form.calibrationNote')}</p>
      <div className="grid gap-4 sm:grid-cols-2">
        <Input type="date" name="calibrated_on" label={M('calibration.on')} required /><Input type="date" name="valid_until" label={M('calibration.until')} required />
        <Input name="laboratory" label={M('calibration.laboratory')} required maxLength={200} /><Input name="certificate_no" label={M('calibration.number')} required maxLength={100} />
        <Input name="uncertainty_pct" label={M('calibration.uncertainty')} hint={M('calibration.uncertaintyHint')} pattern={NUMBER} inputMode="decimal" />
        <Select name="evidence_id" label={M('calibration.document')} required options={[['', M('form.choose')], ...documents.map((d) => [d.id, d.title || d.original_filename || d.id])]} />
      </div>
    </Form>
  );
}
