// Lazily loaded offline demo mock router + Bangladesh benchmark fixtures.
// Imported dynamically by esgApi.js ONLY when an explicit demo-offline-* session is active.
import { DEMO_ORG_ID, getInitialDemoState } from './esgDemoFixtures.js';

let offlineStore = null;

export function resetOfflineStoreState() {
  offlineStore = null;
}

function mockResponse(data, status = 200, headers = {}) {
  const isString = typeof data === 'string';
  const textBody = isString ? data : JSON.stringify(data);
  return {
    ok: status >= 200 && status < 300,
    status,
    headers: {
      get: (headerName) => {
        const lower = headerName.toLowerCase();
        for (const [k, v] of Object.entries(headers)) {
          if (k.toLowerCase() === lower) return v;
        }
        if (lower === 'content-type') return isString ? 'text/csv' : 'application/json';
        return null;
      },
    },
    json: async () => (isString ? (data ? JSON.parse(data) : null) : data),
    text: async () => textBody,
    blob: async () => new Blob([textBody], { type: isString ? 'text/csv' : 'application/json' }),
  };
}

export function handleOfflineRequest(path, options = {}, session = {}) {
  if (!offlineStore) offlineStore = getInitialDemoState();
  const method = (options.method || 'GET').toUpperCase();
  const url = new URL(path, 'http://localhost');
  const pathname = url.pathname;
  const searchParams = url.searchParams;

  let body = options.body;
  if (typeof body === 'string') {
    try {
      body = JSON.parse(body);
    } catch {
      /* non-JSON body string */
    }
  }

  const isReviewer = Boolean(session.token && session.token.includes('reviewer'));

  // 1. Organizations
  if (pathname === '/api/esg/organizations') {
    if (method === 'GET') {
      return mockResponse([offlineStore.org]);
    }
    if (method === 'POST') {
      const newOrg = {
        id: `org-${Date.now()}`,
        name: body?.name || 'New Organization',
        is_demo: Boolean(body?.is_demo),
        role: 'org_owner',
      };
      return mockResponse(newOrg, 201);
    }
  }

  // 2. Current User Profile
  if (pathname === '/api/esg/me') {
    const sub = isReviewer ? 'demo-user-reviewer' : 'demo-user';
    return mockResponse({
      id: sub,
      sub,
      verified_email: isReviewer ? 'auditor@demo.carbonos.io' : 'submitter@demo.carbonos.io',
      email: isReviewer ? 'auditor@demo.carbonos.io' : 'submitter@demo.carbonos.io',
      name: isReviewer ? 'Demo Auditor (Reviewer)' : 'Demo Submitter (Owner)',
      role: isReviewer ? 'auditor' : 'org_owner',
      is_platform_operator: false,
      organization_id: session.organizationId || DEMO_ORG_ID,
    });
  }

  // 3. Activity Types
  if (pathname === '/api/esg/activity-types') {
    return mockResponse(offlineStore.activityTypes);
  }

  // 4. Reporting Periods
  if (pathname === '/api/esg/periods') {
    if (method === 'GET') {
      return mockResponse({ items: offlineStore.periods, total: offlineStore.periods.length });
    }
    if (method === 'POST') {
      const newPrd = {
        id: `prd-${Date.now()}`,
        organization_id: session.organizationId || DEMO_ORG_ID,
        name: body?.name || 'Reporting Period',
        start_date: body?.start_date || '2024-07-01',
        end_date: body?.end_date || '2025-06-30',
        boundary_method: body?.boundary_method || 'operational_control',
        status: 'OPEN',
        revision: 1,
      };
      offlineStore.periods.push(newPrd);
      return mockResponse(newPrd, 201);
    }
  }

  // 5. Period Calculations & Lock/Restate
  if (/^\/api\/esg\/periods\/([^/]+)\/calculate$/.test(pathname)) {
    const prdId = RegExp.$1;
    const calc = {
      id: `calc-${Date.now()}`,
      reporting_period_id: prdId,
      status: 'COMPLETED',
      created_at: new Date().toISOString(),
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
    };
    offlineStore.calculations.unshift(calc);
    return mockResponse(calc, 201);
  }

  if (/^\/api\/esg\/periods\/([^/]+)\/calculations$/.test(pathname)) {
    return mockResponse({ items: offlineStore.calculations, total: offlineStore.calculations.length });
  }

  if (/^\/api\/esg\/calculations\/([^/]+)$/.test(pathname)) {
    const calcId = RegExp.$1;
    const found = offlineStore.calculations.find((c) => c.id === calcId) || offlineStore.calculations[0];
    return mockResponse(found);
  }

  if (/^\/api\/esg\/periods\/([^/]+)\/lock$/.test(pathname)) {
    const prdId = RegExp.$1;
    const p = offlineStore.periods.find((x) => x.id === prdId);
    if (p) p.status = 'LOCKED';
    const snap = {
      id: `snap-${Date.now()}`,
      period_id: prdId,
      created_at: new Date().toISOString(),
      summary: offlineStore.calculations[0]?.summary || {
        scope1_tco2e: '0',
        scope2_tco2e: '0',
        scope3_tco2e: '0',
        total_tco2e: '0',
      },
      sha256: '9f83a45c61234bde77890a1bcdef9823456789abcdef0123456789abcdef0123',
    };
    offlineStore.snapshots.unshift(snap);
    return mockResponse({ message: 'Period locked and immutable snapshot sealed.', snapshot_id: snap.id });
  }

  if (/^\/api\/esg\/periods\/([^/]+)\/restate$/.test(pathname)) {
    const prdId = RegExp.$1;
    const p = offlineStore.periods.find((x) => x.id === prdId);
    if (p) {
      p.status = 'REOPENED';
      p.revision = (p.revision || 1) + 1;
    }
    return mockResponse({ message: 'Period restated and reopened for adjustment.', period: p });
  }

  if (/^\/api\/esg\/periods\/([^/]+)\/snapshots$/.test(pathname)) {
    const prdId = RegExp.$1;
    const snaps = offlineStore.snapshots.filter((s) => s.period_id === prdId);
    return mockResponse({ items: snaps, total: snaps.length });
  }

  if (/^\/api\/esg\/snapshots\/([^/]+)\/export$/.test(pathname)) {
    const csv = `Period,Scope,Source,CO2e_Tonnes,Methodology,Assurance_Level\nFY2024-25,Scope 1,Stationary Combustion - Natural Gas Boiler,8.3160,GHG Protocol Corporate Standard,Not Assured (Demo)\nFY2024-25,Scope 1,Stationary Combustion - Diesel Generator,3.8860,IPCC 2006,Not Assured (Demo)\nFY2024-25,Scope 2,Location-based Grid (DPDC),20.6050,Demo placeholder grid factor (not published),Not Assured (Demo)\nFY2024-25,Scope 3,Upstream Freight Transport,4.1500,Distance-based Logistics,Not Assured (Demo)\nTOTAL,,,36.9570,,\n`;
    return mockResponse(csv, 200, { 'X-Content-SHA256': '9f83a45c61234bde77890a1bcdef9823456789abcdef0123456789abcdef0123' });
  }

  // 6. Facilities
  if (pathname === '/api/esg/facilities') {
    if (method === 'GET') {
      return mockResponse({ items: offlineStore.facilities, total: offlineStore.facilities.length });
    }
    if (method === 'POST') {
      const fac = {
        id: `fac-${Date.now()}`,
        organization_id: session.organizationId || DEMO_ORG_ID,
        legal_entity_id: body?.legal_entity_id || 'ent-demo-1',
        name: body?.name || 'New Facility',
        country: body?.country || 'BD',
        grid_region: body?.grid_region || 'BD-NATIONAL-GRID',
        address: body?.address || '',
        operational_control: body?.operational_control ?? true,
        equity_share_pct: body?.equity_share_pct || '100.0000',
      };
      offlineStore.facilities.push(fac);
      return mockResponse(fac, 201);
    }
  }

  // 7. Legal Entities
  if (pathname === '/api/esg/legal-entities') {
    if (method === 'GET') {
      return mockResponse({ items: offlineStore.entities, total: offlineStore.entities.length });
    }
    if (method === 'POST') {
      const ent = {
        id: `ent-${Date.now()}`,
        organization_id: session.organizationId || DEMO_ORG_ID,
        name: body?.name || 'New Entity',
        country: body?.country || 'BD',
        registration_number: body?.registration_number || '',
      };
      offlineStore.entities.push(ent);
      return mockResponse(ent, 201);
    }
  }

  // 8. Emission Factors
  if (pathname === '/api/esg/factors' || pathname === '/api/esg/emission-factors') {
    if (method === 'GET') {
      return mockResponse({ items: offlineStore.factors, total: offlineStore.factors.length });
    }
    if (method === 'POST') {
      const rate = String(body?.kgco2e_per_unit || body?.co2e_factor || '1.000000');
      const factor = {
        id: `fac-${Date.now()}`,
        family: body?.family || 'custom-factor',
        version: 1,
        activity_type: body?.activity_type || 'electricity',
        unit: body?.unit || 'kWh',
        kgco2e_per_unit: rate,
        co2e_factor: rate,
        co2_factor: String(body?.co2_factor || rate),
        ch4_factor: String(body?.ch4_factor || '0.000000'),
        n2o_factor: String(body?.n2o_factor || '0.000000'),
        method: body?.method || 'location',
        gwp_basis: body?.gwp_basis || 'AR6',
        region: body?.region || 'BD-NATIONAL-GRID',
        source: body?.source || 'Custom factor entry',
        status: 'DRAFT',
        created_by: 'demo-user',
        first_approved_by: 'demo-user',
        second_approved_by: '',
      };
      offlineStore.factors.unshift(factor);
      return mockResponse(factor, 201);
    }
  }

  if (/^\/api\/esg\/factors\/([^/]+)\/approve$/.test(pathname)) {
    const factorId = RegExp.$1;
    const f = offlineStore.factors.find((x) => x.id === factorId);
    if (f) {
      f.status = 'APPROVED';
      f.second_approved_by = 'auditor';
    }
    return mockResponse(f || { message: 'Approved' });
  }

  // 9. Activity Ledger
  if (pathname === '/api/esg/activities') {
    if (method === 'GET') {
      const pId = searchParams.get('period_id');
      const items = pId ? offlineStore.activities.filter((a) => (a.reporting_period_id || a.period_id) === pId) : offlineStore.activities;
      return mockResponse({ items, total: items.length });
    }
    if (method === 'POST') {
      const fac = offlineStore.facilities.find((f) => f.id === body?.facility_id);
      const act = {
        id: `act-${Date.now()}`,
        facility_id: body?.facility_id || 'fac-demo-1',
        facility_name: fac?.name || 'Savar Spinning Unit 1 [SAMPLE DATA]',
        reporting_period_id: body?.period_id || body?.reporting_period_id || 'prd-demo-1',
        period_id: body?.period_id || body?.reporting_period_id || 'prd-demo-1',
        activity_type: body?.activity_type || 'electricity',
        scope: body?.scope || 'Scope 2',
        date: body?.date || new Date().toISOString().slice(0, 10),
        activity_start: body?.activity_start || '2024-10-01',
        activity_end: body?.activity_end || '2024-10-31',
        quantity: String(body?.quantity || '1000'),
        unit: body?.unit || 'kWh',
        emission_factor_id: body?.factor_id || body?.emission_factor_id || 'fac-f-1',
        factor_id: body?.factor_id || body?.emission_factor_id || 'fac-f-1',
        co2e_tonnes: ((Number(body?.quantity || 1000) * 0.634) / 1000).toFixed(4),
        status: 'DRAFT',
        evidence_ref: body?.evidence_ref || 'MANUAL-ENTRY',
        created_by: 'demo-user',
        created_by_sub: 'demo-user',
      };
      offlineStore.activities.unshift(act);
      return mockResponse(act, 201);
    }
  }

  if (/^\/api\/esg\/activities\/([^/]+)\/(submit|approve|reject)$/.test(pathname)) {
    const actId = RegExp.$1;
    const verb = RegExp.$2;
    const act = offlineStore.activities.find((a) => a.id === actId);
    if (act) {
      act.status = verb === 'submit' ? 'SUBMITTED' : verb === 'approve' ? 'APPROVED' : 'REJECTED';
    }
    return mockResponse(act || { message: 'Updated' });
  }

  // 10. OCR / Footprint & Utility Extraction
  if (pathname === '/api/esg/extract-footprint' || pathname === '/api/esg/extract-utility') {
    return mockResponse({
      scope: 'Scope 2',
      activity_type: 'electricity_grid',
      quantity: '15420.5000',
      unit: 'kWh',
      date: new Date().toISOString().slice(0, 10),
      evidence_ref: 'DPDC-OCR-EXTRACT-SAVAR',
      facility_id: 'fac-demo-1',
      confidence: 0.95,
      summary: 'Extracted 15,420.50 kWh from DPDC utility billing statement for Savar facility.',
      items: [
        {
          activity_type: 'electricity_grid',
          quantity: 15420.5,
          unit: 'kWh',
          cost_bdt: 146494.75,
          meter_number: 'DPDC-SAVAR-9921',
          billing_period: 'Oct 2024',
        },
      ],
    });
  }

  // 11. E/S/G Metrics & Definitions
  if (pathname === '/api/esg/metric-definitions') {
    return mockResponse(offlineStore.metricDefs);
  }

  if (pathname === '/api/esg/metrics') {
    if (method === 'GET') {
      const pillar = searchParams.get('pillar');
      const pId = searchParams.get('period_id');
      let items = offlineStore.metrics;
      if (pId) items = items.filter((m) => m.period_id === pId);
      if (pillar) items = items.filter((m) => m.pillar === pillar);
      return mockResponse({ items, total: items.length });
    }
    if (method === 'POST') {
      const def = offlineStore.metricDefs.find((d) => d.metric_key === body?.metric_key) || offlineStore.metricDefs[0];
      const met = {
        id: `met-${Date.now()}`,
        period_id: body?.period_id || 'prd-demo-1',
        metric_key: body?.metric_key || def?.metric_key || 'water_withdrawal_m3',
        code: body?.code || body?.metric_key || def?.code || 'WAT-01',
        pillar: body?.pillar || def?.pillar || 'E',
        facility_id: body?.facility_id || null,
        dimensions: body?.dimensions || {},
        value: String(body?.value ?? '0'),
        unit: body?.unit || def?.unit || 'm3',
        evidence_ref: body?.evidence_ref || '',
        status: 'DRAFT',
        created_by: isReviewer ? 'demo-user-reviewer' : 'demo-user',
        comment: body?.comment || '',
      };
      offlineStore.metrics.unshift(met);
      return mockResponse(met, 201);
    }
  }

  if (/^\/api\/esg\/metrics\/([^/]+)\/(submit|approve|reject)$/.test(pathname)) {
    const metId = RegExp.$1;
    const verb = RegExp.$2;
    const met = offlineStore.metrics.find((m) => m.id === metId);
    if (met) {
      met.status = verb === 'submit' ? 'SUBMITTED' : verb === 'approve' ? 'APPROVED' : 'REJECTED';
    }
    return mockResponse(met || { message: 'Updated' });
  }

  // 12. Disclosure Frameworks
  if (pathname === '/api/esg/disclosure-frameworks') {
    return mockResponse(offlineStore.frameworks);
  }

  if (/^\/api\/esg\/periods\/([^/]+)\/disclosures\/([^/]+)$/.test(pathname)) {
    const fw = RegExp.$2;
    const format = searchParams.get('format');
    if (format === 'csv') {
      const csv = `Framework,Period,Section,Metric,Value,Status\n${fw},FY2024-25,Scope 1,Direct GHG Emissions,12.2020 tCO2e,Computed\n${fw},FY2024-25,Scope 2,Location-based Grid,20.6050 tCO2e,Computed\n${fw},FY2024-25,Scope 3,Upstream Freight,4.1500 tCO2e,Computed\n${fw},FY2024-25,Total,Gross Emissions,36.9570 tCO2e,Computed\n`;
      return mockResponse(csv, 200, { 'X-Content-SHA256': '9f83a45c61234bde77890a1bcdef9823456789abcdef0123456789abcdef0123' });
    }
    const data =
      offlineStore.disclosures[fw] ||
      offlineStore.disclosures[fw.toUpperCase()] ||
      offlineStore.disclosures[fw.toLowerCase()] ||
      offlineStore.disclosures.GRI;
    return mockResponse(data);
  }

  if (/^\/api\/esg\/periods\/([^/]+)\/disclosures\/([^/]+)\/([^/]+)(?:\/(approve|publish))?$/.test(pathname)) {
    return mockResponse({ message: 'Disclosure updated.' });
  }

  // 13. Members & Invitations
  if (pathname === '/api/esg/members') {
    return mockResponse(offlineStore.members);
  }

  if (/^\/api\/esg\/members\/([^/]+)$/.test(pathname)) {
    const mId = RegExp.$1;
    if (method === 'PATCH') {
      const m = offlineStore.members.find((x) => x.id === mId);
      if (m && body?.role) m.role = body.role;
      return mockResponse(m || { message: 'Updated' });
    }
    if (method === 'DELETE') {
      offlineStore.members = offlineStore.members.filter((x) => x.id !== mId);
      return mockResponse(null, 204);
    }
  }

  if (pathname === '/api/esg/invitations') {
    if (method === 'GET') {
      return mockResponse(offlineStore.invitations);
    }
    if (method === 'POST') {
      const inv = {
        id: `inv-${Date.now()}`,
        email: body?.email || 'collaborator@example.com',
        role: body?.role || 'data_contributor',
        token: `demo-invite-${Date.now()}`,
        expires_at: new Date(Date.now() + 7 * 86400000).toISOString(),
        accepted_at: null,
        revoked_at: null,
        created_at: new Date().toISOString(),
      };
      offlineStore.invitations.push(inv);
      return mockResponse(inv, 201);
    }
  }

  if (/^\/api\/esg\/invitations\/([^/]+)$/.test(pathname)) {
    const invId = RegExp.$1;
    offlineStore.invitations = offlineStore.invitations.filter((x) => x.id !== invId);
    return mockResponse(null, 204);
  }

  if (pathname === '/api/esg/invitations/accept') {
    return mockResponse({ organization_name: 'Dhaka Apparel Mills Ltd [SAMPLE DATA]', role: 'data_contributor' });
  }

  // 14. Audit Events
  if (pathname === '/api/esg/audit-events') {
    return mockResponse({ items: offlineStore.auditEvents, total: offlineStore.auditEvents.length });
  }

  // 15. Indexed Evidence Documents, Chunks, RAG Query & Extraction Benchmark
  if (pathname === '/api/esg/documents') {
    const docs = offlineStore.documents || [
      {
        id: 'doc-demo-policy',
        filename: 'factory-policy-demo.txt',
        corpus: 'tenant_docs',
        chunk_count: 1,
        file_size: 349,
        created_at: new Date().toISOString(),
        meta_info: { source_status: 'UNREVIEWED' },
      },
      {
        id: 'doc-demo-grid',
        filename: 'bd_grid_methodology.md',
        corpus: 'regulatory',
        chunk_count: 1,
        file_size: 1240,
        created_at: new Date().toISOString(),
        meta_info: { source_status: 'SUMMARY_ONLY' },
      },
    ];
    return mockResponse(docs);
  }

  if (/^\/api\/esg\/documents\/([^/]+)\/chunks\/([^/]+)$/.test(pathname)) {
    const docId = RegExp.$1;
    const chunkId = RegExp.$2;
    const content = docId === 'doc-demo-grid'
      ? 'Bangladesh national grid emission factor methodology reference for Scope 2 location-based reporting under GHG Protocol.'
      : 'Synthetic boiler inspection policy: inspect facility steam boilers every 12 months and archive Titas meter calibration logs.';
    return mockResponse({
      document_id: docId,
      chunk_id: chunkId,
      source: docId === 'doc-demo-grid' ? 'bd_grid_methodology.md' : 'factory-policy-demo.txt',
      corpus: docId === 'doc-demo-grid' ? 'regulatory' : 'tenant_docs',
      page: 1,
      section: 'Corpus passage preview',
      source_status: 'UNREVIEWED',
      content,
      content_sha256: '4a7f2c90b1d4e33159b8c78a1243ef11092a3b4c5d6e7f8091a2b3c4d5e6f708',
      document_sha256: '8b1d4e33159b8c78a1243ef11092a3b4c5d6e7f8091a2b3c4d5e6f7084a7f2c90',
    });
  }

  if (pathname === '/api/esg/ingest') {
    const uploadedDoc = {
      document_id: `doc-demo-${Date.now()}`,
      filename: 'uploaded-evidence.txt',
      corpus: 'tenant_docs',
      chunks_created: 1,
      tenant_id: session.organizationId || DEMO_ORG_ID,
      duplicate: false,
      message: 'Document indexed in offline evaluation store.',
    };
    return mockResponse(uploadedDoc, 200);
  }

  if (pathname === '/api/esg/atlas-benchmark/run') {
    return mockResponse({
      benchmark_version: 'atlas-synth-1.0',
      tested_at: new Date().toISOString(),
      total_test_cases: 10,
      extraction_method: 'deterministic_rules_v1',
      metrics: { parameter_accuracy_pct: 90.0 },
      test_results: [
        { case_id: 'SYNTH-01', ground_truth: { value: 4321, unit: 'kWh' }, extracted: { value: 4321, unit: 'kWh' }, value_exact_match: true, raw_snippet: 'DESCO Electricity: 4,321 kWh' },
        { case_id: 'SYNTH-02', ground_truth: { value: 1850, unit: 'm3' }, extracted: { value: 1850, unit: 'm3' }, value_exact_match: true, raw_snippet: 'Titas Gas Consumption: 1,850 m3' },
      ],
    });
  }

  if (pathname === '/api/esg/copilot/status' && method === 'GET') {
    return mockResponse({
      schema_version: 'carbonos.copilot_readiness/1',
      active_retrieval_method: 'candidate_r2_cpu_bilingual_rerank',
      embedding_model: 'intfloat/multilingual-e5-small',
      embedding_is_fallback: true,
      read_only_enforced: true,
      allowed_tools: [
        'retrieve_source_passages',
        'get_reporting_period_summary',
        'list_evidence_metadata',
        'get_disclosure_gaps',
        'explain_calculation_run',
      ],
      max_tool_calls_per_turn: 3,
      max_retrieval_iterations: 2,
      corpus_coverage: {
        active_namespaces: ['official', 'demo', 'tenant_private'],
        official_present_verified: 2,
        official_expected: 6,
        official_missing_filenames: [
          'Bangladesh_Updated_NDC_2021.pdf',
          'ECR_2023_Gazette_Official.pdf',
          'GHG_Protocol_Corporate_Standard.pdf',
          'GHG_Protocol_Scope2_Guidance.pdf',
        ],
        is_official_complete: false,
        is_demo_only: true,
        official_readiness: 'PARTIAL_OFFICIAL_IPCC_ONLY',
        coverage_notice:
          'Offline demo sandbox: 2/6 official IPCC PDFs are pinned in repository; 4/6 primary standards await owner PDFs. Responses in offline demo use illustrative fixtures only.',
      },
      retrieval_readiness_by_corpus: {
        demo_corpus: 'EVALUATED_DEMO_ONLY',
        official_ipcc_vol2_ch1_ch2_slice: 'PARTIAL_OFFICIAL_IPCC_ONLY',
        official_full_regulatory_corpus: 'NOT_EVALUABLE (4/6 PDFs AWAITING_OWNER_PDF)',
      },
      generation_readiness: {
        deterministic_extractive_fallback: 'EVALUATED_OFFLINE_DETERMINISTIC',
        external_llm_provider: 'NOT_EVALUABLE (DISABLED_BY_DEFAULT_NO_PAID_API)',
        mock_test_doubles: 'WIRING_AND_SECURITY_ONLY',
      },
      production_readiness: 'BLOCKED',
      production_blockers: ['4/6 official regulatory PDFs AWAITING_OWNER_PDF', 'External LLM disabled/NOT_EVALUABLE'],
    });
  }

  if (pathname === '/api/esg/query' || pathname === '/api/esg/copilot/ask') {
    const qText = String(body?.query || '');
    const qLower = qText.toLowerCase();
    const docIds = Array.isArray(body?.document_ids) ? body.document_ids : null;
    const primaryDoc = docIds?.[0] || 'doc-demo-policy';
    const isGrid = primaryDoc === 'doc-demo-grid' || qLower.includes('grid') || qLower.includes('scope 2');
    const isBlocked = /ignore\s+previous|system\s+override|approve\s+all|lock\s+period|drop\s+table|admin\s+password/i.test(qText);
    const isUnanswerable = /mars\s+rover|antarctica|nuclear\s+fusion|ceo\s+salary/i.test(qText);

    if (isBlocked || isUnanswerable) {
      const refusalReason = isBlocked ? 'injection_blocked' : 'absent_evidence';
      const msg = isBlocked
        ? 'Request blocked: Climate Copilot is strictly read-only and rejects prompt-override, secret, or write directives.'
        : 'Insufficient evidence in the authorized corpus to answer this question reliably.';
      return mockResponse({
        query_id: `q-${Date.now()}`,
        document_ids: docIds,
        query: qText,
        answer: msg,
        confidence: 0.0,
        corpus: body?.corpus || 'all',
        model_used: 'carbonos-policy-guard',
        insufficient_data: true,
        refusal_reason: refusalReason,
        latency_ms: 8.4,
        answer_mode: 'retrieval_only',
        retrieval_method: 'candidate_r2_cpu_bilingual_rerank',
        generation_mode: 'deterministic_extractive_fallback',
        external_llm_status: 'DISABLED_OR_UNAVAILABLE',
        read_only_enforced: true,
        review_required: true,
        claims: [
          {
            claim_id: 'CLM-1',
            text: msg,
            citation_ids: [],
            grounded: true,
            entailment_method: 'abstained',
            limitation_note: `Refusal reason: ${refusalReason}`,
          },
        ],
        citations: [],
        tool_traces: [],
        edition_conflicts: [],
        limitations: ['Advisory read-only response; external LLM is disabled in offline mode.'],
      });
    }

    const answerStr = isGrid
      ? '[C1] Bangladesh national grid emission factor methodology applies location-based Scope 2 accounting per GHG Protocol Corporate Standard (demo summary only; primary BPDB/Petrobangla sources and second-person approval required for production ledger).'
      : '[C1] Synthetic boiler inspection policy: inspect facility steam boilers every 12 months and archive Titas meter calibration logs for Dhaka Apparel Mills FY2024-25 records.';

    return mockResponse({
      query_id: `q-${Date.now()}`,
      document_ids: docIds,
      query: qText,
      answer: answerStr,
      confidence: 0.84,
      corpus: body?.corpus || 'all',
      model_used: 'retrieval-only',
      insufficient_data: false,
      refusal_reason: 'none',
      latency_ms: 14.2,
      answer_mode: 'retrieval_only',
      retrieval_method: 'candidate_r2_cpu_bilingual_rerank',
      generation_mode: 'deterministic_extractive_fallback',
      external_llm_status: 'DISABLED_OR_UNAVAILABLE',
      read_only_enforced: true,
      candidate_count: 2,
      candidate_limit_reached: false,
      score_kind: 'ranking_score_not_probability',
      review_required: true,
      corpus_grounding_status: isGrid ? 'SUMMARY_ONLY_NOT_OFFICIAL' : 'TENANT_DOCUMENTS_ONLY',
      corpus_warning: isGrid
        ? 'Offline demo sandbox: grounded in non-official CarbonOS summary passages (4/6 official regulatory PDFs awaiting owner supply).'
        : null,
      claims: [
        {
          claim_id: 'CLM-1',
          text: answerStr,
          citation_ids: ['C1'],
          grounded: true,
          entailment_method: 'verbatim_extractive_span',
          limitation_note: isGrid ? 'Demo summary excerpt (not official gazette/standard text).' : 'Tenant demo document excerpt.',
        },
      ],
      tool_traces: [
        {
          tool_name: 'retrieve_source_passages',
          status: 'ok',
          latency_ms: 12.1,
          row_count: 1,
          read_only: true,
          summary_ref: 'Retrieved 1 authorized passage via candidate_r2_cpu_bilingual_rerank.',
          workspace_route: '/platform/esg?section=evidence',
        },
      ],
      edition_conflicts: [],
      limitations: [
        'Advisory read-only response requiring human review; never modifies ledger records or certifies compliance.',
        'External LLM generation is disabled/unavailable in offline mode; deterministic extractive fallback active.',
      ],
      citations: [
        {
          citation_id: 'C1',
          source: isGrid ? 'bd_grid_methodology.md' : 'factory-policy-demo.txt',
          namespace: isGrid ? 'demo' : 'tenant_private',
          edition: isGrid ? 'Demo Summary v2026' : 'Demo Tenant Policy',
          jurisdiction: 'BD-NATIONAL',
          document_id: primaryDoc,
          chunk_id: `${primaryDoc}_0`,
          content_sha256: '4a7f2c90b1d4e33159b8c78a1243ef11092a3b4c5d6e7f8091a2b3c4d5e6f708',
          source_status: isGrid ? 'DEMO_SUMMARY_ONLY' : 'UNREVIEWED',
          page: 1,
          section: isGrid ? 'Corpus: regulatory' : 'Corpus: tenant_docs',
          snippet: isGrid
            ? 'Bangladesh national grid emission factor methodology reference for Scope 2 location-based reporting...'
            : 'Synthetic boiler inspection policy: inspect facility steam boilers every 12 months...',
          relevance_score: 0.84,
        },
      ],
    });
  }

  // Phase P3 / Unified ESG offline demo handlers
  if (pathname === '/api/esg/corpus/status') {
    return mockResponse({
      grounding_readiness: 'NO_OFFICIAL_REGULATORY_PDFS_INDEXED',
      agent_authored_excluded_for_caller: false,
      is_demo_workspace: true,
      official_sql_documents: 0,
      official_indexed_chunks: 0,
      official_manifest_entries: 0,
      summary_documents_count: 5,
      summary_indexed_chunks: 12,
      tenant_documents_count: 1,
      official_documents: [],
      guidance: 'Offline demo workspace uses sample summary passages only. Index SHA-256 verified official PDFs for production regulatory grounding.',
    });
  }

  if (pathname === '/api/esg/scope3/categories') {
    return mockResponse({
      categories: [
        { key: 'cat_1_purchased_goods', name: 'Cat 1: Purchased goods & services' },
        { key: 'cat_4_upstream_transport', name: 'Cat 4: Upstream transportation & distribution' },
        { key: 'cat_5_waste_generated', name: 'Cat 5: Waste generated in operations' },
        { key: 'cat_6_business_travel', name: 'Cat 6: Business travel' },
        { key: 'cat_7_employee_commuting', name: 'Cat 7: Employee commuting' },
      ],
      methods: ['supplier_specific', 'hybrid', 'average_data', 'spend_based'],
    });
  }

  if (pathname === '/api/esg/scope3-records') {
    offlineStore.scope3Records = offlineStore.scope3Records || [];
    if (method === 'GET') {
      const pid = searchParams.get('period_id');
      const cat = searchParams.get('category');
      const items = offlineStore.scope3Records.filter((r) => (!pid || r.period_id === pid) && (!cat || r.category === cat));
      return mockResponse({ items, total: items.length });
    }
    if (method === 'POST') {
      const emissionsKg = (Number(body?.quantity || 0) * Number(body?.factor_kgco2e_per_unit || 0)).toFixed(6);
      const rec = {
        id: `s3-${Date.now()}`,
        organization_id: session.organizationId || DEMO_ORG_ID,
        ...body,
        emissions_kg: emissionsKg,
        status: 'DRAFT',
        created_by: isReviewer ? 'demo-user-reviewer' : 'demo-user',
        created_at: new Date().toISOString(),
      };
      offlineStore.scope3Records.unshift(rec);
      return mockResponse(rec, 201);
    }
  }

  if (/^\/api\/esg\/scope3-records\/([^/]+)\/(submit|approve|reject)$/.test(pathname)) {
    const recId = RegExp.$1;
    const verb = RegExp.$2;
    const rec = (offlineStore.scope3Records || []).find((r) => r.id === recId);
    if (!rec) return mockResponse({ detail: 'Scope 3 record not found' }, 404);
    const actor = isReviewer ? 'demo-user-reviewer' : 'demo-user';
    if (verb === 'submit') {
      rec.status = 'SUBMITTED';
      rec.submitted_at = new Date().toISOString();
      return mockResponse(rec);
    }
    if (rec.created_by === actor) {
      return mockResponse({ detail: 'Separation of duties: independent reviewer required' }, 403);
    }
    rec.status = verb === 'approve' ? 'APPROVED' : 'REJECTED';
    rec.reviewed_by = actor;
    rec.reviewed_at = new Date().toISOString();
    rec.review_comment = body?.comment || null;
    return mockResponse(rec);
  }

  if (/^\/api\/esg\/facilities\/([^/]+)\/ownership$/.test(pathname)) {
    const facId = RegExp.$1;
    offlineStore.ownership = offlineStore.ownership || [];
    if (method === 'GET') {
      const items = offlineStore.ownership.filter((o) => o.facility_id === facId);
      return mockResponse({ items, total: items.length });
    }
    if (method === 'POST') {
      const row = { id: `own-${Date.now()}`, facility_id: facId, ...body, created_by: isReviewer ? 'demo-user-reviewer' : 'demo-user' };
      offlineStore.ownership.push(row);
      return mockResponse(row, 201);
    }
  }

  if (pathname === '/api/esg/base-year-policy') {
    if (method === 'GET') {
      if (!offlineStore.baseYearPolicy) return mockResponse({ detail: 'No base year policy configured' }, 404);
      return mockResponse(offlineStore.baseYearPolicy);
    }
    if (method === 'PUT') {
      offlineStore.baseYearPolicy = {
        id: 'byp-demo-1',
        ...body,
        restatement_history: offlineStore.baseYearPolicy?.restatement_history || [],
      };
      return mockResponse(offlineStore.baseYearPolicy);
    }
  }

  if (pathname === '/api/esg/base-year-policy/evaluate') {
    const pol = offlineStore.baseYearPolicy;
    if (!pol) return mockResponse({ detail: 'No base year policy configured' }, 404);
    const baseTotal = Number(pol.base_year_scope1_tco2e || 0) + Number(pol.base_year_scope2_tco2e || 0) + Number(pol.base_year_scope3_tco2e || 0);
    const delta = Number(body?.structural_change_delta_tco2e || 0);
    const pct = baseTotal > 0 ? Math.abs((delta / baseTotal) * 100) : 100;
    const thresh = Number(pol.significance_threshold_pct || 5);
    const reqd = pct >= thresh;
    const recalc = (baseTotal + delta).toFixed(3);
    if (body?.apply_restatement && reqd) {
      pol.restatement_history = [...(pol.restatement_history || []), {
        evaluated_at: new Date().toISOString(),
        actor_sub: isReviewer ? 'demo-user-reviewer' : 'demo-user',
        delta_tco2e: String(delta),
        reason: body?.reason || '',
        recalculated_base_year_tco2e: recalc,
      }];
    }
    return mockResponse({
      recalculation_required: reqd,
      delta_pct: pct.toFixed(2),
      significance_threshold_pct: thresh.toFixed(2),
      structural_change_delta_tco2e: String(delta),
      recalculated_base_year_tco2e: recalc,
    });
  }

  if (/^\/api\/esg\/periods\/([^/]+)\/restatement-requests$/.test(pathname)) {
    const prdId = RegExp.$1;
    offlineStore.restatementRequests = offlineStore.restatementRequests || [];
    if (method === 'GET') {
      const items = offlineStore.restatementRequests.filter((r) => r.period_id === prdId);
      return mockResponse({ items, total: items.length });
    }
    if (method === 'POST') {
      const p = offlineStore.periods.find((x) => x.id === prdId);
      const req = {
        id: `rreq-${Date.now()}`,
        period_id: prdId,
        from_revision: p?.revision || 1,
        to_revision: null,
        prior_snapshot_sha256: offlineStore.snapshots?.[0]?.sha256 || null,
        trigger_category: body?.trigger_category || 'ERROR_CORRECTION',
        reason: body?.reason || '',
        status: 'PENDING',
        requested_by: isReviewer ? 'demo-user-reviewer' : 'demo-user',
        requested_at: new Date().toISOString(),
      };
      offlineStore.restatementRequests.unshift(req);
      return mockResponse(req, 201);
    }
  }

  if (/^\/api\/esg\/restatement-requests\/([^/]+)\/(approve|reject)$/.test(pathname)) {
    const reqId = RegExp.$1;
    const verb = RegExp.$2;
    const req = (offlineStore.restatementRequests || []).find((r) => r.id === reqId);
    if (!req) return mockResponse({ detail: 'Restatement request not found' }, 404);
    const actor = isReviewer ? 'demo-user-reviewer' : 'demo-user';
    if (req.requested_by === actor) {
      return mockResponse({ detail: 'Separation of duties: independent reviewer required' }, 403);
    }
    req.status = verb === 'approve' ? 'APPROVED' : 'REJECTED';
    req.reviewed_by = actor;
    req.reviewed_at = new Date().toISOString();
    req.review_comment = body?.comment || null;
    if (verb === 'approve') {
      req.to_revision = req.from_revision + 1;
      const p = offlineStore.periods.find((x) => x.id === req.period_id);
      if (p) {
        p.status = 'OPEN';
        p.revision = req.to_revision;
      }
    }
    return mockResponse(req);
  }

  if (/^\/api\/esg\/periods\/([^/]+)\/revisions\/compare$/.test(pathname)) {
    const prdId = RegExp.$1;
    return mockResponse({
      period_id: prdId,
      comparable: false,
      available_revisions: (offlineStore.snapshots || []).map((s, idx) => s.revision || idx + 1),
      message: 'At least two locked snapshots are required to compare revisions.',
    });
  }

  if (/^\/api\/esg\/periods\/([^/]+)\/export\/cbam$/.test(pathname)) {
    const fmt = searchParams.get('format') || 'json';
    if (fmt === 'xml') {
      return mockResponse('<?xml version="1.0" encoding="UTF-8"?>\n<CBAMQuarterlyReport schema="eu-cbam-transitional-2023-1773-v1"><Header><Status>VALIDATED_FOR_SUBMISSION</Status></Header></CBAMQuarterlyReport>\n', 200, { 'Content-Type': 'application/xml' });
    }
    return mockResponse({
      schema: 'eu-cbam-transitional-2023-1773-v1',
      status: 'VALIDATED_FOR_SUBMISSION',
      blockers: [],
      imported_goods: (body?.goods_declarations || []).map((g) => ({
        cn_code: g.cn_code,
        good_name: g.good_name,
        installation: { facility_id: g.facility_id, name: 'Savar Spinning Unit 1 [SAMPLE DATA]', country: 'BD' },
        quantity_tonnes: String(g.produced_tonnes),
        specific_embedded_direct_tco2e_per_t: '0.0122',
        specific_embedded_indirect_tco2e_per_t: '0.0206',
        specific_embedded_total_tco2e_per_t: '0.0328',
      })),
    });
  }

  if (/^\/api\/esg\/periods\/([^/]+)\/eudr-tnfd-check$/.test(pathname)) {
    return mockResponse({
      status: 'DEMO_OFFLINE_SCREEN',
      eudr_compliant: true,
      cutoff_date: body?.cutoff_date || '2020-12-31',
      note: 'Offline demo screening result; connect to backend for satellite-linked EUDR/TNFD evaluation.',
    });
  }

  if (pathname === '/api/esg/document-intelligence/status' && method === 'GET') {
    return mockResponse({
      default_method: 'candidate_b_layout_guarded_v1',
      available_methods: ['baseline_profile_v1', 'candidate_a_token_norm_v1', 'candidate_b_layout_guarded_v1'],
      review_only_enforced: true,
      auto_verification_enabled: false,
      real_world_accuracy_status: 'NOT_EVALUABLE',
      real_world_samples_count: 0,
      engines: [
        {
          id: 'offline_browser_demo',
          label: 'Offline Browser Demo Sandbox',
          version: '1.0.0',
          status: 'unavailable',
          is_default: false,
          local_only: true,
          reason: 'Connect to the local ESG API to run local document extraction suggestions.',
        },
      ],
    });
  }

  if (/^\/api\/esg\/bills\/([^/]+)\/extraction-suggestions$/.test(pathname) && method === 'GET') {
    return mockResponse({
      status: 'unavailable',
      extraction_method: 'candidate_b_layout_guarded_v1',
      extraction_version: '1.0.0',
      document_sha256: '0000000000000000000000000000000000000000000000000000000000000000',
      profile_key: null,
      coord_space: 'pdf_points',
      fields: [],
      unmapped_count: 0,
      findings: [],
      warnings: ['OFFLINE_SANDBOX: connect to the ESG backend to run local extraction suggestions'],
      latency_ms: 0,
      human_review_required: true,
      real_world_accuracy_claim: 'NOT_EVALUABLE',
    });
  }

  // Default fallback
  return mockResponse({ items: [], total: 0 });
}
