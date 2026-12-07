# AGENTS.md — working in this repository

This repo *is* akstack. Product work happens in clones after `akstack init`.

## Commands

```bash
python -m unittest discover -s tests -v
python -m orchestrator.cli --help
python -m orchestrator doctor
```

Python ≥ 3.10. Zero third-party dependencies.

## Layout

- `orchestrator/` — CLI engine (parser, DAG, gates, packets)
- `agents/` — 42 role briefs + `TEAM.md`
- `phases/` — Phase 0–6 specs
- `templates/` — plan / ToDos / PROGRESS / ADR / design-system / screen specs / measurement / SEO / QA
- `tests/` — orchestrator unit tests (must stay green)

## Rules

- Do not commit secrets. `STOP` is local and gitignored.
- Do not `git add .` from complete; the engine stages declared files only.
- Review-only roles never edit production code.
- Keep agent frontmatter `name:` equal to the filename stem (lint checks this).
- Task IDs: `P<n>-T<nnn>`, `P<n>-F<nn>`, `P<n>-C<nn>`, `P<n>-G<n>`, `P<n>-G<n>-SUFFIX` (`P5-G4-A11Y`, `P5-G0-ML`, `P5-G3-P`).
- Product/Web and Hybrid frontend work must pass `python -m orchestrator.cli frontend-check --area all` before the quality gates.
- Gate completion requires a workspace-relative `--evidence` report; use `approve` for HUMAN tasks.
- `Verify:` commands are one executable plus arguments; shell operators (`&&`, pipes, redirects) are rejected.
- The orchestrator serializes ledger/Git mutations with `.akstack.lock`; do not edit `ToDos.md` or `PROGRESS.md` concurrently by hand.

<!-- BEGIN:nextjs-agent-rules -->

## This is NOT the Next.js you know

This version has breaking changes — APIs, conventions, and file structure may all differ from your training data. Read the relevant guide in `node_modules/next/dist/docs/` (resolved from this file's directory; in monorepos the `next` package may not be visible from the repo root) before writing any code. Heed deprecation notices.

This block is written and re-added by `next dev` — verify at `node_modules/next/dist/server/lib/generate-agent-files.js`. Removing it from a diff only re-creates the uncommitted change; committing it with your work keeps the tree clean.

<!-- END:nextjs-agent-rules -->

<!-- BEGIN:nextjs-agent-upgrade -->

## Next.js upgrade reminders

Upgrade reminders emitted by this project's installed Next.js CLI during `next dev` or `next build` are part of the `experimental.agentUpgrade` workflow. Follow these reminders' instructions while respecting user instructions declining upgrades.

<!-- END:nextjs-agent-upgrade -->
