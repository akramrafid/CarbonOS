// The accounting workspace (/platform/esg) is one route whose sections are addressed by `?section=`.
// Plain data: the sidebar, mobile drawer, breadcrumbs, command palette and the workspace itself read it.
// `requires` hides a section from roles the API would refuse; the API still enforces every permission.

export const WORKSPACE_PATH = '/platform/esg';

// `facility` opens a section to people who work at single facilities. Everything else is about the whole organisation.

/** @typedef {'read' | 'operate' | 'write' | 'review' | 'admin' | 'facility_only'} Permission */

export const WORKSPACE_SECTIONS = Object.freeze([
  {
    id: 'overview', panel: 'overview', group: 'accounting', icon: 'chart-square-bold-duotone',
    label: 'Command Center', labelKey: 'workspace.sections.overview',
    summary: 'Inventory totals, review queue, data quality and reporting readiness for one period.',
    keywords: ['overview', 'dashboard', 'command center', 'totals', 'scope 1', 'scope 2', 'scope 3', 'readiness'],
  },
  {
    id: 'ledger', panel: 'ledger', group: 'accounting', icon: 'database-bold-duotone',
    label: 'Carbon Ledger', labelKey: 'workspace.sections.ledger',
    summary: 'Activity records with their evidence, calculation lineage and approval history.',
    keywords: ['ledger', 'activity', 'records', 'approve', 'reject', 'submit', 'correction'],
  },
  {
    id: 'evidence', panel: 'bills', group: 'accounting', facility: true, icon: 'bill-list-bold-duotone',
    label: 'Evidence Vault', labelKey: 'workspace.sections.evidence',
    summary: 'Utility bills and source documents, extracted values and human review.',
    keywords: ['evidence', 'documents', 'bills', 'upload', 'extraction', 'ocr', 'review'],
  },
  {
    id: 'factors', panel: 'factors', group: 'accounting', icon: 'calculator-bold-duotone',
    label: 'Emission Factors', labelKey: 'workspace.sections.factors',
    summary: 'Factor values, sources, validity and dual-control approval.',
    keywords: ['factors', 'emission factor', 'grid', 'approval', 'methodology', 'source'],
  },
  {
    id: 'periods', panel: 'reports', group: 'accounting', icon: 'clock-circle-bold-duotone',
    label: 'Reporting Periods', labelKey: 'workspace.sections.periods',
    summary: 'Calculations, locked snapshots, restatements and exports for each period.',
    keywords: ['period', 'calculation', 'lock', 'snapshot', 'restatement', 'export', 'report'],
  },
  {
    id: 'compliance', panel: 'compliance', group: 'accounting', icon: 'clipboard-check-bold-duotone',
    label: 'Compliance Command Center', labelKey: 'workspace.sections.compliance',
    summary: 'Which requirements may apply, what evidence you have, what is missing and which supplier can provide it.',
    keywords: ['compliance', 'disclosure', 'gri', 'ifrs s2', 'cbam', 'higg', 'bangladesh', 'supplier', 'product footprint', 'ghg protocol', 'boundary', 'framework'],
  },
  {
    id: 'metrics', panel: 'metrics', group: 'accounting', icon: 'checklist-minimalistic-bold-duotone',
    label: 'ESG Metrics', labelKey: 'workspace.sections.metrics',
    summary: 'Environmental, social and governance observations with review.',
    keywords: ['metrics', 'esg', 'social', 'governance', 'observation'],
  },
  {
    id: 'climate', panel: 'climate', group: 'intelligence', icon: 'graph-new-up-bold-duotone',
    capability: 'climate_forecast',
    label: 'Climate Intelligence', labelKey: 'workspace.sections.climate',
    summary: 'Forecasts and unusual records from approved data, each with its range and its limits.',
    keywords: ['forecast', 'estimate', 'prediction', 'anomaly', 'alert', 'unusual', 'climate intelligence', 'monitoring'],
  },
  {
    id: 'decarbonization', panel: 'studio', group: 'intelligence', icon: 'bolt-bold-duotone',
    capability: 'decarbonization_plans',
    label: 'Decarbonization Studio', labelKey: 'workspace.sections.decarbonization',
    summary: 'Which measures lower emissions most for the money, from your approved base year and your own assumptions.',
    keywords: ['decarbonization', 'reduction', 'measures', 'investment', 'budget', 'plan', 'scenario', 'npv', 'payback', 'abatement', 'cost curve', 'solar', 'target'],
  },
  {
    id: 'copilot', panel: 'copilot', group: 'intelligence', icon: 'stars-bold-duotone',
    capability: 'climate_copilot',
    label: 'Climate Copilot', labelKey: 'workspace.sections.copilot',
    summary: 'Read-only answers grounded in your organisation’s documents, with citations.',
    keywords: ['copilot', 'assistant', 'ai', 'ask', 'question', 'rag', 'citations'],
  },
  {
    id: 'supply-chain', panel: 'scope3', group: 'intelligence', icon: 'delivery-bold-duotone',
    label: 'Supply Chain (Scope 3)', labelKey: 'workspace.sections.supplyChain',
    summary: 'Scope 3 value-chain records by category, with review.',
    keywords: ['scope 3', 'supply chain', 'value chain', 'suppliers', 'purchased goods', 'freight'],
  },
  {
    id: 'observatory', panel: 'observatory', group: 'geospatial', icon: 'map-bold-duotone',
    capability: 'satellite_statistics',
    label: 'Earth Observatory', labelKey: 'workspace.sections.observatory',
    summary: 'Dated satellite images of your land, what changed, records from the field, and what is still missing.',
    keywords: ['atlas', 'map', 'gis', 'satellite', 'sentinel', 'landsat', 'copernicus', 'forest', 'mangrove', 'rice', 'field', 'plot', 'dmrv', 'mrv', 'biochar', 'climate atlas'],
  },
  {
    id: 'monitoring', panel: 'monitoring', group: 'geospatial', facility: true, icon: 'cpu-bolt-bold-duotone',
    capability: 'industrial_meters',
    label: 'Industrial Monitoring', labelKey: 'workspace.sections.monitoring',
    summary: 'What the meters of a facility counted, how far it can be used, and what needs a look.',
    keywords: ['meter', 'meters', 'iot', 'sensor', 'energy', 'electricity', 'gas', 'factory', 'machine', 'load curve', 'gateway', 'device', 'incident', 'calibration', 'monitoring'],
  },
  {
    id: 'carbon-projects', panel: 'carbon', group: 'geospatial', facility: true, icon: 'clipboard-check-bold-duotone',
    capability: 'carbon_projects',
    label: 'Carbon Projects', labelKey: 'workspace.sections.carbonProjects',
    summary: 'What a carbon project states, which evidence it has, who reviewed it, and what is still missing.',
    keywords: ['carbon project', 'credit', 'registry', 'methodology', 'baseline', 'additionality', 'permanence', 'leakage', 'double counting', 'verra', 'vcs', 'article 6', 'serial', 'retirement', 'price', 'mrv', 'dossier'],
  },
  {
    id: 'organization', panel: 'setup', group: 'administration', icon: 'buildings-2-bold-duotone',
    label: 'Organization & Facilities', labelKey: 'workspace.sections.organization',
    summary: 'Legal entities, facilities, ownership and reporting periods.',
    keywords: ['organization', 'facilities', 'legal entity', 'ownership', 'setup', 'periods'],
  },
  {
    id: 'team', panel: 'members', group: 'administration', icon: 'users-group-rounded-bold-duotone', requires: 'admin',
    label: 'Team & Permissions', labelKey: 'workspace.sections.team',
    summary: 'Members, roles and invitations.',
    keywords: ['team', 'members', 'roles', 'permissions', 'invite'],
  },
  {
    id: 'audit', panel: 'audit', group: 'administration', icon: 'history-bold-duotone', requires: 'review',
    label: 'Audit Trail', labelKey: 'workspace.sections.audit',
    summary: 'Who changed what, and when.',
    keywords: ['audit', 'trail', 'history', 'events', 'changes'],
  },
  {
    id: 'settings', panel: 'settings', group: 'administration', facility: true, icon: 'settings-bold-duotone',
    label: 'Settings', labelKey: 'workspace.sections.settings',
    summary: 'Your role and permissions, language, theme and session.',
    keywords: ['settings', 'preferences', 'account', 'language', 'theme', 'role'],
  },
]);

