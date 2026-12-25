'use client';

import React, { useState } from 'react';
import BrandLogo from '@/components/BrandLogo';
import {
  PageHeader,
  Card,
  Button,
  Input,
  Badge,
  ThemeToggle,
  DataProvenanceBadge,
  Textarea,
  Select,
  Checkbox,
  RadioGroup,
  Switch,
  Slider,
  SearchInput,
  Alert,
  Accordion,
  ConfirmDialog,
  ErrorState,
  OfflineState,
  FilterChips,
  Pagination,
  AuditTimeline,
  EmissionsMetric,
  ScopeIndicator,
  UncertaintyIndicator,
  EvidenceStatus,
  ModelReadinessBadge,
  AssuranceBoundary,
  ConnectivityStatus,
  FreshnessIndicator,
  MethodologyReference,
  ScopeBreakdownBar,
  EmissionsTrendChart,
  MotionSurface,
  MotionDisclosure,
} from '@/components/ui';

const DEMO_TREND_SERIES = [
  { label: '2021', value: 1420, uncertaintyPct: 6.5 },
  { label: '2022', value: 1345, uncertaintyPct: 5.8 },
  { label: '2023', value: null, uncertaintyPct: null },
  { label: '2024', value: 1180, uncertaintyPct: 4.9 },
  { label: '2025', value: 1095, uncertaintyPct: 4.2 },
];

const DEMO_TIMELINE = [
  {
    id: 'ev-1',
    title: 'Utility PDF extracted (Demo)',
    timestamp: '2026-12-08T09:15:00Z',
    actor: 'OCR Extractor',
    status: 'Draft — Pending Reviewer Sign-Off',
    detail: 'Sample DESCO kWh line item extracted with deterministic SHA-256 citation.',
  },
  {
    id: 'ev-2',
    title: 'Dual-control reviewer check (Demo)',
    timestamp: '2026-12-08T10:30:00Z',
    actor: 'ESG Reviewer',
    status: 'Internal Review',
    detail: 'Emission factor verified against Bangladesh national grid reference.',
  },
];

const SWATCHES = [
  { name: 'Canvas', cls: 'bg-bg-canvas border border-border-strong' },
  { name: 'Surface', cls: 'bg-bg-surface border border-border-strong' },
  { name: 'Muted', cls: 'bg-bg-muted border border-border-strong' },
  { name: 'Elevated', cls: 'bg-bg-elevated border border-border-strong' },
  { name: 'Primary Accent', cls: 'bg-accent' },
  { name: 'Secondary Accent', cls: 'bg-secondary-accent' },
];

