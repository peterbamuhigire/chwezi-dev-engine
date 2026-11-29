# Executed validator ledger

Windows, Python 3.13.7, 29 November 2026. Baseline bfe2f172f5b12be6ab85fed760fe530ba9488fa3. The table gives observed process exit and elapsed wall seconds. A deliberate rejection has its expected exit in the command row. Tests ran alongside other validation and local reading. Elapsed times describe this host and include contention. A dash means no separate invocation at that stage. This ledger includes failed runs and separate repeat checks.

AGENTS plus README startup inventory, o200k_base: 18,206 baseline and 18,207 retained against 8,000 tokens. The SDLC layout requires a direct count of those files. A skill-size lint and a startup scenario measure different things. Runtime and billing context is recorded [separately](runtime-and-sources.md).

Baseline revisions: bfe2f172f5b12be6ab85fed760fe530ba9488fa3.

Final revisions: 4d7b877ce8873fd52be08f3d3dfebe56d127bfba, 86b4cb641e21b222f598f6fbe92da2e2a89a77d4.

Retained revisions: d52da3bfe3128c9e9522c5121a3b779debceeeca.

Verified revisions: bd77e613bb26ef19fa8d8962909325146ece6cf7.

Repeat revisions: 8ec50744642f4c1b1a2ce195574ce52e4af326ec, bd77e613bb26ef19fa8d8962909325146ece6cf7.

