'use client';

// The report builder: a version freezes what is known on that day, with everything unresolved first, and can be read,
// printed and downloaded. It is a preparation and never a filing.
import { useState } from 'react';
import { CapabilityStatus } from '../../../../components/ui/CapabilityStatus';
import { esgSend } from '../../../../lib/esgApi';
import { formatMoment, tonnes } from '../../../../lib/format';
import { Button, Input, Loading, Notice, Panel, Select, Table, formatQuantity, personName, useAction, useEsgData } from '../ui';
import { API, useComplianceTexts } from './texts';
import { Check, ClassChip, Versions, useVersions } from './parts';

export function PackagesView({ overview, me, can, period }) {
  const { C, own } = useComplianceTexts();
  const list = useVersions('PACKAGE');
  const action = useAction();
  const [opened, setOpened] = useState(null);
  const [framework, setFramework] = useState('');
  const d = overview.data;
  if (opened) return <PackageDocument id={opened} overview={d} onClose={() => setOpened(null)} />;
  const open = d?.frameworks.filter((f) => !['ENDED', 'NOT_YET', 'DATE_MISSING'].includes(f.timing.state)) || [];
  const chosen = open.find((f) => f.id === framework) || open[0];
  const save = async (e) => {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    const old = list.data?.items.find((v) => v.record_key === `${period}/${chosen.id}`);
    const made = await action.run(() => esgSend('POST', `${API}/packages`, { framework: chosen.id, period_id: period, title: f.get('title'), include_emissions: f.has('include'), base_version: old?.version || null }), C('package.saved'));
    if (made) { list.reload(); setOpened(made.id); }
  };
  return (
    <div className="space-y-8">
      <Panel title={C('package.title')} description={C('package.note')}>
        <Loading state={overview}>
          {!period ? <p className="text-ui text-fg-secondary">{C('noPeriod')}</p> : can.write && chosen && (
            <form onSubmit={save} className="space-y-4" data-package-form>
              <div className="grid gap-3 sm:grid-cols-2">
                <Select label={C('framework')} value={chosen.id} onChange={(e) => setFramework(e.target.value)} options={open.map((f) => [f.id, own(f, 'name')])} />
                <Input key={chosen.id} label={C('package.name')} name="title" required maxLength={200} defaultValue={`${own(chosen, 'name')}, ${d.period?.name || ''}`.slice(0, 200)} />
              </div>
              <Check name="include" defaultChecked label={C('package.include')} />
              <p className="text-ui text-fg-secondary">{C('package.open', { count: chosen.summary.open, of: chosen.summary.applicable })}</p>
              <Notice error={action.error} message={action.message} />
              <Button type="submit" variant="primary" loading={action.busy}>{C('package.make')}</Button>
            </form>)}
        </Loading>
      </Panel>
      <Versions kind="PACKAGE" me={me} can={can} list={list} onOpen={(v) => setOpened(v.id)} openLabel={C('package.read')} />
    </div>);
}

