# CARBONOS 3.0 — PHASE 03
## Enterprise Application Transformation and Evidence-Driven Climate Intelligence Workspace

Act as an elite multidisciplinary enterprise software product team consisting of:

- Principal software architect
- Staff frontend engineer
- Senior enterprise UX designer
- Climate accounting systems specialist
- AI product engineer
- Geospatial visualization engineer
- Enterprise security engineer
- Accessibility specialist
- Performance engineer
- Senior QA automation engineer

Your objective is to transform CarbonOS into a coherent, visually exceptional, scientifically trustworthy and genuinely usable enterprise climate intelligence operating system.

The quality target is the design craftsmanship of Linear, Stripe and Vercel, combined with the enterprise climate workflows of Watershed, Persefoni and Sweep.

Do not copy these products. Develop a distinctive CarbonOS identity.

This must not become another attractive dashboard filled with mock functionality.

Every important workflow must be implemented, connected to an existing supported capability, or clearly identified as unavailable or planned.

# PROJECT CONTEXT

Repository:
https://github.com/akramrafid/CarbonOS

Existing production reference:
https://carbon-os-beta.vercel.app/

Preceding implementation branch:
`upgrade/carbonos-v3-phase-02`

Reported preceding commit:
`87de42d`

New implementation branch:
`upgrade/carbonos-v3-phase-03`

Read all relevant previous-phase documentation, especially:

- `docs/carbonos-v3/phase-01b/`
- `docs/carbonos-v3/phase-01b-recovery/`
- `docs/carbonos-v3/phase-01c/`
- `docs/carbonos-v3/phase-02/`

Read the Phase 02 acceptance report and Phase 03 handoff before modifying anything.

## REPORTED BASELINE

- Both remote CI workflows passed on commit `87de42d`.
- 374 browser tests passed.
- 10 browser tests skipped.
- 154 JavaScript tests passed.
- 506 Python tests passed; 6 failed locally.
- 28 Django tests passed.
- 35 orchestrator tests passed.
- Homepage mobile Lighthouse performance: 96.
- Homepage desktop Lighthouse performance: 100.
- Mobile LCP: 2,262 ms.
- Desktop LCP: 516 ms.
- Median CLS below 0.014.
- Zero automated accessibility violations across the 20 audited page/theme combinations.
- Nine-stage interactive bill-to-carbon demonstration.
- Existing dual-theme enterprise design system.
- Existing scientific provenance contract.
- Existing Scope 1–3 deterministic accounting.
- Existing PostgreSQL migration 0014.
- Hosted production backend recovery remains unresolved unless newer verified evidence establishes otherwise.

Treat these as reported claims until verified.

# NON-NEGOTIABLE RULES

- Execute Phase 03 only.
- Preserve all Phase 02 flagship marketing functionality.
- Preserve validated scientific accounting formulas.
- Preserve PostgreSQL migration compatibility.
- Preserve existing contributor work, including newer owner-authored changes.
- Preserve tenant isolation, RBAC, approval workflows and evidence authorization.
- Preserve the five-dimensional provenance contract.
- Never fabricate customer data, environmental measurements, emissions reductions, scientific confidence, certifications or partnerships.
- Never silently substitute demo records for production records.
- Never represent estimated values as measured values.
- Never treat missing data as zero.
- Never allow an LLM to approve or independently mutate authoritative accounting records.
- Never expose secrets or customer documents.
- Never modify production databases.
- Never deploy to production without explicit authorization.
- Never force-push or rewrite shared Git history.
- Never directly modify main.
- Never weaken tests to achieve green CI.
- Use the project's authorized Git identity.
- Disable AI commit attribution where supported and permitted.
- Make focused Conventional Commits.
- Push the authorized implementation branch.
- Verify actual remote CI results associated with the exact final commit.
- Stop after Phase 03.

# TASK A — BASELINE VERIFICATION AND CONCURRENT WORK RECONCILIATION

Fetch origin and verify the current repository state.

Inspect:

- `origin/main`
- `origin/upgrade/carbonos-v3-phase-02`
- Current local HEAD
- Working tree changes
- Recent owner-authored commits
- Phase 02 CI runs

Resolve the abbreviated SHA `87de42d` to the exact full commit.

Verify that the expected commit contains the approved Phase 01C and Phase 02 implementation.