| Check and command | Baseline | First candidate | Retained suite | Cost handoff rerun | Targeted recheck | Isolated repeat | Observation |
|---|---:|---:|---:|---:|---:|---:|---|
| applied-example · `python -B -X utf8 scripts/validate_tenant_invoice_example.py` | 0 / 0.93s | 0 / 0.84s | 0 / 0.8s | — | — | — |  |
| approval-adapters · `python -B -X utf8 scripts/validate_approval_adapters.py --workspace-root '<installed-engines>'` | 0 / 0.78s | 0 / 0.71s | 0 / 0.97s | — | — | — |  |
| catalogue-performance · `python examples/repair-queue/catalogue.py --benchmark` | — | — | — | — | 0 / 15.4s | — |  |
| codex-stored-policy · `python -B -X utf8 .codex/ensure_model_policy.py --runtime codex --check` | 0 / 0.74s | 0 / 1.18s | 0 / 1.06s | — | — | — |  |
| collisions · `python -B -X utf8 scripts/routing_smoke_test.py --collisions --collision-gate --threshold 0.5` | 0 / 2.34s | 0 / 2.63s | 0 / 3.08s | — | — | — |  |
| contracts · `python -B -X utf8 skills/sdlc-meta/skill-writing/scripts/contract_gate.py --all` | 0 / 1.7s | 0 / 1.8s | 0 / 23s | — | — | — |  |
| coverage · `python -B -X utf8 scripts/routing_smoke_test.py --coverage --max-zero-positive 1` | 0 / 1.95s | 0 / 2.58s | 0 / 2.94s | — | — | — |  |
| diff · `git diff --check` | 0 / 0.34s | 0 / 1.1s | 0 / 0.7s | — | — | — |  |
| full-example · `python -m unittest discover -s examples/repair-queue -v` | — | — | — | — | 0 / 5.53s | — | Ran 24 tests in 3.028s Full focused suite at retained revision. |
| guardrail-unit · `python -B -X utf8 -m unittest tests/test_skill_catalog_guardrails.py` | 0 / 1.79s | 0 / 2.62s | 0 / 19.18s | — | — | — | Ran 11 tests in 2.560s |
| guardrails · `python -B -X utf8 scripts/skill_catalog_guardrails.py` | 0 / 148.33s | 0 / 262.5s | 1 / 300.88s | — | — | — |  |
| hook-config · `node hooks/test-plugin-hook-config.js` | 0 / 0.85s | 0 / 0.87s | 0 / 0.98s | — | — | — | 7 passed, 7/7 passed |
| hook-destructive · `node hooks/test-destructive-bash-gate.js` | 0 / 36.06s | 1 / 58.51s | 1 / 98.48s | — | — | — | 61 passed, 55/61 passed |
| ingestion · `python -B -X utf8 scripts/source_ingestion_guardrail.py` | 0 / 19.79s | 0 / 30.68s | 0 / 71.46s | — | — | — |  |
| installed-registry · `python -B -X utf8 scripts/validate_engine_control_plane.py --workspace-root '<installed-engines>' --engine accounting --engine business-plan --engine chwezi-dev-engine --engine design --engine digital-research --engine linux --engine proposal --engine social-media --engine srs --engine website --engine windows-admin` | 0 / 0.77s | 0 / 0.82s | 0 / 3.54s | — | — | — |  |
| isolated-shell-controls · `node hooks/test-destructive-bash-gate.js` | — | — | — | — | — | 0 / 33.59s | 61 passed, 61/61 passed |
| isolated-test_contract_authority · `python -m unittest discover -v -s auto-agents/tests -p test_contract_authority.py` | — | — | — | — | — | 0 / 351.37s | Ran 17 tests in 348.612s |
| isolated-test_driver · `python -m unittest discover -v -s auto-agents/tests -p test_driver.py` | — | — | — | — | — | 0 / 374.3s | Ran 31 tests in 373.048s |
| isolated-test_recovery · `python -m unittest discover -v -s auto-agents/tests -p test_recovery.py` | — | — | — | — | — | 1 / 717.47s | Ran 25 tests in 716.009s |
| jad-tests · `python -m unittest discover -v -s auto-agents/tests (serial baseline, then each test module separately in the full candidate run)` | 1 / 6533.18s | 1 / 1951.87s | 1 / 4530.88s | — | — | — | Ran 167 tests in 4528.91s |
| leak-negative · `python examples/repair-queue/triage.py --leaky-control` | — | 2 / 1.2s | — | — | — | — |  Expected rejection 2. |
| package-budget · `python -B -X utf8 scripts/check_package_file_budget.py` | 0 / 3.1s | 0 / 2.82s | 0 / 8.18s | — | — | — |  |
| php-example · `php examples/tenant-invoice-listing/php/test.php` | 0 / 0.6s | 0 / 0.91s | 0 / 0.99s | — | — | — | 15 checks passed |
| post-study-chart · `python examples/repair-queue/analysis.py --output '<trial-output>/post-chart.html'` | — | — | — | — | — | 0 / 0.52s |  |
| post-study-forbidden-feature · `python examples/repair-queue/triage.py --leaky-control` | — | — | — | — | — | 2 / 0.34s |  Expected rejection 2. |
| post-study-graph · `python examples/repair-queue/catalogue.py` | — | — | — | — | — | 0 / 0.32s |  |
| post-study-recovery · `python examples/repair-queue/production.py` | — | — | — | — | — | 0 / 0.53s |  |
| post-study-retrieval · `python examples/repair-queue/retrieval.py` | — | — | — | — | — | 0 / 0.4s |  |
| post-study-transfer-triage · `python examples/repair-queue/triage.py` | — | — | — | — | — | 0 / 0.45s |  |
| post-study-unit · `python -m unittest discover -s examples/repair-queue` | — | — | — | — | — | 0 / 1.21s | Ran 25 tests in 0.441s |
| pytest · `python -B -X utf8 -m pytest tests -q -p no:cacheprovider` | 0 / 373s | 0 / 545.12s | 0 / 592.53s | — | — | — | 294 passed, 3 skipped, 10 subtests passed |
| registry · `python -B -X utf8 scripts/validate_engine_control_plane.py` | 0 / 0.69s | 0 / 1.11s | 0 / 1.09s | — | — | — |  |
| repair-queue · `python -m unittest discover -v -s examples/repair-queue` | — | 0 / 3.54s | — | — | — | — | Ran 23 tests in 1.097s |
| retained-contracts · `python -B -X utf8 skills/sdlc-meta/skill-writing/scripts/contract_gate.py --all` | — | — | — | — | 0 / 2.28s | — |  |
| retained-guardrails · `python -B -X utf8 scripts/skill_catalog_guardrails.py` | — | — | — | — | 0 / 216.38s | — |  |
| retained-hook-destructive · `node hooks/test-destructive-bash-gate.js` | — | — | — | — | 1 / 49.12s | — | 61 passed, 57/61 passed |
| retained-ingestion · `python -B -X utf8 scripts/source_ingestion_guardrail.py` | — | — | — | — | 0 / 12.37s | — |  |
| retained-routing · `python -B -X utf8 scripts/routing_smoke_test.py --min-rank1 89 --lint-fixtures` | — | — | — | — | 0 / 26.8s | — |  |
| retained-source · `python -B -X utf8 scripts/check_source_register.py` | — | — | — | — | 0 / 4.61s | — |  |
| routing · `python -B -X utf8 scripts/routing_smoke_test.py --min-rank1 89 --lint-fixtures` | 0 / 3s | 0 / 4.73s | 0 / 4.91s | — | — | — |  |
| source · `python -B -X utf8 scripts/check_source_register.py` | 0 / 0.69s | 0 / 0.88s | 0 / 1.24s | — | — | — |  |
| stable-full-jad · `python -m unittest discover -v -s auto-agents/tests` | — | — | — | — | — | 0 / 2230.31s | Ran 167 tests in 2228.734s |
| token-exact · `python -B -X utf8 '<installed-engines>/chwezi-development-engine/scripts/context_inventory.py' --startup AGENTS.md --startup README.md --encoding o200k_base --max-startup-tokens 8000 --root .` | 1 / 36.97s | 1 / 50.07s | 1 / 91.98s | — | — | — | 18248 startup tokens, limit 8,000 |
| token-lint · `python -B -X utf8 '<installed-engines>/chwezi-engine-agents/scripts/check_token_budget.py' --strict .` | 0 / 0.27s | 0 / 0.6s | 0 / 1.05s | — | — | — | 0 finding(s) |
| work-graph · `python -B -X utf8 scripts/validate_work_graph.py templates/work-graph.yml` | 0 / 0.59s | 0 / 1.09s | 0 / 1.88s | — | — | — |  |

