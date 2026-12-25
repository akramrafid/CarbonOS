'use client';

// How the figures are made, how well the methods did in their tests, and what nobody knows yet.
import { formatDates } from '../../../../lib/format';
import { Panel, Table } from '../ui';
import { StateChip } from './parts';
import { twoPlaces, useObservatoryTexts } from './texts';

const signed = (v) => `${v < 0 ? '−' : '+'}${Math.abs(v).toFixed(1)}`;
const Points = ({ items }) => <ul className="max-w-prose list-disc space-y-1.5 pl-5 text-ui text-fg-secondary">{items.map((x) => <li key={x}>{x}</li>)}</ul>;

export default function MethodsView({ overview }) {
  const { G, list, language } = useObservatoryTexts();
  const { methods: m, sources } = overview;
  const agreement = Object.entries(m.land_cover.agreement).map(([id, [value, low, high]]) => ({ id, value, low, high }));
  const pct = (v) => Math.round(v * 1000) / 10;
  return (
    <div className="space-y-8" data-methods>
      <Panel title={G('methods.limits')}><Points items={list('methods.limitsList')} /></Panel>
      <Panel title={G('methods.figures')}><Points items={list('methods.figuresList', { share: Math.round(m.analysis.min_valid_share * 100) })} /></Panel>
      <Panel title={G('methods.changeTest')} description={G('methods.changeTestNote', { pairs: m.change_test.pairs })}>
        <Points items={list('methods.changeTestList', { median: m.change_test.marked_median_pct, calm: m.change_test.highest_without_warning_pct, warned: m.change_test.highest_with_warning_pct, found: m.change_test.planted_30m_and_more.found, planted: m.change_test.planted_30m_and_more.planted })} />
      </Panel>
      <Panel title={G('methods.landCover')} description={G('methods.landCoverNote')}>
        <figure className="max-w-2xl space-y-3" data-agreement>
          {agreement.map((a) => (
            <div key={a.id} className="space-y-1">
              <div className="flex justify-between gap-4 text-ui"><span className="text-fg-primary">{G(`methods.${a.id}`)}</span><span className="tabular-nums text-fg-primary"><strong>{pct(a.value)} %</strong> <span className="text-fg-secondary">({pct(a.low)} – {pct(a.high)})</span></span></div>
              <div aria-hidden="true" className="relative h-3 rounded-sm bg-bg-muted">
                <span className={`absolute inset-y-0 left-0 rounded-sm ${a.id === 'worldcover_2021' ? 'bg-accent' : 'bg-fg-muted/50'}`} style={{ width: `${a.value * 100}%` }} />
                <span className="absolute top-1/2 h-px bg-fg-primary" style={{ left: `${a.low * 100}%`, width: `${(a.high - a.low) * 100}%` }} />
              </div>
            </div>))}
          <figcaption className="text-caption text-fg-muted">{G('methods.agreement')}, {G('methods.range')}. {G('methods.oneTile')}</figcaption>
        </figure>
      </Panel>
      <Panel title={G('methods.biomass')} description={G('methods.biomassNote', { trees: m.biomass.trees_tested })}>
        <Table caption={G('table', { name: G('methods.biomass') })} rows={Object.entries(m.equations).map(([id, q]) => ({ id, ...q }))} columns={[
          { key: 'name', label: G('methods.equation') },
          { key: 'bias', label: G('methods.bias'), align: 'right', render: (q) => <span className="tabular-nums">{signed(q.test.bias_pct)} % ({signed(q.test.bias_pct_low)} … {signed(q.test.bias_pct_high)})</span> },
          { key: 'rmse', label: G('methods.scatter'), align: 'right', render: (q) => <span className="tabular-nums">{G('methods.kg', { kg: q.test.rmse_kg })}</span> }]} />
      </Panel>
      <Panel title={G('methods.matching')} description={G('methods.matchingNote', { trials: m.matching.trials, alarm: pct(m.matching.false_alarm.clustered[0]), found: pct(m.matching.planted_trend_found) })}><p className="text-ui text-fg-secondary">{G('controls.additional')}</p></Panel>
      <Panel title={G('methods.register')} description={G('methods.registerNote', { date: formatDates(m.checked_on, m.checked_on, language) })}>
        <Table caption={G('table', { name: G('methods.register') })} rows={Object.entries(m.methodologies).map(([id, x]) => ({ id, ...x }))} rowProps={(x) => ({ 'data-methodology': x.id })} columns={[
          { key: 'name', label: G('methods.name'), render: (x) => <><span className="font-medium">{x.name}</span><span className="block text-caption text-fg-muted">{x.publisher}, {x.version}</span></> },
          { key: 'status', label: G('scene.state'), render: (x) => <StateChip value={x.status} group="methods.status" /> },
          { key: 'land', label: G('methods.use'), render: (x) => x.land.map((l) => G(`ecosystem.${l}`)).join(', ') }]} />
      </Panel>
      <Panel title={G('methods.sources')}>
        <Table caption={G('table', { name: G('methods.sources') })} rows={Object.entries(sources).map(([id, s]) => ({ id, ...s }))} columns={[
          { key: 'name', label: G('scene.satellite'), render: (s) => <><span className="font-medium">{s.name}</span><span className="block text-caption text-fg-muted">{s.provider}{s.since && `, ${G('methods.since', { year: s.since.slice(0, 4) })}`}</span></> },
          { key: 'operator', label: G('methods.operator'), render: (s) => s.catalogue_operator || s.archive },
          { key: 'licence', label: G('scene.licence'), render: (s) => (s.licence_url ? <a className="text-accent underline underline-offset-2" href={s.licence_url} target="_blank" rel="noreferrer">{s.licence}</a> : s.licence) }]} />
        <details className="text-ui"><summary className="cursor-pointer py-2 font-medium text-fg-primary">{G('methods.formulas')}</summary>
          <ul className="space-y-1 text-fg-secondary">{Object.entries(overview.legends).filter(([, l]) => l.formula).map(([id, l]) => <li key={id}><strong className="text-fg-primary">{G(`layer.${id}`)}</strong>: {l.formula}. {l.source}. {twoPlaces(l.stops[0].value)} – {twoPlaces(l.stops.at(-1).value)}</li>)}</ul></details>
      </Panel>
    </div>);
}
