'use client';

import { useState, useEffect, useRef, useMemo } from 'react';
import { createPortal } from 'react-dom';
import { useRouter } from 'next/navigation';
import { useTranslation } from 'react-i18next';
import { PremiumIcon, SolarSearch as Search, SolarCloseCircle as X } from '../ui/PremiumIcon';
import { getAllSearchableItems } from '../../config/nav.config';
import { getCapability } from '../../config/capabilities';
import { sectionHref } from '../../config/workspaceSections';
import { useWorkspace } from '../../context/WorkspaceContext';

// Actions that jump straight to a filtered or focused place. They only navigate; every change still happens in
// the workspace, through the API, under the user's role.
const ACTIONS = [
  { id: 'action-review-queue', label: 'Open review queue', labelKey: 'nav.actions.reviewQueue', route: sectionHref('ledger', { status: 'SUBMITTED' }), icon: 'checklist-minimalistic-bold-duotone', requires: 'review', keywords: ['review', 'approve', 'pending', 'queue', 'submitted'] },
  { id: 'action-factor-approvals', label: 'Review emission factors awaiting approval', labelKey: 'nav.actions.factorApprovals', route: sectionHref('factors'), icon: 'calculator-bold-duotone', requires: 'review', keywords: ['factor', 'approval', 'pending', 'grid'] },
  { id: 'action-upload-evidence', label: 'Upload evidence', labelKey: 'nav.actions.uploadEvidence', route: sectionHref('evidence'), icon: 'upload-minimalistic-bold-duotone', requires: 'write', keywords: ['upload', 'bill', 'document', 'evidence', 'invoice'] },
  { id: 'action-change-period', label: 'Change reporting period', labelKey: 'nav.actions.changePeriod', route: sectionHref('periods'), icon: 'clock-circle-bold-duotone', keywords: ['period', 'year', 'reporting period', 'switch'] },
  { id: 'action-switch-facility', label: 'Filter the ledger by facility', labelKey: 'nav.actions.switchFacility', route: sectionHref('ledger'), icon: 'buildings-2-bold-duotone', keywords: ['facility', 'site', 'plant', 'switch'] },
  { id: 'action-ask-copilot', label: 'Ask the Climate Copilot', labelKey: 'nav.actions.askCopilot', route: sectionHref('copilot'), icon: 'stars-bold-duotone', keywords: ['ask', 'question', 'copilot', 'explain'] },
  { id: 'action-methodology', label: 'View methodology', labelKey: 'nav.actions.methodology', route: '/company/framework-docs', icon: 'book-2-bold-duotone', keywords: ['methodology', 'ghg protocol', 'iso 14064', 'framework'] },
].map((action) => ({ ...action, category: 'Actions', categoryKey: 'nav.actions.category' }));

/**
 * Universal Command Palette (Ctrl+K / Cmd+K)
 * Portaled to document.body with fuzzy/keyword search, category grouping,
 * and full keyboard navigation (Up, Down, Enter, Esc).
 */
