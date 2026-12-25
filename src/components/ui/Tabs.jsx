'use client';

// One row of tabs. Arrow keys, Home and End move between them; the content below belongs to whoever renders them.
import { useRef } from 'react';

/** tabs: [{ id, label }] */
export function Tabs({ tabs = [], activeTab, onChange, label, size = 'md', className = '' }) {
  const refs = useRef({});
  const onKeyDown = (e, i) => {
    const next = { ArrowRight: (i + 1) % tabs.length, ArrowLeft: (i - 1 + tabs.length) % tabs.length, Home: 0, End: tabs.length - 1 }[e.key];
    if (next === undefined) return;
    e.preventDefault();
    onChange(tabs[next].id);
    refs.current[tabs[next].id]?.focus();
  };
  return (
    <div role="tablist" aria-label={label} aria-orientation="horizontal" className={`flex flex-wrap ${size === 'sm' ? 'gap-0.5' : 'gap-1 border-b border-border-subtle'} ${className}`}>
      {tabs.map((tab, i) => {
        const active = activeTab === tab.id;
        const look = size === 'sm'
          ? `min-h-[32px] rounded-control px-2.5 text-caption ${active ? 'bg-bg-elevated font-semibold text-fg-primary' : 'text-fg-secondary hover:text-fg-primary'}`
          : `-mb-px min-h-[44px] border-b-2 px-3 text-ui ${active ? 'border-accent font-semibold text-fg-primary' : 'border-transparent text-fg-secondary hover:text-fg-primary'}`;
        return (
          <button key={tab.id} ref={(el) => { refs.current[tab.id] = el; }} role="tab" type="button" aria-selected={active} tabIndex={active ? 0 : -1}
            onClick={() => onChange(tab.id)} onKeyDown={(e) => onKeyDown(e, i)} className={`whitespace-nowrap transition-colors duration-micro ${look}`}>
            {tab.label}
          </button>
        );
      })}
    </div>
  );
}

export default Tabs;
