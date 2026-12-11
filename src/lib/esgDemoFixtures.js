// Client-side benchmark fixtures for zero-friction ESG evaluation.
// Mirrors backend seed_demo_organization() so the workspace is 100% interactive
// even when the remote API is waking up, deploying, or offline.

export const DEMO_ORG_ID = 'org-demo-bangladesh-benchmark';

export function getInitialDemoState() {
  const org = {
    id: DEMO_ORG_ID,
    name: 'Dhaka Apparel Mills Ltd [SAMPLE DATA]',
    is_demo: true,
    role: 'org_owner',
  };

  const entities = [
    {
      id: 'ent-demo-1',
      organization_id: DEMO_ORG_ID,
      name: 'Dhaka Apparel Mills Ltd [SAMPLE DATA]',
      country: 'BD',
      registration_number: 'C-145892/DEMO',
    },
  ];

  const facilities = [
    {
      id: 'fac-demo-1',
      organization_id: DEMO_ORG_ID,
      legal_entity_id: 'ent-demo-1',
      name: 'Savar Spinning Unit 1 [SAMPLE DATA]',
      country: 'BD',
      grid_region: 'BD-NATIONAL-GRID',
      address: 'Plot 42-45, Baipail Industrial Area, Savar, Dhaka',
      operational_control: true,
      equity_share_pct: '100.0000',
    },
  ];

  const periods = [
    {
      id: 'prd-demo-1',
      organization_id: DEMO_ORG_ID,
      name: 'FY2024-25 [SAMPLE DATA]',
      start_date: '2024-07-01',
      end_date: '2025-06-30',
      boundary_method: 'operational_control',
      status: 'OPEN',
      revision: 1,
    },
  ];

  const activityTypes = {
    inventory: [
      { activity_type: 'electricity', scope: '2', canonical_unit: 'kWh', accepted_units: ['kWh', 'MWh'] },
      { activity_type: 'diesel', scope: '1', canonical_unit: 'L', accepted_units: ['L', 'gal'] },
      { activity_type: 'natural_gas', scope: '1', canonical_unit: 'm3', accepted_units: ['m3'] },
      { activity_type: 'petrol', scope: '1', canonical_unit: 'L', accepted_units: ['L'] },
      { activity_type: 'lpg', scope: '1', canonical_unit: 'kg', accepted_units: ['kg'] },
    ],
    memo: [
      { activity_type: 'electricity_export', canonical_unit: 'kWh', accepted_units: ['kWh', 'MWh'] },
      { activity_type: 'onsite_renewable_generation', canonical_unit: 'kWh', accepted_units: ['kWh', 'MWh'] },
    ],
    factor_kinds: {
      'electricity:location': ['grid_average'],
      'electricity:market': ['contractual_instrument', 'supplier_specific', 'residual_mix'],
    },
    methodology_version: '2026.1-offline-sample',
  };

  const factors = [
    {
      id: 'fac-f-1',
      family: 'grid-electricity-bd',
      version: 1,
      activity_type: 'electricity',
      unit: 'kWh',
      kgco2e_per_unit: '0.634000',
      co2e_factor: '0.634000',
      co2_factor: '0.621000',
      ch4_factor: '0.000021',
      n2o_factor: '0.000012',
      method: 'location',
      factor_kind: 'grid_average',
      gwp_basis: 'AR6',
      region: 'BD-NATIONAL-GRID',
      source: 'DEMO PLACEHOLDER (not a published factor)',
      status: 'APPROVED',
      first_approved_by: 'system',
      second_approved_by: 'chief_sustainability_officer',
    },
    {
      id: 'fac-f-2',
      family: 'diesel-combustion-bd',
      version: 1,
      activity_type: 'diesel',
      unit: 'L',
      kgco2e_per_unit: '2.680000',
      co2e_factor: '2.680000',
      co2_factor: '2.660000',
      ch4_factor: '0.000150',
      n2o_factor: '0.000060',
      method: 'direct',
      gwp_basis: 'AR6',
      region: 'GLOBAL',
      source: 'IPCC 2006 Guidelines for National GHG Inventories (Vol 2 Energy, Stationary Combustion)',
      status: 'APPROVED',
      first_approved_by: 'system',
      second_approved_by: 'chief_sustainability_officer',
    },
    {
      id: 'fac-f-3',
      family: 'gas-combustion-bd',
      version: 1,
      activity_type: 'natural_gas',
      unit: 'm3',
      kgco2e_per_unit: '1.980000',
      co2e_factor: '1.980000',
      co2_factor: '1.960000',
      ch4_factor: '0.000120',
      n2o_factor: '0.000040',
      method: 'direct',
      gwp_basis: 'AR6',
      region: 'GLOBAL',
      source: 'Titas Gas Transmission & Distribution Co Ltd — Average Natural Gas Carbon Content',
      status: 'APPROVED',
      first_approved_by: 'system',
      second_approved_by: 'chief_sustainability_officer',
    },
  ];

  const activities = [
    {
      id: 'act-demo-1',
      facility_id: 'fac-demo-1',
      facility_name: 'Savar Spinning Unit 1 [SAMPLE DATA]',
      reporting_period_id: 'prd-demo-1',
      period_id: 'prd-demo-1',
      activity_type: 'electricity',
      scope: 'Scope 2',
      date: '2024-10-15',
      activity_start: '2024-10-01',
      activity_end: '2024-10-31',
      quantity: '32500.0000',
      unit: 'kWh',
      emission_factor_id: 'fac-f-1',
      factor_id: 'fac-f-1',
      co2e_tonnes: '20.6050',
      status: 'APPROVED',
      evidence_ref: 'DPDC-BILL-OCT24-SAVAR',
      created_by: 'demo-user',
      created_by_sub: 'demo-user',
    },
    {
      id: 'act-demo-2',
      facility_id: 'fac-demo-1',
      facility_name: 'Savar Spinning Unit 1 [SAMPLE DATA]',
      reporting_period_id: 'prd-demo-1',
      period_id: 'prd-demo-1',
      activity_type: 'diesel',
      scope: 'Scope 1',
      date: '2024-10-18',
      activity_start: '2024-10-01',
      activity_end: '2024-10-31',
      quantity: '1450.0000',
      unit: 'L',
      emission_factor_id: 'fac-f-2',
      factor_id: 'fac-f-2',
      co2e_tonnes: '3.8860',
      status: 'SUBMITTED',
      evidence_ref: 'PADMA-OIL-INVOICE-84912',
      created_by: 'demo-user',
      created_by_sub: 'demo-user',
    },
    {
      id: 'act-demo-3',
      facility_id: 'fac-demo-1',
      facility_name: 'Savar Spinning Unit 1 [SAMPLE DATA]',
      reporting_period_id: 'prd-demo-1',
      period_id: 'prd-demo-1',
      activity_type: 'natural_gas',
      scope: 'Scope 1',
      date: '2024-10-22',
      activity_start: '2024-10-01',
      activity_end: '2024-10-31',
      quantity: '4200.0000',
      unit: 'm3',
      emission_factor_id: 'fac-f-3',
      factor_id: 'fac-f-3',
      co2e_tonnes: '8.3160',
      status: 'DRAFT',
      evidence_ref: 'TITAS-BILL-OCT24',
      created_by: 'demo-user',
      created_by_sub: 'demo-user',
    },
  ];

  const metricDefs = [
    { metric_key: 'water_withdrawal_m3', code: 'WAT-01', name: 'Total Fresh Water Withdrawal', pillar: 'E', unit: 'm3', kind: 'number', dimensions: { source: ['municipal', 'groundwater', 'rainwater'] }, sensitive: false, description: 'Total municipal and groundwater withdrawn across industrial operations.' },
    { metric_key: 'waste_diverted_tonnes', code: 'WST-01', name: 'Solid Waste Diverted from Landfill', pillar: 'E', unit: 'tonnes', kind: 'number', dimensions: {}, sensitive: false, description: 'Fabric offcuts and packaging recycled through authorized processors.' },
    { metric_key: 'workforce_female_pct', code: 'SOC-DIV', name: 'Female Workforce Ratio', pillar: 'S', unit: '%', kind: 'percent', dimensions: { level: ['production', 'supervisory', 'management'] }, sensitive: true, description: 'Proportion of women in total factory workforce and floor operations.' },
    { metric_key: 'ltifr_rate', code: 'SOC-SAF', name: 'Lost Time Injury Frequency Rate (LTIFR)', pillar: 'S', unit: 'rate', kind: 'number', dimensions: {}, sensitive: false, description: 'Work-related injuries resulting in lost work days per 1,000,000 hours.' },
    { metric_key: 'anticorruption_training_pct', code: 'GOV-POL', name: 'Anti-Corruption Code Training', pillar: 'G', unit: '%', kind: 'percent', dimensions: {}, sensitive: false, description: 'Percentage of procurement staff trained on formal anti-bribery policies.' },
    { metric_key: 'board_esg_oversight', code: 'GOV-BRD', name: 'Board Climate & ESG Oversight Charter', pillar: 'G', unit: 'bool', kind: 'boolean', dimensions: {}, sensitive: false, description: 'Whether board-level committee reviews GHG inventory and climate risks.' },
  ];

  const metrics = [
    { id: 'met-1', period_id: 'prd-demo-1', metric_key: 'water_withdrawal_m3', code: 'WAT-01', pillar: 'E', facility_id: 'fac-demo-1', dimensions: { source: 'groundwater' }, value: '1850.0', unit: 'm3', evidence_ref: 'WASA-MTR-2025-04', status: 'APPROVED', created_by: 'demo-user', comment: 'Deep tube well extraction with approved extraction meter.' },
    { id: 'met-2', period_id: 'prd-demo-1', metric_key: 'waste_diverted_tonnes', code: 'WST-01', pillar: 'E', facility_id: 'fac-demo-1', dimensions: {}, value: '42.8', unit: 'tonnes', evidence_ref: 'RECYCLE-LOG-FY25', status: 'SUBMITTED', created_by: 'demo-user', comment: 'Verified offcut bales transferred to local cotton recycler.' },
    { id: 'met-3', period_id: 'prd-demo-1', metric_key: 'workforce_female_pct', code: 'SOC-DIV', pillar: 'S', facility_id: 'fac-demo-1', dimensions: { level: 'production' }, value: '64.5', unit: '%', evidence_ref: 'HR-AGG-FY25', status: 'APPROVED', created_by: 'demo-user', comment: 'Savar factory aggregated payroll demographic breakdown.' },
    { id: 'met-4', period_id: 'prd-demo-1', metric_key: 'ltifr_rate', code: 'SOC-SAF', pillar: 'S', facility_id: null, dimensions: {}, value: '0.0', unit: 'rate', evidence_ref: 'EHS-REG-FY25', status: 'APPROVED', created_by: 'demo-user', comment: 'Zero lost time incidents recorded during reporting period.' },
    { id: 'met-5', period_id: 'prd-demo-1', metric_key: 'anticorruption_training_pct', code: 'GOV-POL', pillar: 'G', facility_id: null, dimensions: {}, value: '100.0', unit: '%', evidence_ref: 'GOV-TRAIN-2025', status: 'APPROVED', created_by: 'demo-user', comment: 'All procurement and logistics personnel signed ethics compliance.' },
  ];

  const frameworks = [
    { framework: 'GRI', id: 'GRI', name: 'GRI Universal & Topic Standards (305)', version: '2021' },
    { framework: 'IFRS_S2', id: 'IFRS_S2', name: 'IFRS S2 Climate-related Disclosures', version: '2023' },
    { framework: 'ESRS', id: 'ESRS', name: 'ESRS E1 Climate Change (CSRD)', version: '2024' },
    { framework: 'BANGLADESH_BANK', id: 'BANGLADESH_BANK', name: 'Bangladesh Bank Sustainable Finance Policy', version: '2020' },
  ];

  const buildDisclosureReport = (framework, templateVersion, materialityPerspective, requirements) => {
    const counts = requirements.reduce((acc, q) => {
      acc[q.status] = (acc[q.status] || 0) + 1;
      return acc;
    }, {});
    return {
      framework,
      period_id: 'prd-demo-1',
      period_name: 'FY2024-25 [SAMPLE DATA]',
      template_version: templateVersion,
      materiality_perspective: materialityPerspective,
      counts,
      all_requirements_addressed: requirements.every((q) => q.missing.length === 0 && ['APPROVED', 'PUBLISHED', 'NOT_APPLICABLE'].includes(q.response_status)),
      requirements,
      total_emissions_tco2e: '36.9570',
    };
  };

  const disclosures = {
    GRI: buildDisclosureReport('GRI', 'GRI-2021-demo', 'Impact', [
      {
        ref: 'GRI 305-1',
        title: 'Direct (Scope 1) GHG emissions',
        status: 'READY_FOR_REVIEW',
        response_status: 'APPROVED',
        data_status: 'CALCULATED',
        missing: [],
        evidence: { scope1_tco2e: '12.2020 tCO2e (approved run)' },
        narrative: 'Stationary combustion across natural gas boilers and backup diesel generator at Savar Unit 1 (sample fixture).',
        applicability_rationale: null,
        updated_by: 'demo-user',
      },
      {
        ref: 'GRI 305-2',
        title: 'Energy indirect (Scope 2) GHG emissions',
        status: 'READY_FOR_REVIEW',
        response_status: 'IN_REVIEW',
        data_status: 'CALCULATED',
        missing: [],
        evidence: { scope2_location_tco2e: '20.6050 tCO2e (DPDC grid)' },
        narrative: 'Location-based Scope 2 electricity calculated from monthly DPDC HT utility invoices.',
        applicability_rationale: null,
        updated_by: 'demo-user',
      },
      {
        ref: 'GRI 305-3',
        title: 'Other indirect (Scope 3) GHG emissions',
        status: 'GAP',
        response_status: 'DRAFT',
        data_status: 'PARTIAL',
        missing: ['Cat 1 Purchased Goods supplier-specific factors pending review'],
        evidence: { scope3_tco2e: '4.1500 tCO2e (upstream freight)' },
        narrative: 'Upstream cotton transport from Chattogram Port captured; Tier-1 mill factors in progress.',
        applicability_rationale: null,
        updated_by: 'demo-user',
      },
      {
        ref: 'GRI 303-3',
        title: 'Water withdrawal by source',
        status: 'READY_FOR_REVIEW',
        response_status: 'APPROVED',
        data_status: 'OBSERVED',
        missing: [],
        evidence: { water_withdrawal_m3: ['1850.0 m3'] },
        narrative: 'Metered groundwater extraction logged for Savar dyeing and finishing operations.',
        applicability_rationale: null,
        updated_by: 'demo-user',
      },
    ]),
    IFRS_S2: buildDisclosureReport('IFRS_S2', 'IFRS-S2-2023-demo', 'Financial', [
      {
        ref: 'IFRS S2.29(a)',
        title: 'Absolute gross Scope 1, 2, and 3 GHG emissions',
        status: 'READY_FOR_REVIEW',
        response_status: 'APPROVED',
        data_status: 'CALCULATED',
        missing: [],
        evidence: { total_tco2e: '36.9570 tCO2e (Scope 1–3)' },
        narrative: 'Calculated deterministically under GHG Protocol Corporate Standard operational control boundary.',
        applicability_rationale: null,
        updated_by: 'demo-user',
      },
      {
        ref: 'IFRS S2.29(g)',
        title: 'Climate-related transition targets & internal carbon price',
        status: 'GAP',
        response_status: 'DRAFT',
        data_status: 'NARRATIVE_ONLY',
        missing: ['Board-approved transition plan baseline year not yet attached'],
        evidence: {},
        narrative: 'Draft target to reduce Scope 2 grid intensity via rooftop solar net-metering.',
        applicability_rationale: null,
        updated_by: 'demo-user',
      },
    ]),
    ESRS: buildDisclosureReport('ESRS', 'ESRS-E1-2024-demo', 'Double', [
      {
        ref: 'ESRS E1-6',
        title: 'Gross Scopes 1, 2, 3 and Total GHG emissions',
        status: 'READY_FOR_REVIEW',
        response_status: 'IN_REVIEW',
        data_status: 'CALCULATED',
        missing: [],
        evidence: { total_tco2e: '36.9570 tCO2e' },
        narrative: 'Location-based Scope 2 and stationary combustion Scope 1 compiled with invoice lineage.',
        applicability_rationale: null,
        updated_by: 'demo-user',
      },
      {
        ref: 'ESRS E1-1',
        title: 'Transition plan for climate change mitigation',
        status: 'GAP',
        response_status: 'NOT_STARTED',
        data_status: 'NARRATIVE_ONLY',
        missing: ['Locked CapEx abatement schedule required'],
        evidence: {},
        narrative: null,
        applicability_rationale: null,
        updated_by: null,
      },
    ]),
    BANGLADESH_BANK: buildDisclosureReport('BANGLADESH_BANK', 'BB-SFP-2020-demo', 'Regulatory', [
      {
        ref: 'SF-E1',
        title: 'Energy Efficiency and Carbon Footprint',
        status: 'READY_FOR_REVIEW',
        response_status: 'APPROVED',
        data_status: 'CALCULATED',
        missing: [],
        evidence: { direct_and_grid_tco2e: '32.8070 tCO2e' },
        narrative: 'Direct boiler/generator combustion and DPDC electricity consumption verified internally.',
        applicability_rationale: null,
        updated_by: 'demo-user',
      },
      {
        ref: 'SF-S1',
        title: 'Occupational Health and Safety Compliance',
        status: 'READY_FOR_REVIEW',
        response_status: 'APPROVED',
        data_status: 'OBSERVED',
        missing: [],
        evidence: { ltifr_rate: ['0.0 rate'] },
        narrative: 'Zero reportable lost-time injury incidents across reporting period.',
        applicability_rationale: null,
        updated_by: 'demo-user',
      },
    ]),
  };

  const calculations = [
    {
      id: 'calc-demo-1',
      reporting_period_id: 'prd-demo-1',
      status: 'COMPLETED',
      created_at: new Date(Date.now() - 3600000).toISOString(),
      summary: {
        scope1_tco2e: '12.2020',
        scope2_tco2e: '20.6050',
        scope3_tco2e: '4.1500',
        total_tco2e: '36.9570',
      },
      lines: [
        { activity_id: 'act-demo-1', scope: 'Scope 2', factor_applied: '0.634000 kgCO2e/kWh', co2e_tonnes: '20.6050' },
        { activity_id: 'act-demo-2', scope: 'Scope 1', factor_applied: '2.680000 kgCO2e/litres', co2e_tonnes: '3.8860' },
        { activity_id: 'act-demo-3', scope: 'Scope 1', factor_applied: '1.980000 kgCO2e/m3', co2e_tonnes: '8.3160' },
      ],
    },
  ];

  const members = [
    { id: 'mem-1', user_sub: 'demo-user', role: 'org_owner', email: 'submitter@demo.carbonos.io', name: 'Demo Submitter (Owner)' },
    { id: 'mem-2', user_sub: 'demo-user-reviewer', role: 'auditor', email: 'auditor@demo.carbonos.io', name: 'Demo Auditor (Reviewer)' },
  ];

  const auditEvents = [
    {
      id: 'aud-1',
      created_at: new Date(Date.now() - 7200000).toISOString(),
      timestamp: new Date(Date.now() - 7200000).toISOString(),
      actor_sub: 'system',
      action: 'TENANT_SEEDED',
      entity_type: 'organization',
      resource_type: 'organization',
      resource_id: DEMO_ORG_ID,
      data: { note: 'Initial benchmark demo tenant provisioned with Bangladesh garments data.' },
      details: 'Initial benchmark demo tenant provisioned with Bangladesh garments data.',
    },
    {
      id: 'aud-2',
      created_at: new Date(Date.now() - 5400000).toISOString(),
      timestamp: new Date(Date.now() - 5400000).toISOString(),
      actor_sub: 'demo-user',
      action: 'ACTIVITY_RECORDED',
      entity_type: 'activity',
      resource_type: 'activity',
      resource_id: 'act-demo-1',
      data: { quantity: 32500, unit: 'kWh', source: 'DPDC grid electricity' },
      details: 'Logged 32,500 kWh electricity consumption from DPDC grid.',
    },
    {
      id: 'aud-3',
      created_at: new Date(Date.now() - 3600000).toISOString(),
      timestamp: new Date(Date.now() - 3600000).toISOString(),
      actor_sub: 'demo-user',
      action: 'CALCULATION_RUN',
      entity_type: 'calculation',
      resource_type: 'calculation',
      resource_id: 'calc-demo-1',
      data: { total_tco2e: '36.9570', status: 'COMPLETED' },
      details: 'Executed GHG emissions calculation engine; produced 36.9570 tCO2e total.',
    },
  ];

  const snapshots = [
    {
      id: 'snap-demo-1',
      period_id: 'prd-demo-1',
      created_at: new Date(Date.now() - 1800000).toISOString(),
      summary: {
        scope1_tco2e: '12.2020',
        scope2_tco2e: '20.6050',
        scope3_tco2e: '4.1500',
        total_tco2e: '36.9570',
      },
      sha256: '9f83a45c61234bde77890a1bcdef9823456789abcdef0123456789abcdef0123',
    },
  ];

  const invitations = [];

  return {
    org,
    entities,
    facilities,
    periods,
    activityTypes,
    factors,
    activities,
    metricDefs,
    metrics,
    frameworks,
    disclosures,
    calculations,
    snapshots,
    members,
    invitations,
    auditEvents,
  };
}