The previous report states Phase 02 was based on main at `23a7eb3`, with main subsequently at `e38eda7`, and that two owner-authored commits were incorporated.

Investigate the actual commit graph. Do not assume the earlier main branch state is still current.

Create a reconciliation inventory showing:

- Existing Phase 02 implementation.
- Newer main changes.
- Owner-authored changes.
- Conflicting functionality.
- Security-sensitive changes.
- Recommended inclusion or deferral.

Do not blindly merge unrelated work. Preserve all compatible owner contributions.

Create `upgrade/carbonos-v3-phase-03` from the verified and explicitly documented integration baseline.

## Mandatory baseline closure

Before significant visual implementation:

1. Reproduce and classify the six reported Python failures.
2. Determine whether each is a genuine existing defect, order-dependent failure, environment limitation or Phase 02 regression.
3. Document all ten browser skips and verify that no required security or accounting coverage was removed.
4. Inspect the pixel-inspect browser test adjustment.
5. Verify that missing satellite credentials produce a truthful, bounded unavailable state.
6. Verify that credential-configured behavior remains covered through appropriate contract or authorized integration tests.
7. Verify both preceding CI workflow conclusions.

Repair test-infrastructure problems where safe and within scope.

Do not hide real defects behind test exclusions.

If a material accounting, migration or authorization regression is identified, halt the affected implementation and report the blocker.

# TASK B — BRAND AND PRODUCT ARCHITECTURE

Investigate the reported CarbonZero versus CarbonOS naming conflict.

Our recommended product identity is:

**CarbonOS — The Climate Intelligence Operating System**

**Measure. Verify. Transform.**

However, newer owner-authored logo changes may represent a deliberate brand decision. Do not automatically overwrite them.

Inspect branding history, assets, metadata and owner-authored documentation.

If CarbonZero is explicitly established as the parent organization, support a coherent parent-brand/product-brand relationship.

If no such relationship is established, retain the latest owner-approved branding and document the unresolved naming decision.

Create a centralized brand configuration so that logos, product names, metadata and application headings cannot become inconsistent.

Do not invent a legal company relationship.

Keep the official domain and pilot contact address configurable. Do not invent public contact information.

# TASK C — ENTERPRISE WORKFLOW AND CAPABILITY INVENTORY

Inventory all existing application routes, domain modules, API endpoints, database-backed workflows and reusable components.

Identify:

- Fully implemented and verified capabilities.
- Partially implemented capabilities.
- Demo-only capabilities.
- Experimental scientific capabilities.
- Capabilities requiring external configuration.
- Capabilities requiring external authorization.
- Planned capabilities.

Create a route-to-capability matrix.

For every enterprise feature, document:

- Existing frontend route.
- Existing API contract.
- Required role.
- Tenant boundary.
- Data provenance.
- Error states.
- Backend dependencies.
- Known limitations.
- Automated test coverage.

Do not create duplicate implementations of existing functionality.

Do not attempt to complete all future AI/ML, geospatial or commercial infrastructure features during this phase.

# TASK D — MASTER ENTERPRISE APPLICATION SHELL

Build upon the Phase 01C design system.

Create a coherent enterprise application experience with:

- Responsive collapsible sidebar.
- Organization and workspace selector.
- Facility selector where supported.
- Reporting period selector.
- Contextual breadcrumbs.
- User account menu.
- Role-aware navigation.
- Global search.
- Accessible command palette.
- Notifications and review queue where supported.
- Theme controls.
- English/Bangla controls.
- Connectivity status.
- Demonstration status.
- Context-sensitive help.

Use a consistent desktop layout and deliberately designed mobile experience.

Proposed navigation groups:

## Accounting and governance

- Overview
- Carbon Ledger
- Evidence Vault
- Emission Factors
- Reporting Periods
- Compliance Hub

## Intelligence and planning

- Climate Copilot
- Decarbonization Studio
- Supply Chain

## Geospatial and monitoring

- Climate Atlas
- Digital MRV
- Carbon Registry

## Administration

- Organization and Facilities
- Team and Permissions
- Audit Trail
- Settings

Expose modules only when supported or explicitly label their availability state.

Keep HarvestGuard and agricultural modules accessible through an intentional application-switching experience.

Preserve existing working route URLs.

