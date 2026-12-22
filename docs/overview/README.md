# Skills Repository Overview

This repository is a working catalog of reusable AI-assistant skills and
supporting documentation. It combines implementation guidance, product strategy,
security patterns, finance-doctrine orchestration, mobile development guidance, SDLC
documentation templates, and catalog maintenance tooling.

## Latest Update

The [22 December 2026 overall Kaizen](../kaizen/2026-12-22-overall-kaizen.md) repaired two host-dependent checks,
re-read 60 overdue source records, moved the AI, web, PHP, Kubernetes and compliance
guidance to current facts, added a gate that blocks retired AI model IDs, and gave
every active skill a routing fixture.

The [17 November community capability refresh](../updates/2026-11-17-community-capabilities.md)
documents Auto-agents 2.2.3: optional parallel lanes, bounded target integration,
separate verification slot pools, stop-before-launch handling and additional
Claude usage-limit recognition. The catalogue remains at 170 active skills.
Current validation and open source-review findings are recorded with the update;
the older results below retain their original dates and scope.

The [2026-10 Dev Engine Kaizen, pass 2](../kaizen/2026-10-engine-kaizen-pass-2/README.md)
(2026-10-31) cleared all 27 overdue source records, made the control-plane and
approval validators resolve sibling engines on any machine, added gates for
host paths, duplicate headings, broken links and source-register review dates,
and gave 42 skills their first positive routing fixture. Its final report
publishes 62.5/100 raw and capped; open items and the date-triggered gate
calendar are in the [handoff](../kaizen/2026-10-engine-kaizen-pass-2/06-next-cycle.md)
and the root `README.md`.

The [2026-10 Dev Engine Kaizen](../kaizen/2026-10-engine-kaizen/README.md)
records bounded PHP/Next.js/Compose invoice examples, Next.js tenant-isolation
repairs, Android and database currentness evidence, and native discovery
measurements. Production and public-marketplace acceptance remain scoped as
`NOT_ASSESSED` where no such proof was run.

The [2026-10-22 PHP security and runtime-upgrade update](../updates/2026-10-22-php-security-and-runtime-upgrades.md)
adds source-dated guidance for the critical PHP RCE advisories, vendor package
patching, and staged PHP 8.5 compatibility checks. The Linux operations engine
owns host and service changes; this engine owns application compatibility.

The [2026-09-19 bounded agent-contract wave](../updates/2026-09-19-engineering-kaizen-wave.md)
adds versioned context, prompt, tool-approval, action-budget and deterministic
planning utilities under `tools/ai/`; live host integration remains
`NOT_ASSESSED`.

The [2026-09-14 book-informed portfolio Kaizen](../updates/2026-09-14-book-informed-kaizen.md)
added scenario-led engineering, measurable NFR, human-owned AI, review/recovery,
design-system, website, SRS, and technical-proposal guidance without importing
full source text.

The [2026-09-11 Matt Pocock skills comparison](../sept-matt-pocock/README.md) produced a completed
repository-level Kaizen without importing a second catalogue: invocation ownership,
decision-frontier questioning, persistent domain language, tracer-bullet work graphs, systematic
bug diagnosis, deep-module design, and two-axis review now have canonical owners and deterministic
gates. The completion record keeps production and independent evidence gaps `NOT ASSESSED`.

The [2026-09-06 Kaizen cycle](../audits/2026-09-06-kaizen/portfolio-progress.md)
repairs portfolio path resolution, evidence-gate coverage and portable
contract checks. Its evidence distinguishes structural checks from product proof.

The 2026-09-05 enterprise Java addition established one consolidated Java/JVM
route for language and runtime engineering, Spring and Jakarta EE, persistence,
Oracle integration, build/test/security, production diagnostics, deployment,
and staged modernisation. Current platform facts live in a dated source register;
generic architecture, data, security, cloud, SaaS, AI, and finance decisions
remain with their existing owners.

The 2026-08-16 seeding retrospective strengthened full-coverage SaaS seeding
with explicit run classes, schema-compatibility gates, controlled writer-gap
exceptions, branch/facility scope, deterministic time windows, hierarchy
closure checks, partial-failure ledgers, and per-runner replay/reset tests.

The 2026-08-16 POS operations addition established a live ERP POS engineering
route for the three operational POS surfaces, tenant-wide default customers,
product-to-finished-stock identity, manufacturing-versus-sale stock timing,
canonical posting, permissions, idempotency, and reconciliation evidence.

The 2026-08-02 coding-agent optimisation addition added a device-aware workflow
for safely tuning Codex and Claude Code, with a secret-free inventory script,
thin runner adapters, routing fixtures, and rollback-aware verification.

The 2026-06-21 WWDC26 modernization updated the existing Apple and mobile skills
without adding new active entrypoints. The catalog now routes current Apple work
through iOS development, AI/ML, App Intents/Siri/Spotlight, quality/release,
security, StoreKit, PWA/Safari, KMP, and mobile operations guidance, while
presentation-layer Apple UI guidance lives in the external
<a href="https://github.com/peterbamuhigire/chwezi-design-engine" target="_blank" rel="noopener noreferrer">Chwezi Design Engine</a>.

## What Is Here