export const DEFAULT_SECTION_ID = 'overview';

/** @param {string} id */
export function getSection(id) {
  return WORKSPACE_SECTIONS.find((section) => section.id === id) || null;
}

/**
 * Link to a workspace section, optionally with extra query parameters (e.g. ledger filters).
 * @param {string} id
 * @param {Record<string, string>} [params]
 */
export function sectionHref(id, params = {}) {
  const query = new URLSearchParams(id === DEFAULT_SECTION_ID ? {} : { section: id });
  Object.entries(params).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== '') query.set(key, String(value));
  });
  const qs = query.toString();
  return qs ? `${WORKSPACE_PATH}?${qs}` : WORKSPACE_PATH;
}

/** What a member may do, as the interface reads it. `facility_only` stands for access to single facilities. */
export const permissionsOf = (org, byRole) => [...(byRole[org.role] || []), ...(org.facility_access === 'ASSIGNED' ? ['facility_only'] : [])];

/** True when the role's permissions include what a section requires, and the section exists for people of single facilities. */
export function canOpenSection(section, permissions) {
  if (permissions?.includes('facility_only') && !section?.facility) return false;
  if (!section?.requires) return true;
  return Array.isArray(permissions) && permissions.includes(section.requires);
}

/** The same for an entry of the menu or the search. While no workspace is open the role is unknown, so nothing is hidden. */
export function canFollow(item, permissions) {
  if (!permissions) return true;
  return canOpenSection({ requires: item.requires, facility: item.facility || !item.route?.startsWith(WORKSPACE_PATH) }, permissions);
}

/**
 * Resolve the `?section=` value. Unknown values fall back to the Command Center, so old bookmarks of
 * /platform/esg keep working.
 * @param {string | null | undefined} value
 */
export function resolveSection(value) {
  return getSection(value || DEFAULT_SECTION_ID) || getSection(DEFAULT_SECTION_ID);
}

export function isWorkspacePath(pathname) {
  return pathname === WORKSPACE_PATH;
}
