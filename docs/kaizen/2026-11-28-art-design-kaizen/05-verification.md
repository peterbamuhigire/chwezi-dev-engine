# Community engineering verification

The baseline began at `84d765b`. The retained frontend source is `d0a272a`. Later commits added evidence and shortened the README introduction. The test harness used local disposable fixtures. Jidoka was run in verbose mode so that interrupted work could be distinguished from a terminal result.

| Check | Baseline | First candidate | Final | Command or scope |
|---|---:|---:|---:|---|
| applied-example | 0 | 0 | 0 | `python.exe -B -X utf8 scripts/validate_tenant_invoice_example.py` |
| approval-adapters | 0 | 0 | 0 | `python.exe -B -X utf8 scripts/validate_approval_adapters.py --workspace-root ..` |
| codex-stored-policy | 0 | 0 | 0 | `python.exe -B -X utf8 .codex/ensure_model_policy.py --runtime codex --check` |
| collisions | 0 | 0 | 0 | `python.exe -B -X utf8 scripts/routing_smoke_test.py --collisions --collision-gate --threshold 0.5` |
| contracts | 0 | 0 | 0 | `python.exe -B -X utf8 skills/sdlc-meta/skill-writing/scripts/contract_gate.py --all` |
| coverage | 0 | 0 | 0 | `python.exe -B -X utf8 scripts/routing_smoke_test.py --coverage --max-zero-positive 1` |
| diff | 0 | 0 | 0 | `git diff --check` |
| guardrail-unit | 0 | 0 | 0 | `python.exe -B -X utf8 -m unittest tests/test_skill_catalog_guardrails.py` |
| guardrails | 0 | 0 | 0 | `python.exe -B -X utf8 scripts/skill_catalog_guardrails.py` |
| hook-config | 0 | 0 | 0 | `node hooks/test-plugin-hook-config.js` |
| hook-destructive | 1 | 1 | 1 | `node hooks/test-destructive-bash-gate.js` |
| ingestion | 0 | 0 | 0 | `python.exe -B -X utf8 scripts/source_ingestion_guardrail.py` |
| installed-registry | 0 | 0 | 0 | `python.exe -B -X utf8 scripts/validate_engine_control_plane.py --workspace-root .. --engine accounting --engine business-plan --engine chwezi-dev-engine --engine design --engine digital-research --engine linux --engine proposal --engine social-media --engine srs --engine website --engine windows-admin` |
| jad-tests | 1 | 1 | 0 | `python.exe -B -X utf8 -m unittest discover -s auto-agents/tests -v` |
| package-budget | 0 | 0 | 0 | `python.exe -B -X utf8 scripts/check_package_file_budget.py` |
| php-example | 0 | 0 | 0 | `php examples/tenant-invoice-listing/php/test.php` |
| pytest | 0 | 0 | 0 | `python.exe -B -X utf8 -m pytest tests -q -p no:cacheprovider` |
| registry | 0 | 0 | 0 | `python.exe -B -X utf8 scripts/validate_engine_control_plane.py` |
| routing | 0 | 0 | 0 | `python.exe -B -X utf8 scripts/routing_smoke_test.py --min-rank1 89 --lint-fixtures` |
| source | 0 | 0 | 0 | `python.exe -B -X utf8 scripts/check_source_register.py` |
| token-exact | 1 | 1 | 1 | `Exact o200k_base inventory for AGENTS.md and README.md, 8,000 combined ceiling` |
| token-lint | 0 | 0 | 0 | `python.exe -B -X utf8 check_token_budget.py --strict .` |
| work-graph | 0 | 0 | 0 | `python.exe -B -X utf8 scripts/validate_work_graph.py templates/work-graph.yml` |

Every phase of the Python engine suite reported 294 passed, 3 skipped and 10 subtests passed. The source checker returned 58 date warnings and zero findings. The slop scans and design-delivery manifests for both briefs exited 0 in each phase, with structural verdict CONDITIONAL. Production behavior, actual volunteer task success and accessible recovery remain unassessed. [Measurements and anonymous review](trials/comparison.md)

## Existing gates

The exact combined startup scenario exceeded 8,000 tokens before the change (18,153). After the README update it measured 18,139. The first baseline inventory accidentally used its default repository and is superseded by an explicit-root run. The shorter README reduced the scenario by 14 tokens. The repository’s byte-based budget lint passed. The optional frontend skill increased from 1,453 to 1,536 tokens. The scenario measures the checkout bytes. The separate per-file counts above used LF-normalised Git text.

The Windows destructive-command hook failed closed on ordinary permitted commands in all three parallel runs: 59/61, 59/61 and 54/61. The hook source and its policy match the baseline.
The separate repeat exited 0 (61/61 passed).

Jidoka before: Ran 167 tests in 4422.705s. Exit 1.

Jidoka after: Ran 167 tests in 4326.249s. Exit 1.

Jidoka final: Ran 167 tests in 3606.129s. Exit 0.

The baseline missed the publish-turn queue observation and the live-driver reattachment marker. The first candidate also failed the live-driver test. Both named tests passed when repeated individually with the unchanged runner and test code. The final full run passed, with one skipped test. Relative load is a possible explanation for the intermittent observations. Their precise cause remains unassessed.

The package file budget, installed registry and command examples passed. This catalogue ships skills directly. Registry checks exercise the applicable package surface. Human and external reviews are recorded in the recheck calendar.
