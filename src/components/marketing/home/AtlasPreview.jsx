'use client';

import React, { useState } from 'react';
import { SolarMapPoint } from '../../ui/PremiumIcon';
import { useMarketingCopy } from '../useMarketingCopy';
import { SectionIntro, CtaLink, PinnedDark } from '../MarketingPrimitives';
import { ATLAS_PLACES, ATLAS_SIZE } from '../geo/atlasPoints';

const [WIDTH, HEIGHT] = ATLAS_SIZE;
const LABELLED_PLACES = ['dhaka', 'chattogram', 'khulna', 'rangpur', 'rajshahi', 'sylhet', 'sundarbans'];
const FOCUS_ANCHORS = { sundarbans: 'sundarbans', dhaka: 'dhaka', rangpur: 'rangpur', chattogram: 'chattogram' };
const LAYER_KEYS = ['rivers', 'places', 'focus'];

const pct = ([x, y]) => ({ left: `${(x / WIDTH) * 100}%`, top: `${(y / HEIGHT) * 100}%` });

/**
 * Section 04: static Climate Atlas preview. `map` is the server-rendered <AtlasMap />; this component adds translated
 * labels, focus selection and layer toggles. No network requests, no live data, no API keys.
 */
export default function AtlasPreview({ map }) {
  const { atlas } = useMarketingCopy();
  const [focusId, setFocusId] = useState('dhaka');
  const [layers, setLayers] = useState({ rivers: true, places: true, focus: true });
  const region = atlas.regions.find((r) => r.id === focusId) ?? atlas.regions[0];

  const toggleLayer = (key) => setLayers((prev) => ({ ...prev, [key]: !prev[key] }));

  return (
    <PinnedDark id="atlas" aria-labelledby="atlas-title" className="scroll-mt-20 py-14 sm:py-16">
      <div className="mx-auto max-w-7xl px-5 sm:px-8">
        <SectionIntro id="atlas-title" eyebrow={atlas.eyebrow} title={atlas.title} lead={atlas.lead} />

        <div className="mt-12 grid grid-cols-1 gap-10 lg:grid-cols-12">
          <div className="lg:col-span-6 xl:col-span-7">
            <div
              data-atlas-map
              data-rivers-hidden={!layers.rivers}
              data-places-hidden={!layers.places}
              data-focus-hidden={!layers.focus}
              className="relative mx-auto w-full max-w-[34rem] overflow-hidden rounded-lg border border-border-subtle"
              style={{ aspectRatio: `${WIDTH} / ${HEIGHT}` }}
            >
              <div role="img" aria-label={atlas.mapLabel} aria-describedby="atlas-summary" className="absolute inset-0">
                {map}
              </div>
              <div data-layer="places" className="pointer-events-none absolute inset-0" aria-hidden="true">
                {Object.entries(ATLAS_PLACES).map(([id, point]) => {
                  const labelled = LABELLED_PLACES.includes(id);
                  const leftSide = point[0] / WIDTH > 0.72;
                  return (
                    <span key={id} className="absolute flex -translate-y-1/2 items-center" style={pct(point)}>
                      <span className="block h-1.5 w-1.5 -translate-x-1/2 rounded-full bg-fg-primary" />
                      {labelled && (
                        <span
                          className={`absolute whitespace-nowrap font-mono text-[10px] font-medium text-fg-secondary sm:text-[11px] ${leftSide ? 'right-2' : 'left-2'}`}
                        >
                          {atlas.places[id]}
                        </span>
                      )}
                    </span>
                  );
                })}
              </div>
              <div data-layer="focus" className="absolute inset-0" aria-hidden="true">
                {atlas.regions.map((r) => {
                  const active = r.id === focusId;
                  return (
                    <button
                      key={r.id}
                      type="button"
                      tabIndex={-1}
                      onClick={() => setFocusId(r.id)}
                      className="absolute -translate-x-1/2 -translate-y-1/2 p-2"
                      style={pct(ATLAS_PLACES[FOCUS_ANCHORS[r.id]])}
                    >
                      <span
                        className={`block rounded-full border-2 transition-[transform,background-color] duration-300 ${
                          active ? 'h-7 w-7 scale-100 border-accent bg-accent/25' : 'h-5 w-5 scale-90 border-secondary-accent bg-transparent'
                        }`}
                      />
                    </button>
                  );
                })}
              </div>
            </div>
            <p id="atlas-summary" className="sr-only">{atlas.srSummary}</p>
            <p className="mx-auto mt-3 max-w-[34rem] text-[11px] text-fg-muted">{atlas.attribution}</p>
          </div>

          <div className="flex flex-col gap-8 lg:col-span-6 xl:col-span-5">
            <fieldset>
              <legend className="font-mono text-[11px] font-semibold uppercase tracking-[0.16em] text-fg-muted">{atlas.focusLabel}</legend>
              <div className="mt-3 grid gap-2 sm:grid-cols-2">
                {atlas.regions.map((r) => (
                  <label
                    key={r.id}
                    className={`flex min-h-[48px] cursor-pointer items-start gap-3 rounded-md border px-3 py-2.5 transition-colors has-[:focus-visible]:ring-2 has-[:focus-visible]:ring-accent ${
                      r.id === focusId ? 'border-accent bg-accent/10' : 'border-border-subtle hover:border-border-strong'
                    }`}
                  >
                    <input
                      type="radio"
                      name="atlas-focus"
                      value={r.id}
                      checked={r.id === focusId}
                      onChange={() => setFocusId(r.id)}
                      className="mt-1 accent-[var(--color-accent-default)]"
                    />
                    <span className="flex flex-col">
                      <span className="text-sm font-semibold text-fg-primary">{r.name}</span>
                      <span className="font-mono text-[11px] text-fg-muted">{r.kind}</span>
                    </span>
                  </label>
                ))}
              </div>
            </fieldset>

            <div key={region.id} className="cos-enter border-l-2 border-accent pl-5" aria-live="polite">
              <h3 className="flex items-center gap-2 font-display text-xl font-bold text-fg-primary">
                <SolarMapPoint size={22} aria-hidden="true" className="text-fg-accent" />
                {region.name}
              </h3>
              <dl className="mt-3 grid gap-2 text-sm">
                <div>
                  <dt className="font-mono text-[11px] uppercase tracking-wider text-fg-muted">{atlas.workflowLabel}</dt>
                  <dd className="text-fg-secondary">{region.workflow}</dd>
                </div>
                <div>
                  <dt className="font-mono text-[11px] uppercase tracking-wider text-fg-muted">{atlas.sourcesLabel}</dt>
                  <dd className="text-fg-secondary">{region.sources}</dd>
                </div>
              </dl>
              <p className="mt-3 text-xs text-fg-muted">{region.caution}</p>
            </div>

            <fieldset>
              <legend className="font-mono text-[11px] font-semibold uppercase tracking-[0.16em] text-fg-muted">{atlas.layersLabel}</legend>
              <div className="mt-3 flex flex-wrap gap-2">
                {LAYER_KEYS.map((key) => (
                  <label
                    key={key}
                    className="inline-flex min-h-[44px] cursor-pointer items-center gap-2 rounded-full border border-border-subtle px-4 text-sm text-fg-primary has-[:checked]:border-secondary-accent has-[:focus-visible]:ring-2 has-[:focus-visible]:ring-accent"
                  >
                    <input
                      type="checkbox"
                      checked={layers[key]}
                      onChange={() => toggleLayer(key)}
                      className="accent-[var(--color-secondary-accent)]"
                    />
                    {atlas.layers[key]}
                  </label>
                ))}
              </div>
            </fieldset>

            <div>
              <h3 className="font-mono text-[11px] font-semibold uppercase tracking-[0.16em] text-fg-muted">{atlas.statusTitle}</h3>
              <dl className="mt-3 divide-y divide-border-subtle border-y border-border-subtle text-sm" data-atlas-status="static-preview">
                {[
                  ['connectivity', 'connectivityValue'],
                  ['observed', 'observedValue'],
                  ['provenance', 'provenanceValue'],
                  ['readiness', 'readinessValue'],
                ].map(([label, value]) => (
                  <div key={label} className="flex flex-col gap-0.5 py-2 sm:flex-row sm:justify-between sm:gap-6">
                    <dt className="text-fg-muted">{atlas.statusRows[label]}</dt>
                    <dd className="text-fg-primary sm:text-right">{atlas.statusRows[value]}</dd>
                  </div>
                ))}
              </dl>
            </div>

            <div className="flex flex-col gap-2">
              <CtaLink href="/carbon-monitoring" variant="secondary" className="self-start" data-cta="atlas-open">
                {atlas.cta}
              </CtaLink>
              <p className="text-xs text-fg-muted">{atlas.ctaNote}</p>
            </div>
          </div>
        </div>
      </div>
    </PinnedDark>
  );
}
