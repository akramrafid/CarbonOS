'use client';

// Saved versions: they never change. A new assumption makes the next version, a second person looks at it, and two versions
// can be laid side by side. The document for reading and printing shows a stored version, never the page's present state.
import { useState } from 'react';
import { StatusChip } from '../../../../components/ui/StatusChip';
import { esgGet, esgSaveDownload, esgSend } from '../../../../lib/esgApi';
import { formatMoment } from '../../../../lib/format';
import { Button, Input, Loading, Notice, Panel, Select, Table, personName, useAction, useEsgData } from '../ui';
import { API, changes, percent, tonnes } from './studioModel';
import PlanDocument from './PlanDocument';
import { useStudioTexts } from './texts';

const CHECKED = { ASSUMPTIONS_CHECKED: 'success', RETURNED: 'waiting' };

export default function VersionsView({ inputs, setInputs, plan, texts, me, can, opened, setOpened, library }) {
  const { S, t, language, cash, name } = useStudioTexts(texts);
  const list = useEsgData(`${API}/scenarios?limit=50`);
  const action = useAction();
  const [pair, setPair] = useState(['', '']);
  const [reading, setReading] = useState(null);
  const [reviewing, setReviewing] = useState(null);
  const items = list.data?.items || [];
  const ready = plan.fresh && plan.result?.status === 'OPTIMAL';
  const label = (v) => `${v.name}, ${S('versions.version', { n: v.version })}`;

  const save = async (e, next) => {
    e.preventDefault();
    const form = e.currentTarget;
    const data = new FormData(form);
    const made = await action.run(() => esgSend('POST', `${API}/scenarios`, {
      name: data.get('name'), note: data.get('note') || null, plan: inputs, result_sha256: plan.result.result_sha256, ...(next ? { plan_key: opened.plan_key, base_version: opened.version } : {}),
    }), (v) => S('versions.saved', { n: v.version }));
    if (made) { setOpened(made); form.reset(); list.reload(); }
  };
  const openVersion = async (v) => {
    const full = await action.run(() => esgGet(`${API}/scenarios/${v.id}`));
    if (full) { setInputs(full.inputs); setOpened({ ...v, note: null }); }
  };
  const check = (v) => action.run(async () => {
    const r = await esgGet(`${API}/scenarios/${v.id}/verify`);
    if (!r.reproduced || !r.content_intact) throw Object.assign(new Error(S('versions.notVerified')), { fromService: true, status: 409 });
  }, S('versions.verified'));
  const review = async (e) => {
    e.preventDefault();
    const data = Object.fromEntries(new FormData(e.currentTarget));
    if (await action.run(() => esgSend('POST', `${API}/scenarios/${reviewing.id}/review`, data), S('versions.done'))) { setReviewing(null); list.reload(); }
  };

  if (reading) return <PlanDocument id={reading} library={library} units={texts.units} onClose={() => setReading(null)} />;
  const [a, b] = pair.map((id) => items.find((v) => v.id === id));
  const compare = a && b && [
    ['budget', (v) => (v.budget === null ? S('limits.noBudget') : cash(v.budget, true))], ['objective', (v) => S(`limits.${v.objective}`)], ['evidence', (v) => S(`versions.${v.evidence_status}`)],
    ['measures', (v) => v.summary.measures.length], ['capex', (v) => cash(v.summary.capex, true)], ['avoided', (v) => `${tonnes(v.summary.avoided_kg)} tCO₂e`], ['change', (v) => percent(v.summary.target_year.change_on_base_pct)], ['npv', (v) => cash(v.summary.npv)],
  ].map(([id, show]) => ({ id, label: { measures: S('measures.title'), capex: S('hero.capex'), avoided: S('hero.avoided', { years: inputs.years }), change: S('hero.change', { year: a.summary.target_year.year }), npv: S('hero.npv') }[id] || S(`versions.${id}`), first: show(a), second: show(b) }));
  const differ = compare && changes(a.summary.measures, b.summary.measures);

  return (
    <div className="space-y-8">
      <Notice error={action.error} message={action.message} />
      <Panel title={S('versions.title')} description={S('versions.note')}>
        {opened && <p className="text-ui text-fg-secondary" data-opened={opened.version}>{S('versions.opened', { name: opened.name, n: opened.version, next: opened.version + 1 })}</p>}
        {!can.write ? <p className="text-ui text-fg-secondary">{S('versions.readOnly')}</p> : (
          <form key={opened?.id || 'new'} onSubmit={(e) => save(e, Boolean(opened) && e.nativeEvent.submitter?.value === 'next')} className="grid items-end gap-3 sm:grid-cols-2">
            <Input label={S('versions.name')} name="name" required maxLength={120} defaultValue={opened?.name || ''} />
            <Input label={S('versions.comment')} name="note" maxLength={2000} />
            <div className="flex flex-wrap items-center gap-3 sm:col-span-2">
              {opened && <Button type="submit" value="next" variant="primary" disabled={!ready} loading={action.busy}>{S('versions.saveNext', { n: opened.version + 1 })}</Button>}
              <Button type="submit" value="new" variant={opened ? 'secondary' : 'primary'} disabled={!ready} loading={action.busy}>{S('versions.save')}</Button>
              {!ready && <span className="text-caption text-fg-secondary">{S(plan.fresh ? 'versions.nothingToSave' : 'versions.staleSave')}</span>}
            </div>
          </form>)}
      </Panel>
      <Loading state={list} empty={S('versions.none')}>
        <Panel title={S('versions.list')}>
          <Table caption={S('asTable', { what: S('versions.list') })} rows={items} rowProps={(v) => ({ 'data-version': v.version })} columns={[
            { key: 'name', label: S('portfolio.plan'), render: (v) => <><span className="font-medium">{label(v)}</span><span className="block text-caption text-fg-muted">{S('versions.by', { who: personName(v.created_by, t), when: formatMoment(v.created_at, language) })}{v.note ? `. ${v.note}` : ''}</span></> },
            { key: 'capex', label: S('hero.capex'), align: 'right', render: (v) => <span className="tabular-nums">{cash(v.summary.capex, true)}</span> },
            { key: 'avoided', label: 'tCO₂e', align: 'right', render: (v) => <span className="tabular-nums">{tonnes(v.summary.avoided_kg)}</span> },
            { key: 'review', label: S('versions.review'), render: (v) => (v.review ? <StatusChip tone={CHECKED[v.review.decision]}>{S(`versions.reviewed.${v.review.decision}`)}</StatusChip>
              : can.review && v.created_by !== me ? <Button size="sm" onClick={() => setReviewing(v)}>{S('versions.review')}</Button> : <span className="text-fg-secondary">{S('versions.notReviewed')}</span>) },
            { key: 'do', label: S('versions.actions'), hideLabel: true, render: (v) => (
              <div className="flex max-w-[21rem] flex-wrap gap-2 max-sm:justify-end">
                <Button size="sm" onClick={() => openVersion(v)}>{S('versions.open')}</Button><Button size="sm" onClick={() => setReading(v.id)}>{S('versions.document')}</Button>
                <Button size="sm" onClick={() => check(v)}>{S('versions.verify')}</Button>
                {['json', 'csv'].map((f) => <Button key={f} size="sm" variant="ghost" onClick={() => action.run(() => esgSaveDownload(`${API}/scenarios/${v.id}/export?format=${f}`, `PLANNING-ONLY-scenario.${f}`))}>{S(`versions.${f}`)}</Button>)}
              </div>) }]} />
        </Panel>
        {reviewing && (
          <Panel title={`${S('versions.review')}: ${label(reviewing)}`} description={S('versions.reviewNote')}>
            <form onSubmit={review} className="grid gap-3 sm:max-w-lg" data-review-form>
              <Select label={S('versions.decision')} name="decision" options={['ASSUMPTIONS_CHECKED', 'RETURNED'].map((d) => [d, S(`versions.reviewed.${d}`)])} />
              <Input label={S('versions.reviewComment')} name="comment" required minLength={3} maxLength={2000} />
              <div className="flex gap-3"><Button type="submit" loading={action.busy}>{S('versions.send')}</Button><Button onClick={() => setReviewing(null)}>{S('versions.close')}</Button></div>
            </form>
          </Panel>)}
        {items.length > 1 && (
          <Panel title={S('versions.compare')}>
            <div className="grid gap-3 sm:grid-cols-2">{['first', 'second'].map((k, i) => <Select key={k} label={S(`versions.${k}`)} value={pair[i]} onChange={(e) => setPair((p) => p.map((x, j) => (j === i ? e.target.value : x)))} options={[['', S('edit.choose')], ...items.map((v) => [v.id, label(v)])]} />)}</div>
            {compare && <div data-comparison className="space-y-3">
              <Table caption={S('asTable', { what: S('versions.compare') })} rows={compare} columns={[{ key: 'label', label: S('versions.figure') }, { key: 'first', label: S('versions.first'), align: 'right' }, { key: 'second', label: S('versions.second'), align: 'right' }]} />
              {differ.removed.length > 0 && <p className="text-ui text-fg-secondary">{S('versions.onlyFirst')}: {differ.removed.map(name).join('; ')}</p>}
              {differ.added.length > 0 && <p className="text-ui text-fg-secondary">{S('versions.onlySecond')}: {differ.added.map(name).join('; ')}</p>}
            </div>}
          </Panel>)}
      </Loading>
    </div>
  );
}