export function CommandPalette({ isOpen, onClose }) {
  const [query, setQuery] = useState('');
  const [selectedIndex, setSelectedIndex] = useState(0);
  const inputRef = useRef(null);
  const listRef = useRef(null);
  const router = useRouter();
  const { t, i18n } = useTranslation();

  const workspace = useWorkspace();
  const permissions = workspace?.permissions;

  // Only destinations and actions the current role can use; with no workspace open the role is unknown.
  const allItems = useMemo(() => (
    [...ACTIONS, ...getAllSearchableItems()].filter(
      (item) => !item.requires || !permissions || permissions.includes(item.requires),
    )
  ), [permissions]);

  const filteredItems = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return allItems;
    return allItems.filter((item) => (
      item.label.toLowerCase().includes(q)
      || (item.labelKey ? t(item.labelKey, item.label) : '').toLowerCase().includes(q)
      || item.category.toLowerCase().includes(q)
      || (item.route || '').toLowerCase().includes(q)
      || item.keywords.some((kw) => kw.toLowerCase().includes(q))
    ));
  }, [query, allItems, t]);

  const openItem = (item) => {
    if (!item?.route) return; // planned modules are listed, not navigable
    router.push(item.route);
    onClose();
  };

  // Reset selected index when filtered list changes
  useEffect(() => {
    setSelectedIndex(0);
  }, [query]);

  // Focus input on open
  useEffect(() => {
    if (isOpen) {
      setQuery('');
      setSelectedIndex(0);
      setTimeout(() => {
        inputRef.current?.focus();
      }, 50);
    }
  }, [isOpen]);

  // Handle keyboard navigation within the palette
  const handleKeyDown = (e) => {
    if (e.key === 'ArrowDown') {
      e.preventDefault();
      setSelectedIndex((prev) => (prev + 1) % Math.max(1, filteredItems.length));
    } else if (e.key === 'ArrowUp') {
      e.preventDefault();
      setSelectedIndex((prev) => (prev - 1 + filteredItems.length) % Math.max(1, filteredItems.length));
    } else if (e.key === 'Enter') {
      e.preventDefault();
      openItem(filteredItems[selectedIndex]);
    } else if (e.key === 'Escape') {
      e.preventDefault();
      onClose();
    }
  };

  // Scroll selected item into view
  useEffect(() => {
    if (listRef.current) {
      const selectedEl = listRef.current.querySelector(`[data-index="${selectedIndex}"]`);
      if (selectedEl) {
        selectedEl.scrollIntoView({ block: 'nearest' });
      }
    }
  }, [selectedIndex]);

  if (!isOpen) return null;

  const label = (item) => (item.labelKey ? t(item.labelKey, item.label) : item.label);
  return createPortal(
    // eslint-disable-next-line jsx-a11y/click-events-have-key-events, jsx-a11y/no-static-element-interactions
    <div className="fixed inset-0 z-[9999] flex items-start justify-center bg-black/60 px-4 pt-16 sm:pt-24" onClick={onClose}>
      <div role="dialog" aria-modal="true" aria-label={t('nav.commandPalette')} data-theme="dark" onClick={(e) => e.stopPropagation()} onKeyDown={handleKeyDown}
        className="flex max-h-[80dvh] w-full min-w-0 max-w-2xl flex-col overflow-hidden rounded-surface border border-border-strong bg-bg-surface text-fg-primary shadow-elevated">
        <div className="flex shrink-0 items-center gap-3 border-b border-border-subtle px-4">
          <Search className="h-4 w-4 shrink-0 text-fg-muted" aria-hidden="true" />
          <input ref={inputRef} type="text" role="combobox" aria-expanded="true" aria-controls="command-palette-listbox" aria-autocomplete="list" aria-label={t('nav.search')}
            aria-activedescendant={filteredItems[selectedIndex] ? `cmd-option-${selectedIndex}` : undefined}
            value={query} onChange={(e) => setQuery(e.target.value)} placeholder={t('nav.searchPlaceholder')}
            className="min-h-[52px] min-w-0 flex-1 border-0 bg-transparent text-base text-fg-primary outline-none placeholder:text-fg-muted focus-visible:outline-none" />
          <button type="button" onClick={onClose} aria-label={t('a11y.closeDrawer')} className="flex min-h-[44px] min-w-[44px] items-center justify-center rounded-control text-fg-muted hover:text-fg-primary"><X className="h-5 w-5" /></button>
        </div>
        <div id="command-palette-listbox" ref={listRef} role="listbox" aria-label={t('a11y.navResults')} className="flex-1 overflow-y-auto p-2">
          {filteredItems.length === 0 && <p className="px-3 py-8 text-ui text-fg-secondary">{t('nav.noResults')}</p>}
          {filteredItems.map((item, index) => {
            const selected = index === selectedIndex;
            return (
              // The keyboard is handled on the input, which keeps the focus.
              // eslint-disable-next-line jsx-a11y/click-events-have-key-events, jsx-a11y/interactive-supports-focus
              <div key={item.id} id={`cmd-option-${index}`} role="option" aria-selected={selected} aria-disabled={item.route ? undefined : true} data-index={index}
                onClick={() => openItem(item)} onMouseEnter={() => setSelectedIndex(index)}
                className={`flex min-h-[44px] cursor-pointer items-center gap-3 rounded-control px-3 text-ui ${selected ? 'bg-bg-muted text-fg-primary' : 'text-fg-secondary'}`}>
                {item.icon && <PremiumIcon name={item.icon} className={`h-4 w-4 shrink-0 ${selected ? 'text-accent' : 'text-fg-muted'}`} />}
                <span className="min-w-0 flex-1 truncate">{label(item)}</span>
                <span className="shrink-0 text-caption text-fg-muted">{item.capability ? getCapability(item.capability, i18n.language).statusLabel : item.categoryKey ? t(item.categoryKey, item.category) : item.category}</span>
              </div>
            );
          })}
        </div>
        <p className="shrink-0 border-t border-border-subtle px-4 py-2.5 text-caption text-fg-muted">{t('nav.paletteScope')}</p>
      </div>
    </div>,
    document.body,
  );
}

export default CommandPalette;
