# Next Features

This file tracks the next practical work for the skills repository.

## Critical Priority

The [bounded agent-contract wave](../updates/2026-09-19-engineering-kaizen-wave.md)
is implemented in fixture mode. The next decision is whether a named host
adapter and durable replay store are warranted; live execution evidence is
`NOT_ASSESSED`.

| Work | Why | Start Point |
| --- | --- | --- |
| Keep the active catalogue inside its target | The current count is 171 after the 2026-09-24 consolidation (167), the 2026-11-05 addition of `tenant-document-numbering` and the 2026-11-08 addition of `reporting-and-export-engineering`; the consolidation merged 18 overlapping skills (for example `strategic-compact` and `parallel-execution-optimizer` into `coding-agent-optimization`, `verification-loop` into `world-class-engineering`, three agent-evidence skills into `ai-agent-compliance-controls`) as references with inactive aliases. The target is 150-180 (raised from 170 on 2026-09-24); CI enforces the 200 hard cap. `council`/`santa-method`, `saas-seeder`/`full-coverage-saas-seeding`, `skill-composition-standards` and the two AI observability skills were reviewed and kept separate because they own distinct jobs. | Use `docs/skill-routing-index.md`, collision evidence, and `docs/skill-aliases.yml` before adding another active entrypoint. |

## High Priority

| Work | Why | Start Point |
| --- | --- | --- |
| Re-read the fast-moving source records each week | Seven records fall overdue on 2026-12-30, four more on 2027-01-06 and most platform records on 2027-01-23. CI fails from the first date. | `python scripts/check_source_register.py --as-of 2026-12-30` |
| Migrate the `ai-web-apps` examples to one AI SDK major version | They use AI SDK 4 names; versions 5 to 7 renamed the hooks, fields and response helpers. Compile the result before claiming it works. | `skills/ai/ai-web-apps/references/streaming-and-ui-patterns.md` |
| Work the remaining October handoff items | The invoice slice's contract gaps, 24 duplicate-heading skills, 84 broken links and 18 of 171 skills at full routing coverage. | `docs/kaizen/2026-10-engine-kaizen-pass-2/06-next-cycle.md` |
| Close evidence gaps exposed by the repaired contract gate | The former gate scanned only one family. Missing declarations and product evidence must be assessed in their domain, not filled with boilerplate. | `docs/audits/2026-09-06-kaizen/portfolio-progress.md` and `skills/sdlc-meta/skill-writing/scripts/contract_gate.py --all` |
| Produce applied proof for the Pocock workflow Kaizen | Repository mechanisms and deterministic fixtures are complete, but real-project outcomes, host invocation traces, fresh-agent handoffs, and independent review remain `NOT ASSESSED`. | Use `docs/sept-matt-pocock/11-kaizen-completion-record.md`; pilot one diagnosis and one decision-frontier project before the 2026-10-11 re-audit. |
| Grow the routing fixture set with each new skill | The smoke test only guards routes it has fixtures for. | Add a case to `scripts/routing_fixtures.yml` for any skill a neighbour could shadow. |
| Review inactive aliases for deeper consolidation | `ALIAS.md` preserves content, but durable material should eventually move into retained parent references. | Start with finance and data aliases from `docs/skill-aliases.yml`. |
| Complete Uganda EFRIS adapter and UAT evidence | The reusable engineering route now exists, but the authenticated URA contract, credentials, sandbox acceptance, and BIRDC production evidence are still provider-gated. | `skills/finance-accounting/electronic-fiscal-taxing/` and the ERP `docs/plans/efris-aug-26/` programme |

## Medium Priority

| Work | Why | Start Point |
| --- | --- | --- |
| Review `docs/skills-trimminhg.md` filename | The apparent typo makes discovery harder. | Rename only if references are updated in the same change. |

## Recently Completed

