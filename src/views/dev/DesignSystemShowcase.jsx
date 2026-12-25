'use client';

// Development reference (/dev/design-system, 404 in production): every canonical component once, with example values.
import { useState } from 'react';
import { PageHeader } from '@/components/ui/PageHeader';
import { Button } from '@/components/ui/Button';
import { StatusChip } from '@/components/ui/StatusChip';
import { MetricTrend, MetricValue } from '@/components/ui/Metric';
import { DataTable } from '@/components/ui/DataTable';
import { Combobox, DateRangePicker, Input } from '@/components/ui/Fields';
import { FilterBar } from '@/components/ui/FilterBar';
import { StepFlow } from '@/components/ui/StepFlow';
import { Tabs } from '@/components/ui/Tabs';
import { ThemeToggle } from '@/components/ui/ThemeToggle';
import { Dialog } from '@/components/ui/Dialog';
import { EvidenceDrawer, EvidenceSection, Fact, FactList } from '@/components/ui/EvidenceDrawer';
import { EmptyState, ErrorState, LoadingState, OfflineState, PermissionState } from '@/components/ui/States';
import { ScopeChart } from '@/components/ui/charts/ScopeChart';
import { RangeChart } from '@/components/ui/charts/RangeChart';
import { ProgressSegments } from '@/components/ui/charts/ProgressSegments';

const SCOPES = [{ id: 'scope1', label: 'Scope 1' }, { id: 'scope2', label: 'Scope 2' }, { id: 'scope3', label: 'Scope 3' }];
const NOTE = 'Example values for development. Not the figures of any organisation.';
const number = (v) => v.toLocaleString('en-US');

function Block({ title, children }) {
  return <section aria-label={title} className="space-y-4 border-t border-border-subtle pt-6"><h2 className="text-h3 font-bold">{title}</h2>{children}</section>;
}

export default function DesignSystemShowcase() {
  const [open, setOpen] = useState(null);
  const [tab, setTab] = useState('a');
  const [range, setRange] = useState({ start: '2025-07-01', end: '2026-06-30' });
  return (
    <div className="space-y-8 pb-20">
      <PageHeader title="Design system" description={NOTE} actions={<ThemeToggle />} />
      <Block title="Type and colour">
        <p className="font-display text-display font-bold">Display</p><p className="font-display text-h1 font-bold">Heading 1</p><p className="text-h2 font-bold">Heading 2</p><p className="text-h3 font-bold">Heading 3</p>
        <p className="text-body">Body text. বাংলা লেখা একই মাপে পড়া যায়।</p><p className="text-ui">Interface text</p><p className="text-caption text-fg-muted">Caption</p>
        <div className="flex flex-wrap gap-2">{['bg-bg-canvas', 'bg-bg-surface', 'bg-bg-elevated', 'bg-bg-muted', 'bg-accent', 'bg-scope-1', 'bg-scope-2', 'bg-scope-3'].map((c) => <span key={c} className={`flex h-14 w-32 items-end rounded-control border border-border-subtle p-1 text-caption ${c}`}><span className="bg-bg-surface px-1 text-fg-primary">{c}</span></span>)}</div>
      </Block>
      <Block title="Buttons and states">
        <div className="flex flex-wrap gap-3"><Button variant="primary">Primary</Button><Button>Secondary</Button><Button variant="ghost">Ghost</Button><Button variant="destructive">Destructive</Button><Button variant="link">Link</Button><Button loading>Loading</Button><Button disabled>Disabled</Button></div>
        <div className="flex flex-wrap gap-5">{['success', 'waiting', 'danger', 'info', 'neutral'].map((tone) => <StatusChip key={tone} tone={tone}>{tone}</StatusChip>)}</div>
        <Tabs label="Example" activeTab={tab} onChange={setTab} tabs={[{ id: 'a', label: 'First' }, { id: 'b', label: 'Second' }]} />
      </Block>
      <Block title="Figures">
        <div className="grid gap-6 sm:grid-cols-3"><MetricValue label="Hero" size="hero" value="1,234.5" unit="tCO₂e" /><MetricValue label="Lead" size="lead" value="310" unit="MWh" /><MetricValue label="Missing" value={null} missing="Not calculated" /></div>
        <MetricTrend label="Previous period" value="1,200.0" unit="tCO₂e" note="No change is stated." />
      </Block>
      <Block title="Fields">
        <FilterBar label="Example filters" end={<Button>Action</Button>}><Combobox label="Choice" options={[['a', 'First'], ['b', 'Second']]} /><Input label="Text" hint="A hint" /><Input label="With an error" error="Enter a number" /></FilterBar>
        <div className="max-w-md"><DateRangePicker startLabel="From" endLabel="To" {...range} onChange={setRange} /></div>
      </Block>
      <Block title="Table"><DataTable caption="Example table" rows={[{ id: 1, name: 'Electricity', amount: '10,000 kWh' }, { id: 2, name: 'Gas', amount: null }]} columns={[{ key: 'name', label: 'Source' }, { key: 'amount', label: 'Quantity', align: 'right' }]} /></Block>
      <Block title="Charts">
        <ScopeChart title="By period" unit="tCO₂e" rowLabel="Period" barLabel="Bar" totalLabel="Total" scopes={SCOPES} format={number} none="no record" synthetic={NOTE}
          rows={[{ id: 'a', label: 'Year 2', values: { scope1: 300, scope2: 420, scope3: null }, total: null }, { id: 'b', label: 'Year 1', values: { scope1: 280, scope2: 400, scope3: 90 }, total: 770 }]} />
        <RangeChart title="Uncertainty" unit="tCO₂e" format={number} source={NOTE} rows={[{ id: 'a', label: 'Known', value: 300, low: 270, high: 330, text: '±10 %', fill: 'bg-scope-1' }, { id: 'b', label: 'Unknown', value: 420, low: null, high: null, unknown: true, text: 'Not known', fill: 'bg-scope-2' }]} />
        <ProgressSegments title="Records" unit="records" source={NOTE} none="not known" segments={[{ id: 'a', label: 'Approved', count: 8, tone: 'success' }, { id: 'b', label: 'Waiting', count: 2, tone: 'waiting' }]} />
      </Block>
      <Block title="Step flow"><StepFlow columns label="Example steps" steps={[{ id: 1, title: 'Review', state: 'done' }, { id: 2, title: 'Calculate', state: 'current', detail: 'Somebody has to run it.' }, { id: 3, title: 'Lock', state: 'todo' }, { id: 4, title: 'Report', state: 'blocked' }]} /></Block>
      <Block title="View states"><div className="grid gap-6 sm:grid-cols-2"><LoadingState rows={2} /><EmptyState title="Nothing here">No records yet.</EmptyState><ErrorState message="Example message" onRetry={() => {}} /><OfflineState onRetry={() => {}} /><PermissionState title="Not for this role">Ask an administrator.</PermissionState></div></Block>
      <Block title="Dialog and evidence drawer"><div className="flex gap-3"><Button onClick={() => setOpen('dialog')}>Open dialog</Button><Button onClick={() => setOpen('drawer')}>Open drawer</Button></div></Block>
      {open === 'dialog' && <Dialog title="Example dialog" onClose={() => setOpen(null)} footer={<Button onClick={() => setOpen(null)}>Close</Button>}>Text of the dialog.</Dialog>}
      {open === 'drawer' && <EvidenceDrawer title="Example evidence" onClose={() => setOpen(null)}><EvidenceSection title="Facts"><FactList><Fact label="Source">Example bill</Fact><Fact label="Missing" /></FactList></EvidenceSection></EvidenceDrawer>}
    </div>
  );
}