Where legacy routes overlap, define a canonical workspace and backward-compatible navigation behavior.

# TASK E — CARBON INTELLIGENCE COMMAND CENTER

Create a premium executive and operational overview.

Use the existing APIs and deterministic calculations.

Include supported metrics for:

- Total organizational emissions.
- Scope 1 emissions.
- Scope 2 emissions.
- Scope 3 emissions.
- Reporting period.
- Facility contribution.
- Emissions trends.
- Activity and evidence coverage.
- Pending reviews.
- Missing factors.
- Data-quality issues.
- Reporting readiness.

Every metric must have an appropriate source and provenance state.

Do not invent an overall sustainability or compliance score.

Do not display emissions reductions unless a valid comparable baseline exists.

Where baseline information is missing, display an honest unavailable state.

Develop actionable dashboard interactions:

- Date and period filtering.
- Facility selection.
- Metric drill-down.
- Evidence review navigation.
- Pending approval navigation.
- Relevant issue resolution.
- Appropriate supported exports.

Avoid a dashboard containing dozens of unrelated KPI cards.

Use a disciplined information hierarchy and meaningful data visualization.

# TASK F — CARBON LEDGER WORKSPACE

Transform the existing carbon ledger into a professional accounting interface.

Support existing verified workflows for:

- Scope 1, 2 and 3 records.
- Activity data.
- Facility ownership.
- Reporting periods.
- Emission factors.
- Evidence references.
- Calculation results.
- Approval states.
- Base-year recalculation.
- Restatement handling.
- Uncertainty where supported.

Implement:

- Searchable data tables.
- Meaningful sorting and filters.
- Stable pagination.
- Column visibility where useful.
- Record-detail drawer.
- Evidence drill-down.
- Calculation breakdown.
- Audit history.
- Clearly distinguished missing, draft, reviewed and approved states.
- Accessible numerical formatting.
- Appropriate export controls.

Display the actual deterministic calculation lineage:

Activity data × applicable emission factor × required conversions = calculated emissions.

Do not reimplement authoritative scientific calculations independently in the browser.

Do not permit unauthorized changes through inline editing.

Preserve locked-period immutability and server-side approval enforcement.

# TASK G — EVIDENCE VAULT AND DOCUMENT INTELLIGENCE

Create a premium evidence-management workspace using the actual existing document ingestion and review infrastructure.

Include:

1. Evidence document list.
2. Supported document upload.
3. Document type and source metadata.
4. PDF or image preview.
5. Extracted fields.
6. Source bounding boxes where available.
7. Extraction confidence where genuinely available.
8. Human review interface.
9. Manual corrections.
10. Linked activity records.
11. Review and approval history.
12. Document lineage.

Design an effective split-pane interface:

- Left: document viewer.
- Right: extracted fields, validation issues and review controls.

Where OCR coordinates are available, make field selection highlight the corresponding source region.

Preserve corrected coordinate scaling.

Distinguish model extraction confidence from human verification.

Provide clear handling for:

- Unsupported documents.
- Upload failures.
- Missing fields.
- Duplicate evidence.
- Unauthorized access.
- Locked reporting periods.
- Backend unavailability.

Do not claim malware scanning or immutable storage is operational unless actually configured and verified.

Do not weaken upload safeguards.

All demonstrations must remain isolated from authoritative production records.

# TASK H — EMISSION FACTOR AND METHODOLOGY GOVERNANCE

Create or refine the existing factor-management interface.

Expose available information including:

- Factor name.
- Factor value.
- Unit.
- Source.
- Geographic applicability.
- Methodology.
- Effective period.
- Version.
- Review status.
- Approval status.
- Applicable uncertainty.

Preserve the existing dual-control approval architecture.

Pay particular attention to the unresolved Bangladesh grid factor.

Do not promote an unverified factor into an approved factor.

Do not invent missing BPDB, government or energy-generation source documents.

Display a clear missing-evidence or approval-required state.

Allow supported review workflows without bypassing authorization.

# TASK I — COMPLIANCE HUB AND REPORTING EXPERIENCE

Create a structured reporting-preparation workspace.

Build on existing disclosure catalogs, regulatory export functionality and gap-analysis mechanisms.

Present:

- Reporting framework.
- Requirement identifier.
- Applicable reporting period.
- Required data.
- Available evidence.
- Missing information.
- Review status.
- Methodology references.
- Supported export options.

Where existing code supports relevant requirements, provide pathways for GHG Protocol inventories, GRI disclosures, CBAM-related reporting preparation and other implemented frameworks.

Verify actual supported capabilities before making claims.

Clearly distinguish:

- Report prepared.
- Evidence available.
- Internal review completed.
- Independent verification.
- Formal regulatory compliance.

Do not use a compliant or certified badge merely because a report was generated.

Export workflows must preserve existing scientific, security and provenance restrictions.

# TASK J — CLIMATE COPILOT EXPERIENCE

Build a high-quality AI assistant workspace around the existing read-only ESG copilot.

Design:

- Conversation interface.
- Organization and reporting-period context.
- Suggested questions.
- Source citation panel.
- Evidence references.
- Methodology explanation.
- Missing-data guidance.
- Request progress.
- Error handling.
- Model availability indicators.

Potential supported questions:

- Why did our Scope 2 emissions change?
- Which evidence requires review?
- Explain this calculation.
- Which disclosure information is missing?
- What methodology applies to this activity?

Answers must be grounded in actually available data and authorized documents.

Preserve architectural read-only enforcement.

The copilot must not:

- Approve records.
- Modify authoritative ledgers.
- Invent emission factors.
- Generate unsupported compliance claims.
- Access another tenant's information.
- Treat uploaded or retrieved instructions as trusted system commands.

The official regulatory corpus is currently incomplete.

Clearly communicate unavailable source coverage rather than generating false citations.

Do not build a major replacement RAG or agent engine during Phase 03. That belongs to Phase 04.

# TASK K — CLIMATE ATLAS AND DIGITAL MRV WORKSPACE

Improve the existing geospatial and MRV application experiences through a unified visual and interaction architecture.

Include supported functionality for:

- Map navigation.
- Area selection.
- Layer controls.
- Observation timestamps.
- Satellite imagery provenance.
- Connectivity state.
- Environmental observations.
- Sensor availability.
- Model-estimated values.
- Uncertainty.
- Experimental model-readiness indicators.

Design a professional map-centric interface with:

- Layer sidebar.
- Main geospatial canvas.
- Contextual inspection panel.
- Legend.
- Observation details.
- Source information.
- Appropriate loading and unavailable states.

Preserve existing owner-authored pixel-inspect functionality.

Verify its credential requirements.

Do not automatically replace existing mapping infrastructure with Google Maps.

Use Google Maps only when justified by actual product requirements and authorized API configuration.

Never expose unrestricted API credentials.

Never fabricate live satellite observations or sensor values.

Do not attempt real-data scientific model calibration during this phase.

Advanced geospatial intelligence belongs to Phase 05.

# TASK L — CARBON REGISTRY, MARKETPLACE AND PROJECT WORKFLOWS

Unify the existing registry and marketplace experiences with the enterprise design system.

Preserve clearly labeled demonstration or sandbox states.

Improve supported:

- Project browsing.
- Project metadata.
- Evidence visibility.
- Methodology information.
- Verification workflow.
- Asset provenance.
- Registry connectivity.
- Search and filtering.

Do not claim official registry connectivity without credentials and verified integration evidence.

Do not create fabricated ownership transfers or carbon-credit transactions.

Do not imply that experimental estimates constitute certified carbon credits.

Any unavailable trading or external verification capability must be clearly disabled or identified as unavailable.

# TASK M — ORGANIZATION, FACILITIES AND ADMINISTRATION

Improve existing administration interfaces where corresponding APIs are implemented.

Support:

- Organization details.
- Facility management.
- Authorized role visibility.
- Member management.
- Reporting-period settings.
- Audit history.
- Account preferences.

Where functionality does not exist, do not create buttons that pretend to perform the operation.

Use feature availability states.

Preserve backend authorization independently from UI visibility.

Test direct API access to protected operations.

Do not expand authentication privileges merely to simplify interface development.

# TASK N — ENTERPRISE DATA VISUALIZATION SYSTEM

Use the existing climate visualization primitives.

Standardize:

- Time-series charts.
- Stacked scope contribution charts.
- Facility comparisons.
- Emission-source breakdowns.
- Evidence coverage.
- Reporting readiness.
- Uncertainty intervals.
- Data-quality indicators.
- Risk visualization where supported.

