import React, { useState } from 'react';
import {
  ChevronDown,
  ChevronUp,
  Flame,
  Layers,
  Trees,
  Waves
} from '@/components/ui/icons';
import { DataProvenanceBadge } from '../../../components/ui/DataProvenanceBadge';
import {
  DEMO_10_SCREENS,
  PROJECT_PROFILES,
  PROJECT_TYPE_LIST
} from '../constants/projectProfiles';

const TYPE_ICONS = {
  MANGROVE: Waves,
  ARR: Trees,
  BIOCHAR: Flame
};

export function DemoWalkthroughBar({
  isBn = false,
  projectType = 'MANGROVE',
  setProjectType,
  activeTab,
  setActiveTab,
  isLiveEoVerified = false
}) {
  const [guideOpen, setGuideOpen] = useState(false);
  const profile = PROJECT_PROFILES[projectType] || PROJECT_PROFILES.MANGROVE;

  return (
    <div className="rounded-2xl border border-border-subtle bg-bg-elevated/90 p-4 space-y-3">
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2">
          <span className="text-[11px] font-mono font-bold uppercase tracking-wider text-fg-secondary mr-1">
            {isBn ? 'প্রজেক্ট টাইপ:' : 'Project Profile:'}
          </span>
          <div
            role="group"
            aria-label="Project methodology profile switcher"
            className="inline-flex flex-wrap items-center gap-1 p-1 rounded-xl bg-bg-surface border border-border-subtle"
          >
            {PROJECT_TYPE_LIST.map((item) => {
              const Icon = TYPE_ICONS[item.id] || Layers;
              const selected = projectType === item.id;
              return (
                <button
                  key={item.id}
                  type="button"
                  aria-pressed={selected}
                  onClick={() => {
                    if (typeof setProjectType === 'function') {
                      setProjectType(item.id);
                    }
                    if (item.id === 'BIOCHAR' && activeTab !== 'biochar_module') {
                      setActiveTab('biochar_module');
                    }
                  }}
                  className={`inline-flex items-center gap-1.5 h-9 px-3 rounded-lg text-xs font-sans font-semibold transition-all focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent ${
                    selected
                      ? 'bg-accent text-fg-inverse shadow-xs'
                      : 'text-fg-secondary hover:text-fg-primary hover:bg-bg-elevated'
                  }`}
                >
                  <Icon className="w-3.5 h-3.5 shrink-0" aria-hidden="true" />
                  <span>{item.shortLabel}</span>
                </button>
              );
            })}
          </div>
          <span className="font-mono text-[11px] px-2.5 py-1 rounded-lg border border-border-subtle bg-bg-surface text-fg-secondary">
            {profile.methodologyCode}
          </span>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <span className="text-[11px] font-mono text-fg-muted hidden xl:inline">
            {isBn ? profile.nameBn : profile.methodologySummary}
          </span>
          <button
            type="button"
            onClick={() => setGuideOpen((prev) => !prev)}
            aria-expanded={guideOpen}
            className="inline-flex items-center gap-1.5 h-9 px-3 rounded-xl border border-border-subtle bg-bg-surface text-xs font-semibold text-fg-primary hover:bg-bg-elevated transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent"
          >
            <Layers className="w-3.5 h-3.5 text-emerald" aria-hidden="true" />
            <span>{isBn ? '১০-স্ক্রিন ডেমো গাইড' : '10-Screen Demo Guide'}</span>
            {guideOpen ? (
              <ChevronUp className="w-3.5 h-3.5 text-fg-muted" aria-hidden="true" />
            ) : (
              <ChevronDown className="w-3.5 h-3.5 text-fg-muted" aria-hidden="true" />
            )}
          </button>
        </div>
      </div>

      {guideOpen && (
        <div className="pt-3 border-t border-border-subtle">
          <p className="text-xs text-fg-secondary mb-2.5">
            {isBn
              ? 'একই প্ল্যাটফর্মে ARR / Mangrove / Biochar ওয়ার্কফ্লো। প্রতিটি স্ক্রিনে LIVE, SIMULATED, MOCK বা ROADMAP লেবেল বাধ্যতামূলক; কোনো সংখ্যা "verified" হিসেবে দেখানো হয় না।'
              : 'Single platform with separate methodology profiles. Every screen explicitly declares LIVE, SIMULATED (Illustrative), MOCK, or ROADMAP — zero figures are presented as verified credits.'}
          </p>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-2">
            {DEMO_10_SCREENS.map((screen) => {
              const isCurrent = activeTab === screen.tabId;
              const effectiveStatus =
                screen.tabId === 'verra_audit' && isLiveEoVerified
                  ? 'LIVE'
                  : screen.provenance;
              return (
                <button
                  key={screen.step}
                  type="button"
                  onClick={() => setActiveTab(screen.tabId)}
                  className={`text-left p-2.5 rounded-xl border transition-all focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent ${
                    isCurrent
                      ? 'border-accent bg-bg-surface shadow-xs'
                      : 'border-border-subtle bg-bg-surface/60 hover:bg-bg-surface'
                  }`}
                >
                  <div className="flex items-center justify-between gap-1.5 mb-1">
                    <span className="font-mono text-[10px] font-bold text-fg-muted tabular-nums">
                      #{String(screen.step).padStart(2, '0')}
                    </span>
                    {effectiveStatus !== 'INFO' ? (
                      <DataProvenanceBadge status={effectiveStatus} size="sm" />
                    ) : (
                      <span className="font-mono text-[10px] text-fg-muted">CHECKLIST</span>
                    )}
                  </div>
                  <div className="text-xs font-semibold text-fg-primary truncate">
                    {isBn ? screen.titleBn : screen.titleEn}
                  </div>
                  <div className="text-[11px] text-fg-secondary line-clamp-2 mt-0.5 leading-snug">
                    {screen.summaryEn}
                  </div>
                </button>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
}

export default DemoWalkthroughBar;
