'use client';

// The description of a project: created once, changed as a new version.
import { useMemo, useState } from 'react';
import { esgSend } from '../../../../lib/esgApi';
import { Button, Input, Panel, Select, useEsgData } from '../ui';
import { CATEGORIES } from './carbonModel';
import { Area, Form, grid } from './parts';
import { CARBON, useCarbonTexts } from './texts';

const ROLES = ['OWNER', 'DEVELOPER', 'LAND_HOLDER', 'COMMUNITY', 'FUNDER', 'OPERATOR', 'OTHER'];
let numbers = 0;
const person = (p = { name: '', role: 'OWNER' }) => ({ ...p, id: numbers += 1 });

export default function ProjectForm({ project, can, facilities, onDone, onCancel }) {
  const { C, language } = useCarbonTexts();
  const before = project?.project;
  const c = before?.content || {};
  const key = useMemo(() => crypto.randomUUID(), []);
  const sites = useEsgData(can.facilityOnly ? null : '/api/esg/geo/overview').data?.sites || [];
  const [people, setPeople] = useState(() => (c.participants || [undefined]).map(person));
  const change = (id, part) => setPeople((all) => all.map((p) => (p.id === id ? { ...p, ...part } : p)));
  const send = (v) => {
    const description = { name: v.name, summary: v.summary || '', start_date: v.start_date, end_date: v.end_date || null, location: v.location || null, site_id: v.site_id || null, participants: people.map(({ name, role }) => ({ name, role })) };
    return before ? esgSend('PUT', `${CARBON}/projects/${project.id}/description`, { description, base_version: before.version })
      : esgSend('POST', `${CARBON}/projects`, { ...description, category: v.category, facility_id: v.facility_id || null, client_key: key });
  };
  return (
    <Panel title={C(before ? 'form.editTitle' : 'form.newTitle')} description={C('form.newNote')}>
      <Form name="project" submit={C(before ? 'form.save' : 'form.create')} send={send} onDone={onDone} onCancel={onCancel}>
        <div className={grid}>
          <Input name="name" label={C('form.name')} required maxLength={200} defaultValue={c.name} />
          {!before && <Select name="category" label={C('form.category')} hint={C('form.categoryNote')} options={CATEGORIES.map((x) => [x, C(`category.${x}`)])} />}
          {!before && <Select name="facility_id" label={C('form.facility')} options={[...(can.facilityOnly ? [] : [['', C('form.noFacility')]]), ...facilities.map((f) => [f.id, f.name])]} />}
          <Input type="date" name="start_date" label={C('form.start')} required defaultValue={c.start_date} />
          <Input type="date" name="end_date" label={C('form.end')} defaultValue={c.end_date || ''} />
          <Input name="location" label={C('form.location')} maxLength={300} defaultValue={c.location || ''} />
          {!can.facilityOnly && <Select name="site_id" key={sites.length} label={C('form.site')} defaultValue={c.site_id || ''} options={[['', C('form.noSite')], ...sites.map((s) => [s.site_id, (language === 'bn' && s.content.name_bn) || s.title])]} />}
        </div>
        <Area name="summary" label={C('form.summary')} rows={3} defaultValue={c.summary} />
        <fieldset className="space-y-3">
          <legend className="text-caption font-medium text-fg-secondary">{C('form.participants')}</legend>
          {people.map((p) => (
            <div key={p.id} className="grid items-end gap-3 sm:grid-cols-[minmax(0,1fr)_14rem_auto]">
              <Input label={C('form.person')} required maxLength={200} value={p.name} onChange={(e) => change(p.id, { name: e.target.value })} />
              <Select label={C('form.role')} value={p.role} onChange={(e) => change(p.id, { role: e.target.value })} options={ROLES.map((r) => [r, C(`role.${r}`)])} />
              {people.length > 1 && <Button variant="ghost" onClick={() => setPeople((all) => all.filter((x) => x.id !== p.id))}>{C('form.removePerson', { name: p.name || C('form.person') })}</Button>}
            </div>))}
          <Button size="sm" disabled={people.length >= 30} onClick={() => setPeople((all) => [...all, person()])}>{C('form.addPerson')}</Button>
        </fieldset>
      </Form>
    </Panel>);
}