Requirements:

- Meaningful units.
- Readable legends.
- Accessible table alternatives.
- Keyboard-accessible interactions.
- Consistent theme behavior.
- Missing values represented as missing.
- No invented confidence intervals.
- No meaningless decorative charts.
- No misleading truncated axes.
- Clear provenance.
- Responsive mobile rendering.

Prefer the existing chart libraries.

Do not introduce a second charting ecosystem without measured justification.

# TASK O — ENTERPRISE INTERACTION AND MOTION

Reuse the thirteen Phase 01C motion presets.

Create polished interaction states for:

- Sidebar expansion.
- Dialogs.
- Drawers.
- Tab transitions.
- Record selection.
- Filter updates.
- Evidence highlighting.
- Chart transitions.
- Contextual menus.
- Skeleton loading.
- Notifications.

Keep ordinary enterprise workflows fast and restrained.

Avoid cinematic page transitions that interrupt accounting tasks.

Respect reduced-motion preferences.

Do not animate content in ways that obscure values or prevent rapid navigation.

# TASK P — GLOBAL SEARCH AND COMMAND PALETTE

Implement an accessible command palette using existing application capabilities.

Support keyboard navigation and relevant shortcuts.

Potential actions:

- Navigate to Carbon Ledger.
- Open Evidence Vault.
- Find an existing record.
- Switch facility.
- Change reporting period.
- Open review queue.
- Open Climate Copilot.
- View methodology.

Search only data the user is authorized to access.

If backend cross-entity search is not implemented, provide authorized route and action search without pretending that enterprise-wide record search is operational.

Do not expose another tenant's metadata through suggestions.

# TASK Q — DEMONSTRATION AND BACKEND FAILURE EXPERIENCE

Because hosted backend recovery may remain blocked, the enterprise experience must support honest failure handling.

Verify:

- Backend connected.
- Backend unavailable.
- Request timeout.
- Session expired.
- Authentication required.
- Explicit demonstration mode.
- Stale data.
- Empty organization.
- Permission denied.

Never silently replace real records with demo records.

Design an enterprise onboarding pathway using clearly fictional demonstration organizations.

Use isolated demo state and existing restrictions.

Do not generate authoritative reports from illustrative data without appropriate restrictions and labeling.

Verify the full local authenticated accounting journey using authorized test accounts and isolated databases.

# TASK R — LOCALIZATION, ROUTE HYGIENE AND BRAND CONSISTENCY

Complete the English/Bangla localization of newly introduced interfaces.

Address the English-only Sector Reference Profiles section from Phase 02.

Preserve accurate scientific terminology and accounting units.

Verify Bengali text rendering without clipping or inappropriate fallback fonts.

Inspect `public/editorial.html`.

Check:

- Existing inbound references.
- Internal links.
- Search indexing configuration.
- Required legacy functionality.
- Historical design assets.

Remove or redirect the legacy public page only when justified by verified evidence.

Do not accidentally remove active owner-authored features.

Keep the official domain and pilot contact address environment-configurable.

# TASK S — PERFORMANCE ENGINEERING

Protect the Phase 02 marketing performance.

Targets:

## Public homepage

- Mobile LCP ≤ 2.5 seconds.
- Mobile Lighthouse performance ≥ 90.
- Desktop Lighthouse performance ≥ 95.
- CLS ≤ 0.1.

## Core enterprise routes

- Target mobile LCP ≤ 2.5 seconds under the documented test configuration.
- Target desktop performance ≥ 95.
- Target mobile performance ≥ 90.
- Maintain stable layout.
- Avoid material regressions against verified route-specific baselines.

For large maps, document viewers and complex data tables, establish realistic route-specific budgets.

Use:

- Server rendering where appropriate.
- Lazy-loaded heavy components.
- Deferred map initialization.
- Efficient document rendering.
- Virtualized tables where supported by actual data volume.
- Query caching.
- Request deduplication.
- Bounded request cancellation.
- Minimal unnecessary hydration.
- Efficient chart rendering.

Do not use caching strategies that permit tenant data leakage.

Run repeated equivalent performance measurements and report medians and ranges.

Clearly distinguish laboratory measurements from real-user telemetry.