export default function DesignSystemShowcase() {
  const [search, setSearch] = useState('');
  const [region, setRegion] = useState('dhaka');
  const [scopeFilter, setScopeFilter] = useState('all');
  const [page, setPage] = useState(1);
  const [checked, setChecked] = useState(true);
  const [enabled, setEnabled] = useState(true);
  const [boundary, setBoundary] = useState('operational');
  const [threshold, setThreshold] = useState(80);
  const [confirmOpen, setConfirmOpen] = useState(false);
  const [disclosureOpen, setDisclosureOpen] = useState(false);

  return (
    <div className="w-full max-w-7xl mx-auto flex flex-col space-y-8 pb-12">
      <PageHeader
        title="CarbonOS Design System Showcase"
        description="Development-only reference gallery for Obsidian Forest & Editorial Ivory tokens, typography, accessible controls, climate accounting primitives, charts, and motion."
        badge={<DataProvenanceBadge status="DEMO" label="DEV FIXTURES · NOT LIVE DATA" />}
        actions={<ThemeToggle variant="segmented" />}
      />

      <Alert
        variant="info"
        title="Development-Only Surface"
        description="This route returns HTTP 404 in production builds. Every numerical figure below is a synthetic design-system fixture."
      />

      {/* Brand & Color Tokens */}
      <MotionSurface preset="cardEnter">
        <Card className="p-6 space-y-6">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <h2 className="font-display text-xl font-bold text-fg-primary">1. Brand Identity & Semantic Palette</h2>
            <div className="flex items-center gap-4">
              <BrandLogo variant="auto" heightClass="h-8" />
              <BrandLogo variant="mark" heightClass="h-8" />
              <BrandLogo variant="mono" heightClass="h-7" />
            </div>
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
            {SWATCHES.map((s) => (
              <div key={s.name} className="space-y-1.5">
                <div className={`h-14 w-full rounded-xl ${s.cls}`} />
                <p className="text-xs font-mono text-fg-secondary">{s.name}</p>
              </div>
            ))}
          </div>
        </Card>
      </MotionSurface>

      {/* Typography Specimens (English + Bangla) */}
      <Card className="p-6 space-y-4">
        <h2 className="font-display text-xl font-bold text-fg-primary">2. Typography & Bilingual Hierarchy</h2>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <div className="space-y-2">
            <p className="text-xs font-mono uppercase tracking-wider text-fg-muted">English — Plus Jakarta Sans / Inter / JetBrains Mono</p>
            <p className="font-display text-2xl font-bold text-fg-primary tracking-tight">Measure. Verify. Transform.</p>
            <p className="font-sans text-sm text-fg-secondary leading-relaxed">
              Deterministic Decimal-based GHG accounting and satellite dMRV infrastructure with explicit uncertainty and evidence lineage.
            </p>
            <p className="font-mono tabular-nums text-sm text-accent">12,480.25 tCO₂e · ±4.2% · 2026-12-08</p>
          </div>
          <div className="space-y-2">
            <p className="text-xs font-mono uppercase tracking-wider text-fg-muted">Bangla — Noto Sans Bengali</p>
            <p className="font-sans text-2xl font-bold text-fg-primary leading-snug">পরিমাপ। যাচাই। রূপান্তর।</p>
            <p className="font-sans text-sm text-fg-secondary leading-relaxed">
              বাংলাদেশের শিল্প, কৃষি এবং নবায়নযোগ্য জ্বালানি খাতের জন্য নির্ভরযোগ্য কার্বন হিসাবরক্ষণ ও স্যাটেলাইট পর্যবেক্ষণ ব্যবস্থা।
            </p>
            <p className="font-mono tabular-nums text-sm text-secondary-accent">স্কোপ ১–৩ · আইএসও ১৪০৬৪-১ প্রস্তুত</p>
          </div>
        </div>
      </Card>

      {/* Buttons & Form Controls */}
      <Card className="p-6 space-y-6">
        <h2 className="font-display text-xl font-bold text-fg-primary">3. Actions & Accessible Form Controls</h2>
        <div className="flex flex-wrap items-center gap-3">
          <Button variant="primary" onClick={() => setConfirmOpen(true)}>Primary Action</Button>
          <Button variant="secondary" onClick={() => setDisclosureOpen((o) => !o)}>Toggle Disclosure</Button>
          <Button variant="outline">Outline</Button>
          <Button variant="ghost">Ghost</Button>
          <Button variant="danger">Destructive</Button>
          <Badge variant="emerald">Verified Token</Badge>
        </div>

        <MotionDisclosure isOpen={disclosureOpen}>
          <div className="p-4 rounded-xl bg-bg-muted border border-border-subtle text-sm text-fg-secondary">
            Disclosure panel animated with the CarbonOS 180ms fast preset (collapses cleanly under reduced motion).
          </div>
        </MotionDisclosure>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
          <SearchInput label="Search Registry" value={search} onChange={setSearch} placeholder="Filter by facility or batch..." />
          <Input label="Facility Identifier" placeholder="FAC-BD-001" />
          <Select
            label="Regional Grid"
            value={region}
            onChange={(e) => setRegion(e.target.value)}
            options={[
              { value: 'dhaka', label: 'Dhaka — DESCO / DPDC' },
              { value: 'chattogram', label: 'Chattogram — BPDB' },
              { value: 'khulna', label: 'Khulna — Sundarbans Rim' },
            ]}
          />
          <Textarea label="Methodology Notes" placeholder="Record emission factor source and calculation boundary..." />
          <div className="space-y-4">
            <Checkbox label="Require dual-control reviewer sign-off" checked={checked} onChange={setChecked} />
            <Switch label="Pause background polling when tab hidden" checked={enabled} onChange={setEnabled} />
            <Slider label="Confidence Threshold" value={threshold} onChange={setThreshold} min={50} max={99} unit="%" />
          </div>
          <RadioGroup
            name="boundary"
            label="Consolidation Approach"
            value={boundary}
            onChange={setBoundary}
            options={[
              { value: 'operational', label: 'Operational Control', description: 'Standard GHG Protocol boundary' },
              { value: 'equity', label: 'Equity Share', description: 'Proportional ownership accounting' },
            ]}
          />
        </div>
      </Card>

      {/* Climate Intelligence & Provenance Primitives */}
      <Card className="p-6 space-y-6">
        <h2 className="font-display text-xl font-bold text-fg-primary">4. Climate Intelligence & Provenance Primitives</h2>
        <div className="flex flex-wrap items-center gap-2">
          <ScopeIndicator scope="scope1" />
          <ScopeIndicator scope="scope2" />
          <ScopeIndicator scope="scope3" />
          <ScopeIndicator scope="removals" />
          <UncertaintyIndicator plusMinusPct={4.2} />
          <UncertaintyIndicator plusMinusPct={null} />
          <EvidenceStatus status="verified_internal" />
          <EvidenceStatus status="pending" />
          <EvidenceStatus status="unverified" />
          <ModelReadinessBadge stage="prototype" />
          <ConnectivityStatus state="demo" />
          <ConnectivityStatus state="offline" />
          <FreshnessIndicator state="fresh" observedAt="2026-12-08T10:00Z" />
          <AssuranceBoundary scopeLabel="Operational Control · FY2025" />
          <MethodologyReference code="ISO 14064-1" title="GHG Protocol Corporate Standard" />
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <EmissionsMetric
            label="Scope 1 Direct (Demo)"
            value={412.6}
            scope="scope1"
            uncertaintyPct={3.5}
            provenanceStatus="DEMO"
            evidenceStatus="verified_internal"
            methodologyCode="IPCC 2006"
          />
          <EmissionsMetric
            label="Scope 2 Purchased Power (Demo)"
            value={682.4}
            scope="scope2"
            uncertaintyPct={5.1}
            provenanceStatus="DEMO"
            evidenceStatus="pending"
            methodologyCode="BD Grid EF"
          />
          <EmissionsMetric
            label="Missing Telemetry (Null Honesty)"
            value={null}
            scope="scope3"
            provenanceStatus="DEMO"
            evidenceStatus="unverified"
          />
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <ScopeBreakdownBar title="Composition by scope (sample)" scopes={[{ id: 'scope1', label: 'Scope 1', value: 412.6 }, { id: 'scope2_location', label: 'Scope 2', value: 682.4 }, { id: 'scope3', label: 'Scope 3', value: null }]} />
          <EmissionsTrendChart
            title="Annual Emissions Trend (Demo Fixture)"
            points={DEMO_TREND_SERIES}
          />
        </div>
      </Card>

      {/* Enterprise Data Patterns & States */}
      <Card className="p-6 space-y-6">
        <h2 className="font-display text-xl font-bold text-fg-primary">5. Enterprise Controls, Audit Lineage & System States</h2>
        <div className="flex flex-wrap items-center justify-between gap-4">
          <FilterChips
            options={[
              { id: 'all', label: 'All Scopes', count: 24 },
              { id: 's1', label: 'Scope 1', count: 8 },
              { id: 's2', label: 'Scope 2', count: 10 },
              { id: 's3', label: 'Scope 3', count: 6 },
            ]}
            activeId={scopeFilter}
            onChange={setScopeFilter}
          />
          <Pagination page={page} totalPages={4} onPageChange={setPage} />
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <AuditTimeline events={DEMO_TIMELINE} />
          <Accordion
            items={[
              {
                id: 'acc-1',
                title: 'Deterministic Accounting Policy',
                content: 'All GHG calculations execute via fixed-point Decimal arithmetic on the server; LLMs never compute emission totals.',
              },
              {
                id: 'acc-2',
                title: 'Null & Missing Data Honesty',
                content: 'Unavailable observations render as explicit unavailable markers rather than zero.',
              },
            ]}
          />
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <ErrorState title="Upstream Service Unavailable" message="Hosted inference service returned 503. Deterministic local review remains available." />
          <OfflineState message="Offline demo archive active. Unsynced field drafts are queued locally." />
        </div>
      </Card>

      <ConfirmDialog
        isOpen={confirmOpen}
        onClose={() => setConfirmOpen(false)}
        onConfirm={() => setConfirmOpen(false)}
        title="Confirm Design System Action"
        description="This modal demonstrates CarbonOS keyboard focus trapping, Escape dismissal, and accessible confirmation hierarchy."
        confirmLabel="Acknowledge"
      />
    </div>
  );
}