function PackageDocument({ id, overview, onClose }) {
  const { C, t, own, need, language } = useComplianceTexts();
  const state = useEsgData(`${API}/records/${id}`);
  const p = state.data?.content;
  const matrix = useEsgData(p ? `${API}/frameworks/${p.framework.id}?period_id=${p.period.id}` : null);
  const said = C('service', { returnObjects: true });
  const say = (text) => said[text] || text;
  const titles = Object.fromEntries((matrix.data?.requirements || []).map((r) => [r.ref, own(r, 'title')])); // the version stores the English titles
  const title = (r) => titles[r.ref] || r.title;
  const fields = overview?.fields || {};
  const heading = (key) => <h3 className="text-base font-semibold text-fg-primary">{C(key)}</h3>;
  const ref = { key: 'ref', label: C('requirement'), render: (r) => <div className="max-w-sm"><span className="text-caption text-fg-secondary">{r.ref}</span><span className="block font-medium">{title(r)}</span></div> };
  const missing = { key: 'missing', label: C('missing'), render: (r) => <div className="max-w-sm text-fg-secondary">{r.missing.map((n) => need(n, fields)).join('; ') || '—'}</div> };
  return (
    <div data-report-document="compliance">
      <Loading state={state} tall>
        {p && (
          <Panel title={state.data.title} description={C('package.version', { n: state.data.version, who: personName(state.data.created_by, t), when: formatMoment(state.data.created_at, language) })}
            actions={<div className="flex gap-2 print:hidden"><Button onClick={() => window.print()}>{C('package.print')}</Button><Button variant="ghost" onClick={onClose}>{C('package.close')}</Button></div>}>
            <div className="space-y-1 border-l-2 border-status-warning py-1 pl-4 text-ui text-fg-primary">
              <p className="font-semibold" data-package-status={p.status}>{C(`package.${p.status}`, { count: p.unresolved.length })}</p>
              <p>{C('notice')}</p>
              {p.demonstration && <p className="font-semibold">{say(p.demonstration)}</p>}
            </div>
            <p className="text-ui text-fg-secondary">{p.organization.name}. {p.period.name} ({p.period.start_date} – {p.period.end_date}). {own(overview?.frameworks.find((f) => f.id === p.framework.id) || p.framework, 'name')}. {C(`timing.${p.timing.state}`)}.</p>
            {p.unresolved.length > 0 && <>{heading('package.unresolved')}
              <Table caption={C('asTable', { what: C('package.unresolved') })} rowKey="ref" rows={p.unresolved} rowProps={(r) => ({ 'data-unresolved': r.ref })} columns={[ref, { key: 'class', label: C('state.title'), render: (r) => <ClassChip value={r.class} /> }, missing, { key: 'action', label: C('worklist.next'), render: (r) => C(`action.${r.action}`) }]} /></>}
            {p.emissions.included && p.emissions.figures_kg_co2e && <>{heading('package.emissions')}
              <Table caption={C('asTable', { what: C('package.emissions') })} narrow rowKey="id" rows={Object.entries(p.emissions.figures_kg_co2e).map(([k, kg]) => ({ id: k, kg, state: p.emissions.states?.[k] }))} columns={[{ key: 'id', label: C('evidence.information'), render: (r) => need(`ledger:${r.id}`) }, { key: 'kg', label: 'tCO₂e', align: 'right', render: (r) => <span className="tabular-nums" data-figure={r.id}>{r.kg == null ? '—' : tonnes(r.kg, 1)}</span> }, { key: 'state', label: C('state.title'), render: (r) => (r.state ? C(`need.${r.state}`) : '—') }]} />
              <p className="text-ui text-fg-secondary">{C('package.scope2')}</p></>}
            {heading('package.requirements')}
            <Table caption={C('asTable', { what: C('package.requirements') })} rowKey="ref" rows={p.requirements} columns={[ref, { key: 'provision', label: C('source.section'), render: (r) => <div className="max-w-[14rem] text-fg-secondary">{r.verified ? `${r.provision}${r.page ? `, ${C('source.page', { page: r.page })}` : ''}` : C('source.unverified')}</div> },
              { key: 'class', label: C('state.title'), render: (r) => <ClassChip value={r.class} /> },
              { key: 'answer', label: C('package.answer'), render: (r) => <div className="max-w-md space-y-1">{r.answer ? <>{Object.entries(r.answer.fields || {}).map(([k, v]) => <p key={k} className="whitespace-pre-wrap">{v}</p>)}{r.answer.justification && <p>{r.answer.justification}</p>}</> : '—'}</div> }]} />
            {p.supplier_data?.lines.length > 0 && <>{heading('package.suppliers')}<p className="text-ui text-fg-secondary">{C('package.suppliersNote')}</p>
              <Table caption={C('asTable', { what: C('package.suppliers') })} rowKey="n" rows={p.supplier_data.lines.map((l, n) => ({ ...l, n }))} columns={[{ key: 'product', label: C('form.product'), render: (l) => l.product || l.item }, { key: 'amount', label: C('form.amount'), align: 'right', render: (l) => (l.amount == null ? '—' : `${formatQuantity(l.amount)} ${l.unit || ''}`) },
                { key: 'emissions_kg', label: C('form.emissions_kg'), align: 'right', render: (l) => (l.emissions_kg == null ? '—' : formatQuantity(l.emissions_kg)) }, { key: 'verification', label: C('form.verification'), render: (l) => C(`option.${l.verification}`) }]} /></>}
            {p.supplier_data?.withheld_as_confidential > 0 && <p className="text-ui text-fg-secondary">{C('package.withheld', { count: p.supplier_data.withheld_as_confidential })}</p>}
            {heading('package.sources')}
            <ul className="space-y-2 text-ui text-fg-secondary">{p.sources.map((s) => <li key={s.id}><span className="text-fg-primary">{s.title}</span>, {s.publisher}, {s.identifier}. {C('source.retrieved')}: {s.retrieved || '—'}. {C(`read.${s.read}`)}.{s.sha256 && <span className="block break-all font-mono text-caption">SHA-256 {s.sha256}</span>}</li>)}</ul>
            {heading('package.limits')}
            <ul className="list-disc space-y-1 pl-5 text-ui text-fg-secondary">{p.limitations.map((x) => <li key={x}>{say(x)}</li>)}</ul>
            <p className="break-all font-mono text-caption text-fg-secondary">SHA-256 {state.data.content_sha256}</p>
          </Panel>)}
      </Loading>
      <CapabilityStatus id="compliance_preparation" className="mt-4 print:hidden" />
    </div>);
}
