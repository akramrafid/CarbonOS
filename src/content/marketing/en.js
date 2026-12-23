/**
 * English copy for the public marketing experience (homepage, /solutions, /pilot).
 * Every capability claim here maps to implemented code; see docs/carbonos-v3/phase-02/07_PLATFORM_AND_INDUSTRY_STORYTELLING.md.
 * bn.js must keep exactly the same shape (tests/js/marketingCopy.test.mjs).
 */
const en = {
  common: {
    demoBadge: 'Demonstration data',
    illustrationBadge: 'Illustration',
    openWorkspace: 'Open in the workspace',
  },

  hero: {
    titleLines: ['Measure.', 'Verify.', 'Transform.'],
    positioning: 'The Climate Intelligence Operating System',
    lead:
      'CarbonOS turns utility bills and fuel records into emissions figures that an auditor, a buyer or a lender can check. People confirm every value, one engine calculates, and each figure leads back to its bill.',
    primaryCta: 'Follow one bill',
    secondaryCta: 'Request a pilot',
    status: 'A working prototype, not externally assured. Demonstration data is labelled wherever it appears.',
    visualLabel: 'Earth centred on Bangladesh',
    visualCaption: 'Illustration from Natural Earth outlines. Not a satellite image.',
  },

  gap: {
    title: 'Emissions claims rarely fail at the arithmetic. They fail at the paper trail.',
    lead:
      'Factories already hold the data a credible inventory needs. It sits in bills, spreadsheets and emails, apart from the numbers that end up in a report.',
    breakLabel: 'Where it breaks',
    answerLabel: 'What CarbonOS does',
    items: [
      {
        id: 'records',
        title: 'Scattered records',
        problem: 'Electricity, gas and diesel data arrive as PDFs, scans and spreadsheets held by different teams.',
        answer: 'One place for the original bill and for every value taken from it.',
      },
      {
        id: 'calculations',
        title: 'Calculations nobody can repeat',
        problem: 'Formulas drift, factors are pasted in without a source, and last year cannot be run again.',
        answer: 'One versioned engine with exact decimals. The formula is stored with every line.',
      },
      {
        id: 'claims',
        title: 'Totals without a trail',
        problem: 'A report states a total but not who checked it, what is missing or how sure it is.',
        answer: 'Named reviewers, a second person for every approval, and gaps that stay visible.',
      },
    ],
  },

  chain: {
    title: 'One chain from the bill to the report.',
    lead: 'Nobody has to take a total on trust. Every step keeps its evidence, and a reader can walk back from the report to the bill.',
    steps: [
      { id: 'bill', name: 'Bill', body: 'The original file, with a fingerprint that exposes any later change.' },
      { id: 'value', name: 'Value', body: 'Text recognition suggests it. A person confirms it.' },
      { id: 'factor', name: 'Factor', body: 'Kept with its source and version. A second person approves it.' },
      { id: 'calculation', name: 'Calculation', body: 'Exact decimals and a stored formula. AI has no part in it.' },
      { id: 'report', name: 'Report', body: 'Locked, with its uncertainty and its gaps.' },
    ],
  },

  demo: {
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

  applications: {
    title: 'Made for factories, and for the land around them.',
    lead: 'Four kinds of work in Bangladesh. Each page says what works today and what does not.',
    mapLabel: 'Map of Bangladesh with its major rivers and the four areas described beside it',
    mapNote: 'Reference map from Natural Earth outlines. The markers show areas, not customers or measurements.',
    more: 'Read the workflow',
    items: [
      { id: 'rmg', place: 'dhaka', where: 'Dhaka, Gazipur and Savar', name: 'Garments and textiles', line: 'Monthly electricity, gas and generator diesel become a Scope 1 and 2 inventory that a buyer can check.' },
      { id: 'manufacturing', place: 'chattogram', where: 'Chattogram', name: 'Manufacturing', line: 'Several sites, their fuels and their refrigerants on one evidence base.' },
      { id: 'developers', place: 'sundarbans', where: 'Sundarbans', name: 'Climate project developers', line: 'Project boundaries and satellite context, with the source of every layer shown.' },
      { id: 'agriculture', place: 'rangpur', where: 'Rangpur and the northwest', name: 'Agricultural organisations', line: 'Field context and a crop leaf check that is always labelled as a suggestion.' },
    ],
  },

  tour: {
    title: 'The Observatory, as it runs today.',
    lead: 'Screenshots of this release with the fictional company Shapla Textiles. No customer data.',
    tabsLabel: 'Product areas',
    captionPrefix: 'Screenshot of',
    tabs: [
      { id: 'overview', label: 'Command Center', body: 'One total with its uncertainty, how complete the data is, and what waits for a decision.' },
      { id: 'ledger', label: 'Ledger', body: 'Every activity record with its bill, its approval and the factor behind it.' },
      { id: 'evidence', label: 'Bill intake', body: 'The bill beside the values read from it. A person confirms each one.' },
      { id: 'periods', label: 'Calculation and reports', body: 'The accounting service calculates, a person locks the period, and the report leads back to each bill.' },
      { id: 'monitoring', label: 'Climate Atlas', body: 'Reference layers and project areas. Without satellite credentials the map says so instead of showing values.' },
    ],
  },

  status: {
    title: 'What works, and what does not.',
    lead: 'This is the list the product itself uses. Nobody outside the team has assured any of it.',
    groups: [
      { id: 'works', name: 'Works today', statuses: ['VERIFIED', 'IMPLEMENTED_UNVERIFIED'] },
      { id: 'trial', name: 'Experimental or demonstration', statuses: ['EXPERIMENTAL', 'DEMONSTRATION'] },
      { id: 'absent', name: 'Withdrawn or not available', statuses: ['BLOCKED', 'UNAVAILABLE'] },
    ],
    link: 'Read the limits of each one',
    readingTitle: 'How to read a number in CarbonOS',
    reading: [
      { id: 'measured', name: 'Measured', body: 'Read from a meter or bill and confirmed by a person.' },
      { id: 'calculated', name: 'Calculated', body: 'From confirmed records and approved factors.' },
      { id: 'modelled', name: 'Modelled', body: 'Estimated by a model and shown with its range.' },
      { id: 'synthetic', name: 'Demonstration', body: 'Invented for the demonstration and labelled as such.' },
      { id: 'missing', name: 'No record', body: 'Shown as a gap, never as zero.' },
    ],
  },

  conversion: {
    title: 'Bring one facility’s bills. Leave with an inventory you can check.',
    lead: 'A pilot in Bangladesh covers one site, one reporting period and the documents you already have.',
    primaryCta: 'Request a pilot',
    secondaryCta: 'Read the proposal',
  },

  solutions: {
    eyebrow: 'Solutions',
    title: 'Workflows for the organisations CarbonOS is designed for.',
    lead:
      'Each section describes a concrete workflow. Every item carries its current status, including what has been withdrawn and what does not exist.',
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
          { text: 'Bill intake, review and approval', capability: 'evidence_vault' },
          { text: 'Scope 1 and Scope 2 calculation', capability: 'scope12_accounting' },
          { text: 'Supplier and Scope 3 records', capability: 'scope3_records' },
          { text: 'Approved Bangladesh grid-average factor', capability: 'grid_factor_bd' },
        ],
        route: '/platform/esg',
        cta: 'Open the ESG workspace',
      },
      {
        id: 'manufacturing',
        name: 'Manufacturing and industrial operations',
        intro:
          'Multi-site manufacturers need the same boundaries, fuel accounting and evidence in every plant.',
        steps: [
          'Model legal entities, facilities and ownership for the chosen consolidation approach.',
          'Record fuels, electricity and refrigerant mass balances with their evidence.',
          'Calculate per facility, with captive generation kept in Scope 1 and out of Scope 2.',
          'Lock the period and compare plants on the same basis.',
        ],
        support: [
          { text: 'Operational, financial and equity-share boundaries', capability: 'scope12_accounting' },
          { text: 'Refrigerant mass-balance method', capability: 'scope12_accounting' },
          { text: 'EU CBAM export', capability: 'cbam_export' },
          { text: 'Continuous meter integrations', capability: 'live_sensors' },
        ],
        route: '/platform/esg',
        cta: 'Open the ESG workspace',
      },
      {
        id: 'developers',
        name: 'Climate and carbon project developers',
        intro:
          'Project developers need monitoring that separates what was observed from what was modelled, with boundaries and data sources documented.',
        steps: [
          'Register a project and draw its boundary.',
          'Request Sentinel-2 and Sentinel-1 statistics for the area once Copernicus access is set up.',
          'Review model estimates with their uncertainty and provenance labels.',
          'Keep monitoring records for the verification body. Only that body can verify a project.',
        ],
        support: [
          { text: 'Project onboarding and boundaries', capability: 'solar_mrv' },
          { text: 'Copernicus Sentinel-1/2 statistics', capability: 'satellite_statistics' },
          { text: 'Provenance labels on every layer', capability: 'forest_biomass' },
          { text: 'Registry issuance of credits', capability: 'credit_issuance' },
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
          'Check a leaf photo on the phone, then ask an extension officer.',
          'Keep model outputs separate from measured records.',
        ],
        support: [
          { text: 'Crop leaf check on the phone', capability: 'crop_diagnosis' },
          { text: 'Satellite vegetation indices', capability: 'satellite_statistics' },
          { text: 'Payments to growers', capability: 'farmer_payments' },
        ],
        route: '/farmers-ai',
        cta: 'Open the crop leaf check',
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
};

export default en;
