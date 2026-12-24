'use client';

// One stored version for reading and printing. It starts by saying what it is: a planning document.
import { formatMoment, tonnes as recorded } from '../../../../lib/format';
import { Button, Loading, Panel, Table, personName, useEsgData } from '../ui';
import { AssumptionTable } from './Drawers';
import { IllustrativeLabels } from './BasisPane';
import { API, about, percent, tonnes } from './studioModel';
import { describeKind, useStudioTexts } from './texts';

export default function PlanDocument({ id, library, units, onClose }) {
  const { S } = useStudioTexts();
  const state = useEsgData(`${API}/scenarios/${id}`);
  return (
    <div data-report-document="plan">
      <Loading state={state} tall>{state.data && <Pages d={state.data} library={library} units={units} onClose={onClose} />}</Loading>
      {!state.data && <Button className="mt-4 print:hidden" onClick={onClose}>{S('versions.close')}</Button>}
    </div>
  );
}

function Pages({ d, library, units, onClose }) {
  const facilities = Object.fromEntries(d.baseline.sites.map((s) => [s.id, s.name]));
  const { S: plain, language } = useStudioTexts();
  const twice = (m) => d.inputs.measures.filter((o) => o.kind === m.kind).length > 1;
  const measures = Object.fromEntries(d.inputs.measures.map((m) => [m.id, `${describeKind(library[m.kind], m.kind, language).name}${twice(m) ? `, ${facilities[m.facility_id]}` : ''}`]));
  const texts = { library, currency: d.currency, facilities, measures, units };
  const { S, t, cash, name, kind, undefinedOr } = useStudioTexts(texts);
  const { result: r, inputs } = d;
  const p = r.portfolio;
  const heading = (key) => <h3 className="text-base font-semibold text-fg-primary">{S(key)}</h3>;
  const figures = [
    ['base', `${S('base.title')} ${r.base_year.period.name}`, `${recorded(r.base_year_kg, 1)} tCO₂e`], ['change', S('hero.change', { year: p.target_year.year }), percent(p.target_year.change_on_base_pct)],
    ['capex', S('hero.capex'), cash(p.capex, true)], ['avoided', S('hero.avoided', { years: inputs.years }), `${tonnes(p.avoided_kg)} tCO₂e`], ['npv', S('hero.npv'), cash(p.npv)],
    ['irr', S('hero.irr'), undefinedOr(p.irr, (v) => `${about(v * 100)} %`)], ['payback', S('hero.payback'), undefinedOr(p.payback, (v) => S('yearsN', { count: v.toFixed(1) }))], ['tonne', S('hero.perTonne'), undefinedOr(p.cost_per_tonne, (v) => cash(v))],
  ].map(([key, label, value]) => ({ id: key, label, value }));
  return (
    <Panel title={`${plain('document.title')}: ${d.name}`} description={`${S('versions.version', { n: d.version })}. ${S('document.prepared', { who: personName(d.created_by, t), when: formatMoment(d.created_at, language) })}`}
      actions={<div className="flex gap-2 print:hidden"><Button onClick={() => window.print()}>{S('document.print')}</Button><Button variant="ghost" onClick={onClose}>{S('versions.close')}</Button></div>}>
      <div className="space-y-1 border-l-2 border-status-warning py-1 pl-4 text-ui text-fg-primary">
        <p className="font-semibold">{S('planning')}</p>
        {d.data_origin === 'FICTIONAL_DEMONSTRATION' && <p>{S('limit.FICTIONAL_DATA')}</p>}
        {d.base_year_changed && <p>{S('versions.baseChanged')}</p>}
        {d.newest_version > d.version && <p>{S('versions.newer', { n: d.newest_version })}</p>}
      </div>
      <IllustrativeLabels evidence={r.evidence} texts={texts} />
      {heading('document.figures')}
      <Table caption={S('asTable', { what: S('document.figures') })} narrow rows={figures} columns={[{ key: 'label', label: S('versions.figure') }, { key: 'value', label: S('document.value'), align: 'right', render: (f) => <span className="tabular-nums" data-document-figure={f.id}>{f.value}</span> }]} />
      {heading('portfolio.chosen')}
      <Table caption={S('asTable', { what: S('portfolio.chosen') })} rows={r.curve.in_portfolio} columns={[{ key: 'id', label: S('portfolio.measure'), render: (m) => name(m.id) }, { key: 'capex', label: S('portfolio.cost'), align: 'right', render: (m) => cash(m.capex, true) }, { key: 'kg', label: S('portfolio.inPlan'), align: 'right', render: (m) => tonnes(m.avoided_kg) }]} />
      {heading('document.years')}
      <Table caption={S('asTable', { what: S('document.years') })} narrow rowKey="year" rows={p.path} columns={[{ key: 'year', label: S('year') }, { key: 'a', label: `${S('time.scenario')} (t)`, align: 'right', render: (y) => tonnes(y.scenario_kg) }, { key: 'b', label: `${S('time.reference')} (t)`, align: 'right', render: (y) => tonnes(y.reference_kg) }]} />
      {heading('document.assumptions')}
      <AssumptionTable inputs={inputs} texts={texts} />
      {heading('portfolio.proof')}
      <p className="text-ui text-fg-secondary">{S('portfolio.proofNote')}</p>
      <Table caption={S('asTable', { what: S('portfolio.proof') })} rows={r.mv_plan} columns={[{ key: 'id', label: S('portfolio.measure'), render: (m) => name(m.id) }, ...['option', 'boundary', 'instruments', 'normalise'].map((k) => ({ key: k, label: S(`portfolio.${k}`), render: (m) => kind(m.kind).mv[k] }))]} />
      {heading('document.limits')}
      <ul className="list-disc space-y-1 pl-5 text-ui text-fg-secondary">{r.limitations.map((l) => <li key={l.code}>{S(`limit.${l.code}`)}</li>)}</ul>
      {heading('document.review')}
      <p className="text-ui text-fg-secondary">{d.review ? `${S(`versions.reviewed.${d.review.decision}`)}, ${personName(d.review.reviewed_by, t)}: ${d.review.comment}` : S('versions.notReviewed')}</p>
      <p className="break-all text-caption text-fg-muted">{S('document.fingerprint')}: <span className="font-mono">{d.result_sha256}</span></p>
    </Panel>
  );
}