| Date | Work | Summary |
| --- | --- | --- |
| 2026-12-22 | Overall Kaizen | Two host-dependent checks fixed; 60 overdue sources re-read; AI, web, PHP, Kubernetes and compliance facts refreshed; retired-model gate added; every skill has a routing fixture. Evidence: `docs/kaizen/2026-12-22-overall-kaizen.md`. |
| 2026-10-31 | Dev Engine kaizen pass 2 | Cleared 27 overdue source records and added the source-register check; made the control-plane and approval validators resolve siblings from configurable roots; added host-path, duplicate-heading and broken-link ratchets; first positive routing fixture for 42 skills plus a coverage ceiling. Evidence: `docs/kaizen/2026-10-engine-kaizen-pass-2/`. |
| 2026-10-29 | Dev Engine kaizen pass 1 | Tenant-scoped invoice teaching slice, Next.js tenant-isolation repairs, Android and database currentness, portable Codex plugin manifests. Evidence: `docs/kaizen/2026-10-engine-kaizen/`. |
| 2026-09-29 | Collision gate and pinned test dependencies | `--collisions --collision-gate` with `docs/routing-collision-allowlist.yml` runs in CI; `requirements-ci.txt` pins pytest and PyYAML (added 2026-09-20), replacing the earlier "promote collisions" and "add requirements.txt" items. |
| 2026-10-22 | PHP emergency security and PHP 8.5 upgrade guidance | Added source-current critical RCE patch context, vendor-specific patch handoff, and staged app/runtime compatibility checks across the PHP and Linux skills engines. |
| 2026-09-11 | Matt Pocock workflow Kaizen | Returned the catalogue to the 170 baseline; subsequent retained hospitality coverage is now counted as 171 and is subject to the contract repair and review gate. |
| 2026-09-05 | Enterprise Java engineering capability | Added one consolidated Java/JVM route with currentness register, deep decision references, evidence templates, production diagnostics, Oracle integration, routing fixtures, and an enterprise reference scenario. |
| 2026-08-20 | Eleven-engine control plane | Registered `windows-admin-engine-skills` as the eleventh canonical engine, added its adoption contract, and extended deterministic registry validation. |
| 2026-08-16 | ERP POS sales operations | Added the live engineering route for tenant defaults, three POS surfaces, product-to-finished-stock identity, stock timing, canonical posting, permissions, idempotency, and reconciliation. |
| 2026-08-16 | Phased seeding retrospective | Added operational seeding guidance for schema-compatibility gates, controlled persistence exceptions, branch/facility scope, temporal determinism, hierarchy closure, partial failure, and per-runner contract tests. |
| 2026-08-06 | Ten-engine control plane | Added shared agent, command, hook, evidence, handoff, and bounded-recovery registry with deterministic validation. |
| 2026-08-02 | Coding-agent environment optimisation | Added a device-aware Codex and Claude Code optimisation skill with secret-free inventory, thin runner adapters, portability rules, routing fixtures, and rollback-aware validation. |
| 2026-07-17 | Python desktop-suite distribution automation | Extended `python-modern-standards` with a PyInstaller/Inno Setup reference and a manifest-driven generator that emits a launcher, shared multipackage spec, installer, PowerShell build, Windows CI workflow, signing hooks, smoke checks, and artifact evidence. |
| 2026-07-08 | July 2026 world-class upgrade build | Added root router, source register, release gates, FieldOps Ledger exemplar, delivery evidence-pack template, empty-directory disposition, research integration log, book knowledge map, and 117-fixture routing smoke baseline at precision@1 97% / precision@3 100%. |
| 2026-06-21 | WWDC26 Apple platform skill modernization | Updated active iOS/mobile skills and companion design-system Apple UI guidance for Xcode 27, Swift 6.4, Foundation Models/Core AI, App Intents/Siri, Device Hub, Safari/WebKit 27, SF Symbols 8, and release/security gates. |
| 2026-06-21 | Active catalog root repair | Removed `doctrine/skills` from default active scanning, kept it as retained reference material, validated aliases against retained/external engines, and brought guardrails to 0 findings at 142 active skills. |
| 2026-06-13 | GIZ consulting delivery controls | Added `consulting-delivery-control-room`, `document-spreadsheet-tooling-readiness`, and `world-class-bid-red-team-and-delivery-qc` to support high-stakes bid control, validated file-output readiness, and red-team release gates across engines. |
| 2026-05-30 | C#/.NET skill entrypoint | Added `csharp-dotnet-development` with distilled references for modern C#/.NET, ASP.NET Core, EF Core, MAUI, concurrency, operations, and AI integration; added a routing fixture. |
| 2026-05-30 | Production-readiness hardening | Six-point audit; extended the guardrail to catch broken references and alias drift; added CI running both gates; repaired all 55 broken references to 0; added the Delivery Definition of Done handoff gate; added the routing smoke test (precision@1 84%, @3 100%); merged the one true duplicate (172 -> 171); added integrator and client docs. See `docs/evaluation/2026-05-30-production-readiness-audit.md`. |
| 2026-05-17 | Catalog alias cleanup | Deactivated 47 legacy entrypoints by renaming `SKILL.md` to `ALIAS.md`, bringing active skills to 169 and clearing duplicate frontmatter names. |
| 2026-05-17 | README expansion | Replaced the short root landing page with a fuller guide to skill benefits, domains, routing, aliases, and maintenance rules. |
| 2026-05-17 | Documentation reconstruction | Restored root README, agent guide, overview docs, plan index, next-feature tracker, API/database notes, and update record. |

## Recommended Next Session

1. Add a routing fixture for every newly added skill, and widen coverage of the
   AI and SaaS clusters where near-synonyms cluster.
2. Pick one pair of duplicate `Anti-Patterns` sections and merge it by hand, as the
   pass-2 handoff proposes, before touching the other 19.
3. Convert the highest-value `ALIAS.md` content into retained parent
   `references/` files where the parent does not already contain the material.