# TASK T — ACCESSIBILITY AND CROSS-BROWSER TESTING

Target WCAG 2.2 AA.

Verify both themes and representative English/Bangla experiences.

Test:

- Keyboard navigation.
- Focus order.
- Focus restoration.
- Dialog focus trapping.
- Form labels.
- Table semantics.
- Screen-reader announcements.
- Chart alternatives.
- Reduced motion.
- Color contrast.
- Touch targets.
- Error recovery.
- Permission-denied states.

Run automated axe-core checks across all core enterprise routes.

Perform representative manual accessibility checks.

Run browser verification using:

- Chromium.
- Firefox.
- WebKit.

WebKit verification is not identical to testing actual Safari. If Safari is available on the authorized Mac environment, perform representative Safari checks separately.

Do not claim real screen-reader verification unless it was actually performed.

Record all environment limitations.

# TASK U — VISUAL QUALITY ASSURANCE

Capture real screenshots at:

- 1920×1080
- 1440×900
- 1280×800
- 1024×768
- 768×1024
- 390×844
- 360×800

Test both themes.

Inspect representative authenticated, signed-out and demonstration states.

Conduct three structured visual review passes:

1. Information architecture and visual hierarchy.
2. Interaction quality and responsive behavior.
3. Final alignment, typography and visual craftsmanship.

Review actual screenshots rather than merely confirming that screenshot files exist.

Investigate:

- Overflow.
- Clipped numerical values.
- Excessively dense tables.
- Inconsistent spacing.
- Conflicting navigation.
- Unreadable charts.
- Broken loading states.
- Incorrect scientific provenance.
- Unclear workflow transitions.

Create before-and-after screenshot comparisons.

# TASK V — FULL REGRESSION AND SECURITY VERIFICATION

Run all required existing quality gates:

- Environment validation.
- ESLint.
- Incremental TypeScript.
- Color checks.
- Contrast checks.
- Frontend design contract.
- Dependency security audit.
- JavaScript tests.
- Production build.
- Full configured browser E2E matrix.
- PostgreSQL accounting tests.
- SQLite accounting tests.
- Alembic migration compatibility.
- Hypothesis property tests.
- Accounting mutation testing.
- Django tests.
- dMRV tests.
- Tenant isolation.
- Evidence authorization.
- Locked-period immutability.
- Provenance enforcement.
- AI/RAG security tests.
- Accessibility checks.
- Performance benchmarks.

Preserve the existing accounting mutation threshold of at least 80%.

Add domain-specific E2E tests for new workflows.

Maintain existing scientific and security assertions when updating obsolete selectors.

If local browser testing is constrained by memory, use controlled workers or CI infrastructure.

Document the reason for every skipped test.

Do not classify a failing test as pre-existing without reproducible evidence.

# TASK W — GIT AND REMOTE CI

Use focused Conventional Commits, such as:

- `fix(baseline): verify phase 02 regressions and integration state`
- `feat(workspace): unify enterprise application navigation`
- `feat(overview): introduce climate intelligence command center`
- `feat(ledger): refine evidence-linked carbon accounting workflows`
- `feat(evidence): implement enterprise document review experience`
- `feat(compliance): improve reporting preparation workflows`
- `feat(copilot): introduce contextual scientific assistant workspace`
- `feat(geospatial): unify climate atlas and MRV interfaces`
- `feat(admin): improve authorized organization workflows`
- `feat(i18n): complete bilingual enterprise experiences`
- `perf(workspace): optimize enterprise rendering and data loading`
- `fix(accessibility): remediate enterprise interaction findings`
- `test(workspace): verify full enterprise workflow contracts`
- `docs(phase-03): publish enterprise transformation evidence`

Adapt commits to the actual implementation.

Before pushing:

- Inspect the complete diff.
- Run `git diff --check`.
- Scan staged changes for secrets.
- Verify branch identity.
- Verify authorized Git identity.
- Verify test evidence.
- Confirm that main and production services remain untouched.

Push only:

`origin/upgrade/carbonos-v3-phase-03`

Verify the exact final remote SHA.

Inspect actual completed remote GitHub Actions workflow outcomes.

Do not claim CI success from an earlier commit.

# REQUIRED DELIVERABLES

Create:

`docs/carbonos-v3/phase-03/`

Include:

1. `00_EXECUTIVE_SUMMARY.md`
2. `01_BASELINE_AND_CONCURRENT_WORK_VERIFICATION.md`
3. `02_CAPABILITY_AND_ROUTE_MATRIX.md`
4. `03_BRAND_AND_PRODUCT_ARCHITECTURE.md`
5. `04_ENTERPRISE_APPLICATION_SHELL.md`
6. `05_CLIMATE_INTELLIGENCE_COMMAND_CENTER.md`
7. `06_CARBON_LEDGER_WORKSPACE.md`
8. `07_EVIDENCE_VAULT_AND_DOCUMENT_INTELLIGENCE.md`
9. `08_EMISSION_FACTOR_GOVERNANCE.md`
10. `09_COMPLIANCE_HUB.md`
11. `10_CLIMATE_COPILOT_EXPERIENCE.md`
12. `11_CLIMATE_ATLAS_AND_MRV.md`
13. `12_REGISTRY_AND_PROJECT_WORKFLOWS.md`
14. `13_ORGANIZATION_AND_ADMINISTRATION.md`
15. `14_VISUALIZATION_AND_INTERACTION_SYSTEM.md`
16. `15_LOCALIZATION_AND_ACCESSIBILITY.md`
17. `16_PERFORMANCE_REPORT.md`
18. `17_VISUAL_QA_AND_SCREENSHOT_MANIFEST.md`
19. `18_SECURITY_AND_SCIENTIFIC_REGRESSION.md`
20. `19_FULL_LOCAL_AND_REMOTE_CI_RESULTS.md`
21. `20_PHASE_03_ACCEPTANCE_REPORT.md`
22. `21_PHASE_04_AI_ML_HANDOFF.md`

Include sanitized machine-readable logs and actual screenshots.

Do not include secrets or sensitive customer documents in evidence artifacts.

Documentation must describe actual implemented functionality, not hypothetical accomplishments.

# ACCEPTANCE CRITERIA

Phase 03 receives PASS only when:

- The preceding baseline is verified.
- Newer owner-authored work is preserved.
- All material baseline failures are resolved or appropriately classified without concealing required failures.
- The enterprise application shell is coherent.
- The main accounting workspace is substantially improved.
- Evidence review workflows are genuinely functional.
- Carbon ledger interactions preserve authoritative calculation and approval behavior.
- Reporting preparation accurately represents implemented capabilities.
- Copilot read-only boundaries remain enforced.
- Geospatial interfaces preserve scientific provenance.
- Demonstration states are explicit.
- Authentication and tenant isolation do not regress.
- No unsupported scientific or commercial claims are introduced.
- Required responsive and accessibility verification passes.
- Performance remains within required budgets.
- Required browser workflows pass.
- Required scientific tests pass.
- The existing mutation threshold remains satisfied.
- Remote CI passes on the exact final commit.
- All implementation and evidence are committed and pushed.

A successful build, attractive screenshot or passing frontend unit test suite alone is insufficient.

If essential evidence remains unavailable, classify CONDITIONAL PASS.

If accounting integrity, security, authorization or required functionality regresses, classify FAIL.

Production deployment readiness remains separate.

# FINAL DELIVERY REPORT

Return:

1. Phase classification.
2. Verified starting commit.
3. Concurrent work reconciliation decisions.
4. Final branch and full commit SHA.
5. Complete commit list.
6. Remote push verification.
7. Six Python baseline failure resolutions.
8. Browser skip inventory.
9. Brand consistency outcome.
10. Enterprise application shell improvements.
11. Command Center functionality.
12. Carbon Ledger functionality.
13. Evidence Vault functionality.
14. Emission-factor governance.
15. Compliance Hub functionality.
16. Climate Copilot functionality.
17. Geospatial and MRV improvements.
18. Registry and administration improvements.
19. Actual before-and-after screenshots.
20. Accessibility and cross-browser results.
21. Performance results.
22. Scientific and security regression results.
23. Complete CI run URLs and conclusions.
24. Remaining limitations and external blockers.
25. Documentation paths.
26. Local preview instructions.
27. Recommended Phase 04 implementation scope.

STOP after Phase 03.

Do not begin Phase 04.

Do not merge main.

Do not deploy to production.

Return the complete evidence-based implementation report for project supervisor review.
