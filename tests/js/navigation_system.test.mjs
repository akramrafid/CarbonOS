import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { 
  navConfig,
  NAV_STATUS,
  findNavItemByRoute,
  routeStatus,
  getAppForPath,
  getBreadcrumbs,
  getAllSearchableItems,
} from '../../src/config/nav.config.js';

import { WORKSPACE_SECTIONS, sectionHref, resolveSection, canOpenSection } from '../../src/config/workspaceSections.js';
import { SOLAR_ICONS } from '../../src/components/ui/solarIcons.generated.js';

const ALL_ITEMS = navConfig.groups.flatMap((group) => group.items.map((item) => ({ ...item, group })));

test('Phase 03 IA: groups follow the enterprise structure and every item is fully described', () => {
  assert.deepEqual(
    navConfig.groups.map((g) => g.id),
    ['accounting', 'intelligence', 'geospatial', 'administration', 'demonstrations', 'field'],
  );
  for (const item of ALL_ITEMS) {
    assert.ok(item.id && item.label && item.labelKey, `${item.id} needs id, label and i18n key`);
    assert.ok(Array.isArray(item.keywords) && item.keywords.length, `${item.id} needs search keywords`);
    assert.ok(SOLAR_ICONS[item.icon], `${item.id} icon ${item.icon} must exist in the Solar set`);
    assert.ok(item.status === 'available' || NAV_STATUS[item.status], `${item.id} has an unknown status`);
    if (item.status === 'planned') assert.equal(item.route, null, `${item.id} is planned, so it must not link anywhere`);
    else assert.ok(item.route.startsWith('/'), `${item.id} route must start with a slash`);
  }
  assert.ok(navConfig.groups.every((g) => navConfig.apps.some((a) => a.id === g.app)), 'every group belongs to an app');
});

test('Phase 03 IA: availability is honest for demonstrations, sandboxes and setup-dependent modules', () => {
  const byId = Object.fromEntries(ALL_ITEMS.map((i) => [i.id, i]));
  assert.equal(byId['saas-dashboard'].status, 'demo');
  assert.equal(byId['marketplace'].status, 'sandbox');
  assert.equal(byId['carbon-registry'].status, 'sandbox');
  assert.equal(byId['climate-atlas'].status, 'needs-setup');
  assert.equal(byId['decarbonization-studio'].status, 'planned');
  // No demonstration route may sit in the accounting group.
  assert.ok(navConfig.groups.find((g) => g.id === 'accounting').items.every((i) => i.status === 'available'));
});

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

test('Phase 03 nav helpers: section-aware lookup, breadcrumbs and app switching', () => {
  const ledger = findNavItemByRoute('/platform/esg', 'ledger');
  assert.equal(ledger.id, 'workspace-ledger');
  assert.equal(ledger.groupTitle, 'Accounting & governance');
  assert.equal(findNavItemByRoute('/platform/esg').id, 'workspace-overview', 'no section means the Command Center');
  assert.equal(findNavItemByRoute('/esg', 'audit').id, 'workspace-audit', 'legacy /esg route keeps working');

  const crumbs = getBreadcrumbs('/platform/esg', 'factors');
  assert.deepEqual(crumbs.map((c) => c.label), ['Workspace', 'Accounting & governance', 'Emission Factors']);
  assert.equal(crumbs[1].route, null, 'group headings are not links');
  assert.equal(crumbs.at(-1).isCurrent, true);

  const mrv = findNavItemByRoute('/platform/mrv-dashboard');
  assert.equal(mrv.groupTitle, 'Geospatial & monitoring');

  assert.equal(getAppForPath('/harvestguard/risk-map'), 'field');
  assert.equal(getAppForPath('/platform/esg'), 'climate');
});

test('Phase 03 nav helpers: search index covers sections, modules and public pages', () => {
  const searchable = getAllSearchableItems();
  assert.ok(searchable.length >= 30, 'Search index must cover workspace, modules and public pages');
  assert.ok(searchable.find((i) => i.route === '/'), 'Search index must include the home page');
  const copilot = searchable.find((i) => i.id === 'workspace-copilot');
  assert.ok(copilot.keywords.includes('citations'));
  const planned = searchable.find((i) => i.status === 'planned');
  assert.equal(planned.route, null, 'planned modules are searchable but not navigable');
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
  assert.ok(content.includes('aria-label="Dashboard navigation"'), 'DashboardSidebar must declare accessible nav landmark');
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
  assert.ok(content.includes('aria-label="Mobile Bottom Navigation"'), 'MobileTabBar must declare accessible nav landmark');
});


test('every non-planned status has a page notice in English and Bangla', async () => {
  const { WORKSPACE_I18N } = await import('../../src/content/workspace/workspaceI18n.js');
  const read = (lang, key) => key.split('.').reduce((node, part) => node?.[part], WORKSPACE_I18N[lang]);
  for (const [status, meta] of Object.entries(NAV_STATUS)) {
    if (status === 'planned') continue;
    assert.ok(meta.notice && meta.noticeKey, `${status} needs a notice`);
    assert.equal(read('en', meta.noticeKey), meta.notice, `${status} English notice matches the config`);
    assert.ok(read('bn', meta.noticeKey), `${status} needs a Bangla notice`);
  }
});

test('registry and marketplace pages are announced as sandboxes on the page', () => {
  assert.equal(findNavItemByRoute('/platform/carbon-registry')?.status, 'sandbox');
  assert.equal(findNavItemByRoute('/platform/marketplace')?.status, 'sandbox');
  assert.equal(NAV_STATUS[findNavItemByRoute('/platform/esg')?.status]?.notice, undefined, 'the workspace itself carries no banner');
  const layout = fs.readFileSync(path.resolve('src/components/layout/DashboardLayout.jsx'), 'utf8');
  assert.match(layout, /<RouteStatusBanner pathname=\{pathname\} \/>/);
});

test('every dashboard page either is the workspace or declares a status with a page notice', () => {
  const root = path.resolve('src/app/(dashboard)');
  const routes = [];
  const walk = (dir) => {
    for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
      const full = path.join(dir, entry.name);
      if (entry.isDirectory()) walk(full);
      else if (entry.name === 'page.jsx') routes.push('/' + path.relative(root, dir).split(path.sep).join('/').replace(/\[[^\]]+\]/g, 'sample'));
    }
  };
  walk(root);
  const workspace = new Set(['/esg', '/platform/esg', '/platform/esg/callback']);
  for (const route of routes) {
    if (workspace.has(route)) continue;
    const status = routeStatus(route);
    assert.ok(NAV_STATUS[status]?.notice, `${route} needs a nav status with a page notice (got ${status})`);
  }
  assert.ok(routes.length > 20, 'the walk found the dashboard pages');
});