| Area | Location | Notes |
| --- | --- | --- |
| Main skill catalog | `skills/` | Broad software, AI, SaaS, mobile, security, UX, and product skills. |
| Finance doctrine | External <a href="https://github.com/peterbamuhigire/chwezi-accounting-doctrine" target="_blank" rel="noopener noreferrer">Chwezi Accounting Doctrine</a> | Canonical accounting, audit, reporting, IFRS, controls, and close guidance is loaded from the external engine. |
| SDLC initialization | `00-meta-initialization/` | Entry-point project documentation workflow and examples. |
| Routing docs | `docs/skill-routing-index.md` | Human-readable consolidation and routing policy. |
| Alias data | `docs/skill-aliases.yml` | Machine-readable skill alias map. |
| Source registers | `docs/source-registers/` | Dated official/current references for volatile platform, AI, security, and framework facts. |
| Quality gates | `docs/quality-gates/` | Release blockers and engineering anti-slop governance. |
| Full workflow example | `examples/full-stack-saas-reference/` | FieldOps Ledger end-to-end SaaS evidence pack. |
| Delivery templates | `templates/delivery-dod/` | Reusable evidence-pack template for implementation deliverables. |
| Maintenance scripts | `scripts/` | Catalogue guardrails, routing smoke test, source-register and content-hygiene checks, engine-root resolver, control-plane and approval validators, installer and setup helpers. |
| Engine control plane | `docs/engine-control-plane.json`, `skills/sdlc-meta/engine-control-plane/` | Shared agents, commands, hooks, evidence, handoffs, and bounded recovery across the twelve registered engines. |
| CI gates | `.github/workflows/skill-guardrails.yml` | Runs the validation steps (guardrails, tests, routing, fixture coverage, collisions, control plane, source registers, hooks, contract gate) on every push and PR. |
| Kaizen evidence | `docs/kaizen/` | Scope, baseline, backlog, experiments, validation, final report and next-cycle handoff for each cycle; the latest is `2026-12-22-overall-kaizen.md`. |
| Documentation index | `docs/README.md` | Where each kind of record lives. |
| Integrator + client docs | `docs/USING-IN-A-PROJECT.md`, `docs/CLIENT-VALUE-BRIEF.md` | How to apply the catalogue in a real repo; plain-language client value. |
| Long-form references | `claude-guides/`, `blog-posts/` | Companion writing. Book extractions are never stored (see `AGENTS.md`). |

## How To Work In This Repo

1. Identify the relevant skill or routing entry.
2. Read the skill `SKILL.md` and only the references needed for the task.
3. Keep skill frontmatter concise and accurate.
4. Update routing docs when a parent skill absorbs or supersedes another skill.
5. Run the gates before finishing catalog maintenance. The two quick ones are below;
   the full set that CI runs, with what each needs, is in the root `README.md`
   under "Verify":

   ```sh
   python3 -X utf8 scripts/skill_catalog_guardrails.py --report-only
   python3 -X utf8 scripts/routing_smoke_test.py --report-only
   ```

## Current Catalog Policy

- Active roots are `skills/` and `00-meta-initialization/`.
- Target active catalog size is 150-180 skills (raised from 170 on 2026-09-24).
- The guardrail hard cap is 200 active `SKILL.md` files.
- Finance doctrine is canonical in the external <a href="https://github.com/peterbamuhigire/chwezi-accounting-doctrine" target="_blank" rel="noopener noreferrer">Chwezi Accounting Doctrine</a>
  engine; reference-only checkouts stay outside the runtime skill catalog.
- Current active catalog size is 171 skills. (`tenant-document-numbering` was added on 2026-11-05;
  `reporting-and-export-engineering` on 2026-11-08.) The 2026-09-24 consolidation merged 18 overlapping
  skills into references of their owners; the hard cap remains 200.
- Current routing smoke-test suite (measured 2026-12-22) contains 254 fixtures, with 91.7%
  precision@1 (233/254) and 100% precision@3 (254/254). The earlier 96% figure came from a
  smaller fixture set; the target of at least 95% top-1 is not met on the larger set, and CI
  enforces a floor of 89% (`--min-rank1 89`). The proxy is lexical, not live model routing.
- Inactive aliases are retained as `ALIAS.md` and routed through
  `docs/skill-aliases.yml`.
- Duplicate finance entrypoints under `skills/finance/` have been deactivated
  and route to retained finance references or the external finance engine.

## Enforced Invariants

The catalogue is a gated engine, not just a document set. CI
(`.github/workflows/skill-guardrails.yml`) fails the build on:

- duplicate frontmatter names, over-cap active count, oversized `SKILL.md`,
  over-length descriptions, malformed frontmatter;
- broken `references/`/`templates/` links and stale or dangling aliases;
- host-specific paths in active content, new duplicate `##` headings and new
  broken relative links under the active roots (ratchets in `docs/quality-gates/`
  that may only shrink);
- a fixtured routing task whose expected skill drifts out of its top matches, a
  rank-1 precision below the floor, a fixture that leaks its expected skill name,
  more than one skill without a positive fixture, or a non-allow-listed
  description collision (routing precision is measured, not assumed);
- an active source record past its review date;
- a malformed control-plane registry, a failing hook test, or a missing evidence
  declaration in any active skill.

Meaningful implementation work also carries a Delivery Definition of Done pack
(`skills/sdlc-meta/skill-composition-standards/references/delivery-definition-of-done.md`):
tests, release plan, rollback plan, runbook, and maintenance notes, so output is
operable by a team that did not write it.

## Related Docs

- [Project brief](PROJECT_BRIEF.md)
- [Tech stack](TECH_STACK.md)
- [Architecture](ARCHITECTURE.md)
- [Plans index](../plans/INDEX.md)
- [Next features](../plans/NEXT_FEATURES.md)
- [Agent guide](../../AGENTS.md)
- [Using the catalogue in a project](../USING-IN-A-PROJECT.md)
- [Client value brief](../CLIENT-VALUE-BRIEF.md)
- [Production-readiness audit](../evaluation/2026-05-30-production-readiness-audit.md)
- [Documentation index](../README.md)
- [Kaizen evidence, December 2026](../kaizen/2026-12-22-overall-kaizen.md)
- [Kaizen evidence, pass 2](../kaizen/2026-10-engine-kaizen-pass-2/README.md)
