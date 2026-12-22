import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { navConfig, findNavItemByRoute, getBreadcrumbs, getAllSearchableItems, routeCapability } from '../../src/config/nav.config.js';
import { CAPABILITIES } from '../../src/config/capabilities.js';
import { RETIRED_ROUTES } from '../../src/config/retiredRoutes.js';
import { WORKSPACE_SECTIONS, sectionHref, resolveSection, canOpenSection } from '../../src/config/workspaceSections.js';
import { SOLAR_ICONS } from '../../src/components/ui/solarIcons.generated.js';

const ALL_ITEMS = navConfig.groups.flatMap((group) => group.items.map((item) => ({ ...item, group })));

test('Phase 03 IA: every workspace section is reachable and role requirements are carried', () => {
  for (const section of WORKSPACE_SECTIONS) {
    const item = ALL_ITEMS.find((i) => i.section === section.id);
    assert.ok(item, `section ${section.id} must appear in navigation`);
    assert.equal(item.route, sectionHref(section.id));
    assert.equal(item.requires, section.requires);
  }
  const team = WORKSPACE_SECTIONS.find((s) => s.id === 'team');
  assert.equal(canOpenSection(team, ['read', 'write']), false);
  assert.equal(canOpenSection(team, ['read', 'admin']), true);
  assert.equal(resolveSection('no-such-section').id, 'overview', 'unknown sections fall back to the Command Center');
  assert.equal(sectionHref('overview'), '/platform/esg');
  assert.equal(sectionHref('ledger', { status: 'SUBMITTED' }), '/platform/esg?section=ledger&status=SUBMITTED');
});

test('Phase 4 Component Architecture: DashboardLayout integrates all sub-systems', () => {
  const layoutPath = path.resolve('src/components/layout/DashboardLayout.jsx');
  const content = fs.readFileSync(layoutPath, 'utf8');

  assert.ok(content.includes('DashboardSidebar'), 'DashboardLayout must render DashboardSidebar');
  assert.ok(content.includes('TopBar'), 'DashboardLayout must render TopBar');
  assert.ok(content.includes('MobileDrawer'), 'DashboardLayout must render MobileDrawer');
  assert.ok(content.includes('MobileTabBar'), 'DashboardLayout must render MobileTabBar');
  assert.ok(content.includes('CommandPalette'), 'DashboardLayout must render CommandPalette');
  assert.ok(content.includes('Skip to main content'), 'DashboardLayout must include Skip to content link');
  assert.ok(content.includes("e.key.toLowerCase() === 'b'"), 'DashboardLayout must bind Ctrl/Cmd+B shortcut');
  assert.ok(content.includes("e.key.toLowerCase() === 'k'"), 'DashboardLayout must bind Ctrl/Cmd+K shortcut');
});

test('Phase 4 Component Architecture: DashboardSidebar implements rail, tooltips, and masks', () => {
  const sidebarPath = path.resolve('src/components/layout/DashboardSidebar.jsx');
  const content = fs.readFileSync(sidebarPath, 'utf8');

  assert.ok(content.includes('Tooltip'), 'DashboardSidebar must use Tooltip in rail mode');
  assert.ok(content.includes('scrollIntoView'), 'DashboardSidebar must support auto-scrolling active item into view');
  assert.ok(content.includes('mask-image'), 'DashboardSidebar must include top/bottom gradient fade mask');
  assert.ok(content.includes("aria-label={t('a11y.dashboardNav')}"), 'DashboardSidebar must declare accessible nav landmark');
  assert.ok(content.includes('aria-current'), 'DashboardSidebar must set aria-current on active link');
});

