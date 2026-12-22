# Overall Kaizen, 22 December 2026

## Scope

An unattended, owner-requested cycle on this repository only, on branch `main`, starting from commit
`0567001`. It covered routing, skills, references, validators, tests, packaging, documentation,
README and LICENSE. The method was `kaizen-improvement-system`; research currentness, source
evaluation and source verification came from the Development engine. No other repository was edited.
Host: Windows 11, Python 3.12.0, Node 20.13.1.

Anthropic currency check 2026-12-22: changed. Current models are `claude-fable-5-2`,
`claude-opus-5-6`, `claude-sonnet-5-6` and `claude-haiku-5-5`.

## Results

| Check | Before (`0567001`) | After |
|---|---|---|
| Catalogue guardrails | exit 1; 156 errors, 17 warnings | exit 0; 0 errors, 17 warnings |
| Guardrail unit tests | 11 passed | 12 passed |
| `pytest tests` | 293 passed, 1 failed, 3 skipped | 334 passed, 0 failed, 3 skipped |
| Destructive-command hook tests | 17 of 61 passed | 61 of 61 passed |
| Plugin hook configuration tests | 7 of 7 | 7 of 7 |
| Source register | exit 1; 75 active, 60 findings | exit 0; 83 active, 0 findings |
| Routing smoke test | 253 fixtures; first 233 (92.1%); top three 253 | 254 fixtures; first 233 (91.7%); top three 254 |
| Skills without a routing fixture | 1 | 0 |
| Description collision gate | 0 errors, 1 allowed pair | 0 errors, 1 allowed pair |
| Contract gate | 165 scanned, 0 errors | 165 scanned, 0 errors |
| Control plane, invoice example, file budget, source ingestion, work graph, `git diff --check` | exit 0 | exit 0 |
| Auto-agents suite | 252 tests: 251 passed, 1 skipped | 252 tests: 251 passed, 1 skipped |

Precision at rank 1 fell by 0.4 points because the fixture added for `new-project` ranks in the top
three, not first: its parent skill `00-meta-initialization` scores higher on the same words. The
fixture was kept as written. The number of first-place results did not change.

Commands are those in the README under "Verify". The control-plane and approval checks also passed
against the eleven public sibling checkouts (0 findings each), and the PHP invoice fixture printed
`15 checks passed`.

## Findings and fixes

| # | Finding | Fix |
|---|---|---|
| 1 | The alias scan walked into linked worktrees under `.git` and reported 156 false errors. | The scan skips `.git`, `.claude` and the other excluded folders. Regression test added. |
| 2 | The hook tests inherited the user's hook settings, so 44 of 61 failed on a host that had switched the gate off. | The tests build a clean environment. A test runs the suite with hostile settings. The hook itself is unchanged. |
| 3 | The README, catalogue page and fixture counts disagreed with the files. | Corrected, and `tests/test_catalogue_surfaces.py` now compares them. |
| 4 | 60 source records were past review. | Each page was re-read. Unchanged records were renewed; changed ones were replaced by dated records and kept under `superseded_sources`. Two quarantined records became readable and were resolved. Nine AI model, price and SDK records were added. |
| 5 | AI skills named retired models, old prices and request shapes that current APIs reject or drop. One retry example was not valid Python. | Examples, price tables and worked costs rewritten from the provider pages. The billing example no longer prices an unknown model as the cheapest one. Incident examples use placeholders for pinned models. |
| 6 | Nothing stopped retired model IDs from returning. | `docs/quality-gates/retired-ai-models.yml` lists them. `scripts/content_hygiene.py` fails on a match, and the catalogue guardrails and CI run it. |
| 7 | Platform guidance trailed current releases: Next.js, React, PHP, Android, Kubernetes, PostgreSQL, BIND, PCI DSS and NIST AI RMF. | Updated with read dates. Clerk's deprecated route matching was replaced by a check at the resource. |
| 8 | `new-project` had a placeholder description, so an agent had nothing to route on. | Rewritten, with a fixture and two owned negatives. The CI ceiling for uncovered skills went from 1 to 0. |
| 9 | `AGENTS.md` said the local settings file was tracked. It is not. | Corrected. Old versions remain in the public history. |
| 10 | The LICENSE copyright line differed from the owner's wording, and the Claude plugin manifest had no licence field. | Copyright line set, `"license": "MIT"` added. MIT terms are unchanged. |

No check was loosened, skipped or removed. This repository tracks no generated distribution bundle:
the plugin manifests point at the skill folders.

## Model policy

The Codex pin stays at `gpt-6.3-astra`, with `gpt-6.1-terra` as the fallback. Both are in the OpenAI
catalogue read on 2026-12-22, and the installed Codex CLI (0.177.4) meets the stated minimum of
0.177.1. Decision: retain. No comparison was run, and account entitlement is `NOT_ASSESSED`.

## Not assessed

- No live call was made to any model provider. AI examples were checked against documentation; the
  Python blocks were also parsed and the PHP client linted.
- No Android, Next.js, Compose, Kubernetes or BIND build or deployment was run.
- MySQL 8.4.13.1: no readable release notes, so whether it fixes the November 2026 Oracle issues is
  unknown. Oracle lists 8.4.0 to 8.4.13 as affected.
- Codex plugin discovery counts (130 and 165) have not been re-measured on Codex CLI 0.176 or later.
- The legacy hospitality register, the Apple documentation row and the ISO 14289-2 record.
- Linux, outside CI. Installers and PowerShell helpers. Independent human review.
- The engine was not re-scored. The 28 November scorecard (78.4/100 for its sample) remains the latest.

## Open items

1. Seven source records fall overdue on 2026-12-30, four more on 2027-01-06 and most platform records
   on 2027-01-23. CI fails from the first date until they are re-read.
2. The `ai-web-apps` examples still use AI SDK 4 names. A version note is in place; migration needs a
   compiled example.
3. 24 skills have a duplicate `##` heading and 84 relative links in 52 files do not resolve. Both are
   held by ratchets.
4. 17 `SKILL.md` files exceed the report-only size threshold.
5. 153 of 171 skills have fewer than three positive fixtures and two owned negatives.
6. Owner decision: whether to remove old versions of `.claude/settings.local.json` from Git history.
