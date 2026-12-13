/**
 * English copy for the public marketing experience (homepage, /solutions, /pilot).
 * Every capability claim here maps to implemented code; see docs/carbonos-v3/phase-02/07_PLATFORM_AND_INDUSTRY_STORYTELLING.md.
 * bn.js must keep exactly the same shape (tests/js/marketingCopy.test.mjs).
 */
const en = {
  common: {
    demoBadge: 'Demonstration data',
    illustrationBadge: 'Illustration',
    statusAvailable: 'Available',
    statusConfigured: 'Needs configuration',
    statusPlanned: 'Planned',
    openWorkspace: 'Open in the workspace',
  },

  hero: {
    eyebrow: 'CarbonOS — Climate Intelligence Operating System',
    titleLines: ['Measure.', 'Verify.', 'Transform.'],
    positioning: 'The Climate Intelligence Operating System',
    lead:
      'CarbonOS turns utility bills, fuel logs and satellite observations into emissions records you can defend: extracted with their evidence, reviewed by people, calculated deterministically, and traceable from a ledger line back to the page it came from.',
    primaryCta: 'Explore CarbonOS',
    secondaryCta: 'Request a Pilot',
    proofPoints: [
      'Deterministic decimal arithmetic. AI never calculates a number.',
      'Every extracted value is confirmed by a person before it reaches the ledger.',
      'Demonstration data is labelled wherever it appears.',
    ],
    visualLabel: 'Earth centred on Bangladesh',
    visualCaption: 'Illustration rendered from Natural Earth outlines (public domain). Not satellite imagery.',
    railLabel: 'From planetary scale to a single ledger line',
    rail: [
      { id: 'planet', label: 'Planet', meta: 'Shared climate system' },
      { id: 'delta', label: 'Delta', meta: 'Bangladesh' },
      { id: 'facility', label: 'Facility', meta: 'Spinning unit · sample' },
      { id: 'document', label: 'Document', meta: 'Electricity bill · fictional' },
      { id: 'ledger', label: 'Ledger line', meta: '20.605 tCO₂e · demo' },
    ],
  },

  gap: {
    eyebrow: '01 · The accountability gap',
    title: 'Emissions claims rarely fail at the arithmetic. They fail at the paper trail.',
    lead:
      'Factories, exporters and project developers already hold the data a credible inventory needs. It is scattered, unreviewed and disconnected from the numbers that end up in a report.',
    breakLabel: 'Where it breaks',
    answerLabel: 'What CarbonOS does',
    items: [
      {
        id: 'records',
        title: 'Fragmented records',
        problem: 'Electricity, gas and diesel data arrive as PDFs, scans and spreadsheets held by different teams.',
        answer: 'One intake that stores the original document, with its SHA-256 digest, beside every value taken from it.',
      },
      {
        id: 'calculations',
        title: 'Hard-to-reproduce calculations',
        problem: 'Spreadsheet formulas drift, factors are pasted in without sources and nobody can rerun last year.',
        answer: 'A versioned calculation engine using exact decimals, with the formula written out for every line.',
      },
      {
        id: 'evidence',
        title: 'Inconsistent evidence',
        problem: 'A total cannot be traced back to the bill, meter reading or delivery note behind it.',
        answer: 'Every ledger line links to the reviewed value and the region of the page it was read from.',
      },
      {
        id: 'supply-chain',
        title: 'Supply-chain requests',
        problem: 'Buyers ask suppliers for emissions data in different templates, at different times.',
        answer: 'Locked reporting periods and snapshots that can be mapped to several disclosure templates.',
      },
      {
        id: 'uncertainty',
        title: 'Uncertain observations',
        problem: 'Satellite and model outputs are quoted as if they were measurements.',
        answer: 'Every figure carries its origin: measured, calculated, modelled, external, demonstration or synthetic.',
      },
      {
        id: 'claims',
        title: 'Untraceable claims',
        problem: 'Reports state results without showing who reviewed what, or what still needs checking.',
        answer: 'Review records, approval separation and visible gaps, kept apart from any independent assurance.',
      },
    ],
    whyTitle: 'Why evidence-linked accounting matters',
    whyBody:
      'A number is only as useful as the trail behind it. When an auditor, buyer or regulator asks “where does this come from?”, the answer should be a click away, not a week of email.',
  },

  demo: {
    eyebrow: '02 · Interactive demonstration',
    title: 'Follow one electricity bill all the way to a ledger line.',
    lead:
      'Step through the pipeline CarbonOS runs on a real upload. The document, company and values below are fictional; the arithmetic is the accounting engine’s.',
    stageListLabel: 'Pipeline stages',
    prev: 'Previous stage',
    next: 'Next stage',
    stageCounter: 'Stage {current} of {total}',
    keyboardHint: 'Use the arrow keys to move between stages.',
    documentLabel: 'Source document',
    documentNote: 'Fictional invoice created for this demonstration.',
    invoice: {
      title: 'Electricity bill',
      issuer: 'Issuer',
      customer: 'Customer',
      site: 'Site',
      account: 'Account',
      period: 'Billing period',
      meter: 'Meter',
      issued: 'Issued',
      previous: 'Previous reading',
      current: 'Current reading',
      units: 'Units consumed',
      footer: 'Not a real bill. No tariff or amount is shown.',
    },
    fields: {
      account: 'Account number',
      period: 'Billing period',
      previous: 'Previous meter reading',
      current: 'Current meter reading',
      units: 'Electricity consumed',
    },
    stages: {
      ingest: {
        label: 'Ingest',
        title: 'The document is received and fingerprinted',
        body:
          'An uploaded PDF or image is stored for your organisation only, and its SHA-256 digest is recorded so any later change to the file is detectable.',
        digestLabel: 'SHA-256 of this demo invoice’s text, computed in your browser',
        digestPending: 'Computing…',
        digestUnavailable: 'Your browser did not expose Web Crypto, so no digest was computed.',
        detail: 'In the product the digest is taken over the uploaded file’s bytes.',
      },
      preprocess: {
        label: 'Preprocess',
        title: 'Pages are prepared for reading',
        body:
          'If the PDF has a text layer it is read directly. Scans are rendered at 300 dpi, deskewed, denoised and binarised, then read by Tesseract OCR with Bengali and English models on the server itself.',
        steps: ['Text layer or 300 dpi render', 'Deskew', 'Denoise', 'Binarise', 'OCR (ben + eng)'],
        detail: 'Documents are not sent to an external AI service for extraction.',
      },
      extract: {
        label: 'Extract',
        title: 'Fields are read using the utility’s bill profile',
        body:
          'A bill profile describes where each field appears. Every value is kept with its raw text, normalised unit, page and bounding box. Numbers the profile does not recognise stay unmapped instead of being guessed.',
        columns: ['Field', 'Value', 'Source'],
        source: 'Text layer · page 1',
        detail: 'Confidence is shown only when OCR actually measured it.',
      },
      evidence: {
        label: 'Evidence',
        title: 'Each value is pinned to where it was read',
        body:
          'Bounding boxes tie a value to its exact region of the page, so a reviewer, and later an auditor, sees the number in context instead of trusting a copy of it.',
        detail: 'Highlighted: consumption and billing period.',
      },
      review: {
        label: 'Review',
        title: 'A person confirms the value',
        body:
          'Extraction proposes; a reviewer accepts or rejects each value. The activity record is then submitted by one person and approved by another.',
        checklist: [
          'Units consumed match current minus previous reading (450,700 − 418,200 = 32,500 kWh)',
          'Billing period covers one calendar month',
          'Site maps to a facility inside the reporting boundary',
        ],
        statusLabel: 'Accepted by reviewer · demo',
        separation: 'Preparer and approver must be different people.',
      },
      factor: {
        label: 'Factor',
        title: 'An approved emission factor is selected, never improvised',
        body:
          'The engine picks a factor that matches the activity type, unit, grid region and date, and only from factors a second person has approved. With no approved factor, there is no number.',
        placeholderWarning:
          'This demonstration uses a placeholder grid factor. CarbonOS does not yet hold a published, approved Bangladesh grid-average factor; its derivation pipeline is blocked until source documents are provided and reviewed.',
        rows: ['Factor', 'Value', 'Applies to', 'Region', 'GWP basis', 'Source'],
      },
      calculate: {
        label: 'Calculate',
        title: 'The engine multiplies, exactly',
        body:
          'Activity × factor × inclusion share, in decimal arithmetic. Kilograms are rounded to six places and tonnes to three, half-up, with the formula stored next to the result.',
        resultLabel: 'Scope 2, location-based',
        detail: 'The same inputs are checked against the Python engine in CarbonOS’s test suite.',
      },
      ledger: {
        label: 'Ledger',
        title: 'Two Scope 2 lines are written, with a disclosure',
        body:
          'Scope 2 is reported both location-based and market-based. With no contractual instrument or supplier rate, the market-based line falls back to the grid average and the engine records that fact instead of hiding it.',
        columns: ['Method', 'Factor', 'kgCO₂e', 'tCO₂e'],
        methods: { location: 'Location-based', market: 'Market-based' },
        disclosureLabel: 'Disclosed',
        disclosure:
          'No qualifying contractual instrument, supplier-specific rate or residual mix applies, so the grid-average rate is used and disclosed.',
        lineageLabel: 'Lineage',
      },
      report: {
        label: 'Report',
        title: 'The locked period feeds reporting preparation',
        body:
          'When a reporting period is locked, a snapshot is taken. Disclosure templates map snapshot data to framework requirements and list what is still missing.',
        mappings: [
          { ref: 'GRI 305-2', title: 'Energy indirect (Scope 2) GHG emissions' },
          { ref: 'IFRS S2 ¶29(a)(i)(2)', title: 'Absolute gross Scope 2 emissions (location-based)' },
        ],
        mappingNote:
          'Framework references in CarbonOS templates are marked “to be verified” until a qualified reviewer signs them off. Template coverage is not a compliance determination.',
      },
    },
    boundaryTitle: 'Verification boundary',
    boundaryBody:
      'Nothing in this pipeline is independent verification. OCR, AI assistance and a successful calculation show that a number is traceable, not that it has been assured.',
    resultSummary: '{tonnes} tCO₂e · Scope 2 · demonstration',
    tryLive: 'Try the real intake in the demo workspace',
  },

  platform: {
    eyebrow: '03 · Platform',
    title: 'Four capabilities, one evidence chain.',
    lead:
      'Each part of CarbonOS feeds the next, so a figure in a report can always be followed back to its source.',
    pillars: [
      {
        id: 'ledger',
        name: 'Carbon Ledger',
        summary: 'Scope 1, 2 and 3 accounting on a deterministic, versioned engine.',
        route: '/platform/esg',
        cta: 'Open the ESG workspace',
        capabilities: [
          { text: 'Scope 1 and Scope 2 (location- and market-based) calculation with exact decimals', status: 'available' },
          { text: 'Scope 3 activity records by category, submitted and approved separately', status: 'available' },
          { text: 'Reporting periods that lock, snapshot and restate with a recorded reason', status: 'available' },
          { text: 'Factor governance: versioned factors, second-person approval before use', status: 'available' },
        ],
      },
      {
        id: 'vault',
        name: 'Evidence Vault',
        summary: 'Documents, extracted values and reviews kept together.',
        route: '/platform/esg',
        cta: 'Try bill intake',
        capabilities: [
          { text: 'PDF and image upload with a SHA-256 digest recorded for each document', status: 'available' },
          { text: 'Profile-driven extraction with page and bounding box for every value', status: 'available' },
          { text: 'Reviewer accept / reject per value; maker-checker approval of activities', status: 'available' },
          { text: 'Questions over your own documents, answered with cited passages (advisory)', status: 'available' },
        ],
      },
      {
        id: 'atlas',
        name: 'Climate Atlas',
        summary: 'Geospatial monitoring with the origin of every layer shown.',
        route: '/carbon-monitoring',
        cta: 'Open the Climate Atlas',
        capabilities: [
          { text: 'Sentinel-2 L2A and Sentinel-1 statistics via Copernicus Data Space', status: 'configured' },
          { text: 'Biomass and land-cover outputs labelled as model estimates', status: 'available' },
          { text: 'Five-part provenance: origin, verification, connectivity, freshness, lineage', status: 'available' },
          { text: 'Keyless basemaps for project boundaries and inspection', status: 'available' },
        ],
      },
      {
        id: 'compliance',
        name: 'Compliance Hub',
        summary: 'Reporting preparation that shows its gaps.',
        route: '/platform/esg',
        cta: 'See reporting preparation',
        capabilities: [
          { text: 'Disclosure templates for GRI, IFRS S2, ESRS (CSRD) and TNFD', status: 'available' },
          { text: 'Missing data listed per requirement instead of being filled in', status: 'available' },
          { text: 'Draft, approve and publish disclosures per reporting period', status: 'available' },
          { text: 'EU CBAM transitional-registry export (JSON and XML)', status: 'available' },
        ],
      },
    ],
    boundaryNote:
      'CarbonOS prepares reporting. It does not certify compliance, and it is not endorsed by GHG Protocol, ISO, IFRS, GRI or any regulator.',
  },

  atlas: {
    eyebrow: '04 · Climate Atlas preview',
    title: 'See the places the data comes from.',
    lead:
      'A lightweight, static preview of the geography CarbonOS works with. Choose a focus area to see which workflows and data sources apply there.',
    mapLabel: 'Map of Bangladesh with major rivers and focus areas',
    layersLabel: 'Layers',
    layers: { rivers: 'Major rivers', places: 'Cities', focus: 'Focus areas' },
    focusLabel: 'Focus area',
    regions: [
      {
        id: 'sundarbans',
        name: 'Sundarbans mangrove belt',
        kind: 'Blue carbon · coastal',
        workflow: 'Mangrove canopy and change monitoring for project developers.',
        sources: 'Sentinel-2 L2A optical indices; Sentinel-1 radar for cloud-season coverage.',
        caution: 'Marker shows an approximate centre, not the mangrove extent.',
      },
      {
        id: 'dhaka',
        name: 'Dhaka–Gazipur–Savar industrial belt',
        kind: 'Industry · RMG and textiles',
        workflow: 'Facility electricity, gas and diesel records feeding Scope 1 and 2 inventories.',
        sources: 'Utility bills and fuel records reviewed in the ESG workspace.',
        caution: 'Cities are shown as points; no facility locations are displayed.',
      },
      {
        id: 'rangpur',
        name: 'Rangpur and the northwest',
        kind: 'Agriculture · rice systems',
        workflow: 'Field and crop monitoring for agricultural programmes.',
        sources: 'Sentinel-2 vegetation indices; field observations where collected.',
        caution: 'Area-level context only.',
      },
      {
        id: 'chattogram',
        name: 'Chattogram port and industry',
        kind: 'Industry · logistics',
        workflow: 'Supplier and facility records for export supply chains.',
        sources: 'Facility records; CBAM export where goods fall in scope.',
        caution: 'City point only.',
      },
    ],
    workflowLabel: 'Workflow',
    sourcesLabel: 'Data sources',
    statusTitle: 'Observation status',
    statusRows: {
      connectivity: 'Connectivity',
      connectivityValue: 'Not connected — static preview',
      observed: 'Observation timestamp',
      observedValue: 'None loaded',
      provenance: 'Provenance',
      provenanceValue: 'Reference geography (Natural Earth, public domain)',
      readiness: 'Model readiness',
      readinessValue: 'No estimate shown here',
    },
    srSummary:
      'The preview shows the Bangladesh national boundary, the Ganges (Padma), Brahmaputra (Jamuna) and Teesta river centrelines, nine city points and four focus areas. No measurements or live observations are displayed.',
    cta: 'Open the live Climate Atlas',
    ctaNote: 'Live satellite queries need the CarbonOS backend and Copernicus credentials.',
    attribution: 'Boundaries and rivers: Natural Earth (public domain).',
    places: {
      dhaka: 'Dhaka',
      gazipur: 'Gazipur',
      savar: 'Savar',
      narayanganj: 'Narayanganj',
      chattogram: 'Chattogram',
      khulna: 'Khulna',
      rangpur: 'Rangpur',
      rajshahi: 'Rajshahi',
      sylhet: 'Sylhet',
      sundarbans: 'Sundarbans',
    },
  },

  tour: {
    eyebrow: '05 · Product tour',
    title: 'Screens from the product as it exists today.',
    lead:
      'Each view below is a screenshot of a CarbonOS route running in demo mode. The values in them are demonstration fixtures, not customer data.',
    tabsLabel: 'Product areas',
    captionPrefix: 'Screenshot of',
    captionSuffix: 'in demo mode, captured from this release.',
    tabs: [
      { id: 'overview', label: 'ESG overview', body: 'Organisation-level view of emissions, tasks and readiness, clearly marked as demonstration data.' },
      { id: 'ledger', label: 'Carbon ledger', body: 'Activities, factors and calculations for a reporting period, with approval status on every record.' },
      { id: 'evidence', label: 'Evidence review', body: 'Bill intake: upload, extracted values and reviewer decisions side by side with the document.' },
      { id: 'monitoring', label: 'Climate monitoring', body: 'Satellite layers, biomass estimates and project boundaries, each labelled with its origin.' },
      { id: 'mrv', label: 'MRV provenance', body: 'Ground telemetry views with provenance badges that separate live, cached and synthetic data.' },
      { id: 'reporting', label: 'Reporting preparation', body: 'Report generation from locked data, with framework mappings and open gaps.' },
    ],
  },

  industries: {
    eyebrow: '06 · Who it is for',
    title: 'Built around real workflows, not generic sustainability claims.',
    lead: 'Four groups CarbonOS is designed with in mind. Each workflow page lists what works today and what is still planned.',
    more: 'Read the workflow',
    cards: [
      {
        id: 'rmg',
        name: 'RMG and textiles',
        line: 'Monthly electricity, gas and generator diesel turned into a reviewable Scope 1 and 2 inventory for buyer requests.',
      },
      {
        id: 'manufacturing',
        name: 'Manufacturing and industry',
        line: 'Multi-facility boundaries, fuel records and CBAM-scope goods prepared from one evidence base.',
      },
      {
        id: 'developers',
        name: 'Climate and carbon project developers',
        line: 'Project boundaries, satellite context and monitoring records with their provenance visible.',
      },
      {
        id: 'agriculture',
        name: 'Agricultural organisations',
        line: 'Field-level context and crop tools, with every estimate labelled as an estimate.',
      },
    ],
  },

  methodology: {
    eyebrow: '07 · Methodology and trust',
    title: 'Know what kind of number you are looking at.',
    lead:
      'CarbonOS never lets a model estimate pass as a measurement. Each figure is classified by where it came from, and that class travels with it.',
    classesLabel: 'Data classes',
    classesCountLabel: 'Classes',
    classesMeta: 'Provenance taxonomy',
    classes: [
      { id: 'measured', scope: 'Ledger', name: 'Measured observation', body: 'Read from a meter, bill or instrument and confirmed by a person.' },
      { id: 'calculated', scope: 'Ledger', name: 'Deterministic calculation', body: 'Computed from reviewed activity data and an approved factor. Reproducible.' },
      { id: 'modelled', scope: 'Estimate', name: 'Model estimate', body: 'Produced by a model, for example biomass from satellite indices. Carries uncertainty.' },
      { id: 'external', scope: 'Reference', name: 'External source', body: 'Taken from a third-party dataset or service, with its source and time recorded.' },
      { id: 'demo', scope: 'Sandbox', name: 'Demonstration data', body: 'Fixtures used to show the product. Never mixed into a real ledger.' },
      { id: 'synthetic', scope: 'Research', name: 'Synthetic research data', body: 'Generated for testing and research. Cannot be marked verified.' },
      { id: 'verified', scope: 'External', name: 'Independent verification', body: 'Assurance by an independent third party. Outside CarbonOS; never implied by it.' },
    ],
    pipelineLabel: 'The scientific pipeline',
    pipelineCountLabel: 'Stages',
    pipelineMeta: 'End-to-end chain of custody',
    pipeline: [
      { id: 'activity', name: 'Activity data', body: 'Bills, meters, fuel logs' },
      { id: 'review', name: 'Evidence review', body: 'Value confirmed by a person' },
      { id: 'factor', name: 'Approved factor', body: 'Cited, versioned, second-person approved' },
      { id: 'calc', name: 'Deterministic calculation', body: 'Exact decimals, formula stored' },
      { id: 'result', name: 'Traceable result', body: 'Linked back to the page' },
    ],
    aiTitle: 'Where AI fits',
    aiBadge: 'Advisory only',
    aiBody:
      'AI helps people find and question evidence, for example answering “which bills cover March?” with cited passages. It does not choose factors, approve values or calculate emissions.',
    aiAllowedLabel: 'Assists with',
    aiAllowedValue: 'Cited passage search',
    aiBlockedLabel: 'Excluded from',
    aiBlockedValue: 'Factors, approvals, math',
    uncertaintyTitle: 'Uncertainty and boundaries',
    uncertaintyBadge: 'IPCC 2006',
    uncertaintyBody:
      'Where inputs carry uncertainty, the engine combines it using IPCC 2006 Approach 1 and reports it alongside the result. Model outputs stay labelled as estimates. Independent verification is a separate step carried out by an accredited third party.',
    uncertaintyMethodLabel: 'Propagation',
    uncertaintyMethodValue: 'Approach 1 error bands',
    uncertaintyAssuranceLabel: 'Assurance',
    uncertaintyAssuranceValue: 'Independent third party',
    docsLabel: 'Technical references',
    links: [
      { label: 'Framework and methodology notes', href: '/company/framework-docs' },
      { label: 'Trust and data architecture', href: '/company/trust' },
      { label: 'How it works', href: '/how-it-works' },
      { label: 'Technology', href: '/technology' },
    ],
  },

  conversion: {
    eyebrow: '08 · Start a pilot',
    title: 'Bring one facility’s bills. Leave with a reviewable inventory.',
    lead:
      'A pilot scopes one site, one reporting period and the documents you already have, so you can judge CarbonOS on your own evidence.',
    primaryCta: 'Request a Pilot',
    secondaryCta: 'Explore the Platform',
    links: [
      { label: 'View methodology', href: '/company/framework-docs' },
      { label: 'Explore the demonstration', href: '/#demo' },
      { label: 'Contact the team', href: '/pilot#contact' },
      { label: 'Sign in', href: '/platform/esg' },
    ],
  },

  solutions: {
    eyebrow: 'Solutions',
    title: 'Workflows for the organisations CarbonOS is built with.',
    lead:
      'Each section describes a concrete workflow. Items marked “Available” run in the product today; “Needs configuration” requires credentials or data you provide; “Planned” is not built yet.',
    workflowLabel: 'Workflow',
    supportLabel: 'Support today',
    sections: [
      {
        id: 'rmg',
        name: 'Bangladesh RMG and textiles',
        intro:
          'Garment and textile exporters are increasingly asked by buyers for facility emissions data. Most of it already exists in monthly utility bills and generator logs.',
        steps: [
          'Upload electricity and gas bills and generator fuel records for each facility.',
          'Review extracted consumption, period and meter values against the document.',
          'Apply approved factors and calculate Scope 1 and location- and market-based Scope 2.',
          'Lock the period, take a snapshot and prepare buyer or framework disclosures with gaps listed.',
        ],
        support: [
          { text: 'Bill intake, review and approval', status: 'available' },
          { text: 'Scope 1 and Scope 2 calculation', status: 'available' },
          { text: 'Supplier and Scope 3 records', status: 'available' },
          { text: 'Approved Bangladesh grid-average factor', status: 'configured' },
          { text: 'Direct buyer portal integrations', status: 'planned' },
        ],
        route: '/platform/esg',
        cta: 'Open the ESG workspace',
      },
      {
        id: 'manufacturing',
        name: 'Manufacturing and industrial operations',
        intro:
          'Multi-site manufacturers need consistent boundaries, fuel accounting and evidence across plants, and some must report embedded emissions for exported goods.',
        steps: [
          'Model legal entities, facilities and ownership for the chosen consolidation approach.',
          'Record fuels, electricity and refrigerant mass balances with their evidence.',
          'Calculate per facility, with captive generation kept in Scope 1 and out of Scope 2.',
          'Export CBAM transitional-registry data for in-scope goods from the same calculation run.',
        ],
        support: [
          { text: 'Operational, financial and equity-share boundaries', status: 'available' },
          { text: 'Refrigerant mass-balance method', status: 'available' },
          { text: 'CBAM transitional export (JSON, XML)', status: 'available' },
          { text: 'Continuous meter integrations', status: 'planned' },
        ],
        route: '/platform/saas-dashboard',
        cta: 'Open the SaaS dashboard',
      },
      {
        id: 'developers',
        name: 'Climate and carbon project developers',
        intro:
          'Project developers need monitoring that separates what was observed from what was modelled, with boundaries and data sources documented.',
        steps: [
          'Register a project and draw its boundary.',
          'Pull Sentinel-2 and Sentinel-1 statistics for the area when Copernicus access is configured.',
          'Review model estimates with their uncertainty and provenance labels.',
          'Prepare monitoring records for the verification body, who performs the actual verification.',
        ],
        support: [
          { text: 'Project onboarding and boundaries', status: 'available' },
          { text: 'Copernicus Sentinel-1/2 statistics', status: 'configured' },
          { text: 'Provenance labels on every layer', status: 'available' },
          { text: 'Registry issuance of credits', status: 'planned' },
        ],
        route: '/carbon-monitoring',
        cta: 'Open the Climate Atlas',
      },
      {
        id: 'agriculture',
        name: 'Agricultural organisations',
        intro:
          'Agricultural programmes work with many small plots and changing seasons. CarbonOS offers field context and crop tools, and keeps estimates labelled.',
        steps: [
          'Map fields or programme areas.',
          'Use vegetation indices from satellite imagery for seasonal context.',
          'Use the on-device crop health tool in the field.',
          'Keep model outputs separate from measured records.',
        ],
        support: [
          { text: 'Farmers AI crop health tool (on-device model)', status: 'available' },
          { text: 'Satellite vegetation indices', status: 'configured' },
          { text: 'Sector methodology notes (rice methane)', status: 'available' },
          { text: 'Payments to growers', status: 'planned' },
        ],
        route: '/farmers-ai',
        cta: 'Open Farmers AI',
      },
    ],
  },

  pilot: {
    eyebrow: 'Pilot',
    title: 'Request a CarbonOS pilot',
    lead:
      'Tell us about one facility or project. This page builds a pilot brief you can send to the CarbonOS team.',
    scopeTitle: 'What a pilot covers',
    scope: [
      'One facility or project area and one reporting period.',
      'Your own documents: utility bills, fuel records or project boundaries.',
      'A reviewed inventory or monitoring record in the CarbonOS workspace.',
      'A written list of gaps: missing documents, factors that need approval, items for a verifier.',
    ],
    notTitle: 'What a pilot is not',
    not: [
      'It is not independent verification or assurance.',
      'It does not certify compliance with any regulation or framework.',
    ],
    formTitle: 'Pilot brief',
    fields: {
      name: 'Your name',
      email: 'Work email',
      organisation: 'Organisation',
      role: 'Role',
      segment: 'Organisation type',
      sites: 'Facilities or project areas in scope',
      period: 'Reporting period you want to cover',
      goals: 'What do you need from a pilot?',
    },
    segments: {
      rmg: 'RMG or textiles',
      manufacturing: 'Manufacturing or industry',
      developer: 'Climate or carbon project developer',
      agriculture: 'Agricultural organisation',
      other: 'Other',
    },
    required: 'Required',
    optional: 'Optional',
    errors: {
      name: 'Enter your name.',
      email: 'Enter a valid work email address.',
      organisation: 'Enter your organisation.',
      goals: 'Tell us briefly what you need.',
      segment: 'Choose an organisation type from the list.',
      tooLong: 'This answer is too long. Please shorten it.',
      summary: 'Please fix the highlighted fields.',
    },
    submit: 'Prepare pilot brief',
    resultTitle: 'Your pilot brief is ready',
    resultBody: 'Nothing has been sent. Copy or download the brief below and share it with the CarbonOS team.',
    briefLabel: 'Pilot brief text',
    copy: 'Copy brief',
    copied: 'Copied to clipboard.',
    copyFailed: 'Copy failed. Select the text and copy it manually.',
    download: 'Download brief (.txt)',
    email: 'Open in your email app',
    edit: 'Edit answers',
    contactTitle: 'Contact',
    contactConfigured: 'Send the brief to the CarbonOS team at:',
    contactUnconfigured:
      'No public contact address has been confirmed for this site yet, so this page does not send or email anything. Share the brief with your CarbonOS contact directly.',
    privacy: 'Your answers stay in this browser tab. Nothing is stored or transmitted by this page.',
    exploreTitle: 'While you decide',
    explore: [
      { label: 'Try the bill-to-carbon demonstration', href: '/#demo' },
      { label: 'Open the ESG demo workspace', href: '/platform/esg' },
      { label: 'Read the methodology notes', href: '/company/framework-docs' },
    ],
  },
  sectorProfiles: {
    eyebrow: 'DEMO DATA · ILLUSTRATIVE BANGLADESH SECTOR PROFILES',
    title: 'SECTOR REFERENCE PROFILES',
    intro:
      'Explore illustrative Scope 1, 2, and 3 operational baselines modeled across electric mobility, student transit, circular jute biopolymers, and higher education campuses. Select any profile to expand its full-width operational impact dossier.',
    shown: '{count} PROFILES SHOWN',
    filterLabel: 'Filter illustrative sector profiles',
    categories: {
      all: 'All illustrative profiles',
      mobility: 'Clean Mobility & Fleet',
      circular: 'Circular Economy & Packaging',
      education: 'Higher Education & Campus',
      fashion: 'Fashion Marketplace',
    },
    illustrative: 'Illustrative',
    impact: 'Impact',
    collapse: 'Collapse',
    howTitle: 'HOW CARBONOS HANDLES THIS PROFILE',
    howBody:
      'Digitizes {invoiceType} across {count} facility nodes using {standard}. Every document (for example {invoiceName}) is SHA-256 digested, and each extracted value is confirmed by a second person (illustrative role: {role}) before it reaches the ledger.',
    footprintTitle: 'MODELED SCOPE 1–3 FOOTPRINT (DEMO DATA)',
    scopeRow: 'Scope {n} ({value} tCO₂e)',
    openWorkspace: 'Open the demo workspace',
    sites: '{count} ACTIVE SITES · {standard}',
    modelled: 'MODELLED FROM ILLUSTRATIVE INPUTS',
    ctaTitle: 'See how a baseline is built in the demo workspace',
    ctaSteps: 'BILL INTAKE · HUMAN REVIEW · DETERMINISTIC CALCULATION',
    ctaButton: 'Open the demo dashboard',
  },
};

export default en;