## Nonzero results and practical scope

- baseline, jad-tests, exit 1. FAIL: test_publishing_waits_for_the_publish_turn (test_lanes.LaneTests.test_publishing_waits_for_the_publish_turn), FAIL: test_stop_before_a_prepared_gate_launches_stops_cleanly_and_resumes (test_lanes.LaneTests.test_stop_before_a_prepared_gate_launches_stops_cleanly_and_resumes)
- baseline, token-exact, exit 1. Startup exceeds the 8,000-token scenario.
- final, hook-destructive, exit 1. FAIL — last git -c mirror override controls matching remote (expected exit 0, got 2), FAIL — explicit false command override disables repository mirror setting (expected exit 0, got 2)
- final, jad-tests, exit 1. See the normal command and exit above. Related isolated or targeted controls are listed separately.
- final, token-exact, exit 1. Startup exceeds the 8,000-token scenario.
- retained, guardrails, exit 1. [ERROR] description-length: skills\languages\python-data-analytics\SKILL.md description is 368 characters; max is 350
- retained, hook-destructive, exit 1. FAIL — --no-force-with-lease is not mistaken for a force option (expected exit 0, got 2), FAIL — ordinary source-to-destination refspec is allowed (expected exit 0, got 2)
- retained, jad-tests, exit 1. See the normal command and exit above. Related isolated or targeted controls are listed separately.
- retained, token-exact, exit 1. Startup exceeds the 8,000-token scenario.
- verified, retained-hook-destructive, exit 1. FAIL — --no-force-with-lease is not mistaken for a force option (expected exit 0, got 2), FAIL — ordinary source-to-destination refspec is allowed (expected exit 0, got 2)
- repeat, isolated-test_recovery, exit 1. ERROR: test_live_driver_death_reattaches_same_gate (test_recovery.RecoveryTests.test_live_driver_death_reattaches_same_gate), FAIL: test_live_driver_death_reattaches_same_gate (test_recovery.RecoveryTests.test_live_driver_death_reattaches_same_gate)

A candidate analytics description exceeded the catalogue limit. It was shortened and the registry and routing were rechecked. The broad hook suite has host-load-sensitive shell fixtures. Runs are shown separately. The operational decision still depends on class-level costs and review capacity.

## Operator presentation retest

The focused Community suite passed 25/25. An independent browser test reproduced all four corrected actions and rate displays at 320 CSS pixels, desktop width and 200% equivalent. The action remained visible without horizontal overflow. Some long site names wrap within words at 320 pixels. Exact counts remain in the accessible table. A representative supervisor and assistive-technology session remain unassessed.

For the default 5,058-byte report, the first 320-pixel Chrome run recorded DOMContentLoaded at 4,896 ms. A repeat across 320, 360 and 1,280 CSS pixels (five new pages per width) measured 14.2–146.9 ms, with the full action in view on all 15. The one-second local budget was exceeded on the initial observation. These timings exclude browser process startup and do not establish production network performance.
