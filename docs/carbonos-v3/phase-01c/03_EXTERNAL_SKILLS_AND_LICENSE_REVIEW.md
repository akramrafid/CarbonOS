# Phase 01C — External Skills & License Review

## 1. Governance Policy

All five referenced external skill repositories were inspected directly via authenticated GitHub API (`gh api`) for exact repository commit SHAs, maintenance timestamps, license terms, and security/operational suitability.

**Hard Security & Licensing Rules Applied:**
- Zero unreviewed third-party scripts or runtime packages were installed into `package.json`, `requirements.txt`, or CI workflows.
- Proprietary or commercially restricted packages are rejected.
- Only conceptual architectural checklists and non-copyrightable engineering principles (such as Core Web Vitals measurement discipline and WCAG 2.2 AA verification) inform internal CarbonOS guidelines.

## 2. Verified Repository Inspection Matrix

| Repository | Inspected Default-Branch SHA | Last Push (UTC) | GitHub Stars | Root SPDX / License Structure | Security & Suitability Assessment | Decision |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `anthropics/skills` | `c82f95bc9d46711013adb11f692bcd915f559ce0` | `2026-12-04` | `205,771` | `NONE` (Split: Apache-2.0 reference skills; proprietary `LICENSE.txt` for `docx`/`pdf`/`pptx`/`xlsx` skills) | Mixed licensing requires strict isolation; document-processing skills are proprietary and unneeded for CarbonOS frontend. | **Reference concepts only; DO NOT install or vendor.** |
| `vercel-labs/agent-skills` | `5a37a6329fbad3666c3207392a6a7c0110e92efb` | `2026-11-20` | `35,651` | `NONE` at repo root (MIT declared in skill metadata) | High-signal React/Next.js performance patterns (avoiding render-blocking preloads, font optimization, waterfall elimination). | **Reference React/Next.js optimization principles only; zero runtime deps added.** |
| `addyosmani/web-quality-skills` | `afa8da942115f2961fdbfa80807ea0b232ff6c00` | `2026-08-24` | `3,187` | `MIT` | Clean, measurement-first Core Web Vitals, Lighthouse 3-run median benchmarking, and WCAG 2.2 AA audit methodology. | **Adopt measurement-first quality checklists conceptually; do not execute external scripts.** |
| `nextlevelbuilder/ui-ux-pro-max-skill` | `a3cceff753ff78e86908584bf1c36e4fbfb4365b` | `2026-12-08` | `161,010` | `MIT` | Broad heuristic catalog of typography/color pairings, but includes local Python/CLI helper scripts and opinionated landing templates that risk generic output if copied blindly. | **Reference typography/palette heuristics cautiously; DO NOT install or run external scripts.** |
| `remotion-dev/skills` | `95b307d6c8b2de01548b5c8f8a1e396c18c83bbd` | `2026-12-07` | `8,994` | `NONE` (Remotion core runtime carries commercial company license requirements for teams > 3 people) | Programmatic video rendering is out of scope for CarbonOS web UI and introduces commercial licensing exposure. | **REJECT — Do not install, vendor, or adopt.** |

## 3. Dependency Integrity Verification

- `package.json` dependencies added in Phase 01C: **`0`** (used existing `next/font/google`, `framer-motion`, `lucide-react`, and Tailwind CSS).
- `npm run audit:deps`: **`0` vulnerabilities** across all dependency trees.
- Python dependencies added in Phase 01C: **`0`**.