test('Phase 4 Component Architecture: CommandPalette implements portaled accessible modal', () => {
  const palettePath = path.resolve('src/components/layout/CommandPalette.jsx');
  const content = fs.readFileSync(palettePath, 'utf8');

  assert.ok(content.includes('createPortal'), 'CommandPalette must render into createPortal');
  assert.ok(content.includes('role="dialog"'), 'CommandPalette must declare role="dialog"');
  assert.ok(content.includes('aria-modal="true"'), 'CommandPalette must declare aria-modal="true"');
  assert.ok(content.includes('ArrowDown'), 'CommandPalette must handle ArrowDown key');
  assert.ok(content.includes('ArrowUp'), 'CommandPalette must handle ArrowUp key');
  assert.ok(content.includes('Escape'), 'CommandPalette must handle Escape key');
});

test('Phase 4 Component Architecture: MobileTabBar implements touch targets and safe areas', () => {
  const tabBarPath = path.resolve('src/components/layout/MobileTabBar.jsx');
  const content = fs.readFileSync(tabBarPath, 'utf8');

  assert.ok(content.includes('safe-area-inset-bottom'), 'MobileTabBar must respect safe-area-inset-bottom');
  assert.ok(content.includes('min-h-[48px]'), 'MobileTabBar must provide min 44px (48px) touch targets');
  assert.ok(content.includes("aria-label={t('a11y.mobileBottom')}"), 'MobileTabBar must declare accessible nav landmark');
});

test('navigation holds four groups of working pages, each fully described', () => {
  assert.deepEqual(navConfig.groups.map((g) => g.id), ['accounting', 'intelligence', 'geospatial', 'administration']);
  for (const item of ALL_ITEMS) {
    assert.ok(item.id && item.label && item.labelKey, `${item.id} needs id, label and i18n key`);
    assert.ok(item.keywords?.length, `${item.id} needs search keywords`);
    assert.ok(SOLAR_ICONS[item.icon], `${item.id} icon ${item.icon} must exist in the Solar set`);
    assert.ok(item.route.startsWith('/'), `${item.id} must link to a page`);
    if (item.capability) assert.ok(CAPABILITIES.some((c) => c.id === item.capability), `${item.id} capability`);
  }
});

test('experimental pages state their capability; the ledger sections do not need to', () => {
  assert.equal(routeCapability('/carbon-monitoring'), 'forest_biomass');
  assert.equal(routeCapability('/farmers-ai'), 'crop_diagnosis');
  assert.equal(routeCapability('/platform/esg'), null);
  const layout = fs.readFileSync(path.resolve('src/components/layout/DashboardLayout.jsx'), 'utf8');
  assert.match(layout, /<RouteStatusBanner pathname=\{pathname\} \/>/);
});

test('no menu, search result or source link leads to a taken-down page', () => {
  const retired = Object.keys(RETIRED_ROUTES);
  for (const item of getAllSearchableItems()) assert.ok(!retired.includes(item.route), `${item.id} links to ${item.route}`);
  const offenders = [];
  for (const file of fs.readdirSync('src', { recursive: true })) {
    if (!/\.jsx?$/.test(file) || file.endsWith('retiredRoutes.js') || file.startsWith('app/')) continue;
    const text = fs.readFileSync(path.join('src', file), 'utf8');
    for (const route of retired) if (new RegExp(`['"\`]${route}['"\`?#]`).test(text)) offenders.push(`${file}: ${route}`);
  }
  assert.deepEqual(offenders, []);
});

test('lookup, breadcrumbs and search follow the workspace sections', () => {
  assert.equal(findNavItemByRoute('/platform/esg', 'ledger').id, 'workspace-ledger');
  assert.equal(findNavItemByRoute('/platform/esg').id, 'workspace-overview');
  const crumbs = getBreadcrumbs('/platform/esg', 'factors');
  assert.deepEqual(crumbs.map((c) => c.label), ['Workspace', 'Accounting & governance', 'Emission Factors']);
  assert.equal(crumbs.at(-1).isCurrent, true);
  assert.ok(getAllSearchableItems().find((i) => i.id === 'workspace-copilot').keywords.includes('citations'));
});
