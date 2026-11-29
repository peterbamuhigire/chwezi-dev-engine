# Validator ledger

Windows, 29 November 2026. Each clean snapshot used the tested revision listed below. The raw command transcripts and exit receipts are retained locally. Both suites included their inherited negative controls. A nonzero process exit remains visible even when the same check failed at baseline. Times include concurrent host activity and should not be used to compare implementation speed. Python commands ran in UTF-8 mode. The installed-engine placeholder is the parent of the eleven public catalogue checkouts, and the trial-output placeholder is a temporary evidence directory.

Baseline `694ef01bd90deb38dc2125dd1450ce42dc8bbfea`. Candidate source revisions `8ce97478d7f2f472852ca2cf4bbb4faaedc63c0d`.

| Check and invocation | Baseline exit / seconds | Candidate exit / seconds | Candidate observation |
|---|---:|---:|---|
| applied-example · `python -B -X utf8 scripts/validate_tenant_invoice_example.py` | 0 / 1.02s | 0 / 0.44s |  |
| approval-adapters · `python -B -X utf8 scripts/validate_approval_adapters.py --workspace-root '<installed-engines>'` | 0 / 0.65s | 0 / 0.39s |  |
| codex-stored-policy · `python -B -X utf8 .codex/ensure_model_policy.py --runtime codex --check` | 0 / 1.25s | 0 / 0.52s |  |
| collisions · `python -B -X utf8 scripts/routing_smoke_test.py --collisions --collision-gate --threshold 0.5` | 0 / 2.15s | 0 / 1.67s |  |
| contracts · `python -B -X utf8 skills/sdlc-meta/skill-writing/scripts/contract_gate.py --all` | 0 / 2.04s | 0 / 0.92s |  |
| coverage · `python -B -X utf8 scripts/routing_smoke_test.py --coverage --max-zero-positive 1` | 0 / 2.55s | 0 / 1.41s |  |
| diff · `git diff --check` | 0 / 0.42s | 0 / 0.31s |  |
| guardrail-unit · `python -B -X utf8 -m unittest tests/test_skill_catalog_guardrails.py` | 0 / 2.61s | 0 / 1.07s | Ran 11 tests in 0.358s |
| guardrails · `python -B -X utf8 scripts/skill_catalog_guardrails.py` | 0 / 254.31s | 0 / 73.48s |  |
| hook-config · `node hooks/test-plugin-hook-config.js` | 0 / 0.49s | 0 / 0.2s | 7 passed, 7/7 passed |
| hook-destructive · `node hooks/test-destructive-bash-gate.js` | 1 / 38.53s | 0 / 15.75s | 61 passed, 61/61 passed |
| ingestion · `python -B -X utf8 scripts/source_ingestion_guardrail.py` | 0 / 32.2s | 0 / 13.05s |  |
| installed-registry · `python -B -X utf8 scripts/validate_engine_control_plane.py --workspace-root '<installed-engines>' --engine accounting --engine business-plan --engine chwezi-dev-engine --engine design --engine digital-research --engine linux --engine proposal --engine social-media --engine srs --engine website --engine windows-admin` | 0 / 0.62s | 0 / 0.4s |  |
| jad-tests · `python -B -X utf8 -m unittest discover -v -s auto-agents/tests -p <module-filename>` | 0 / 3370.93s | 0 / 382.23s | Ran 167 tests in 381.96s |
| package-budget · `python -B -X utf8 scripts/check_package_file_budget.py` | 0 / 6.79s | 0 / 2.46s |  |
| php-example · `php examples/tenant-invoice-listing/php/test.php` | 0 / 0.74s | 0 / 0.39s | 15 checks passed |
| pytest · `python -B -X utf8 -m pytest tests -q -p no:cacheprovider` | 0 / 522.07s | 0 / 166.33s | 291 passed, 3 skipped, 10 subtests passed |
| registry · `python -B -X utf8 scripts/validate_engine_control_plane.py` | 0 / 0.71s | 0 / 0.43s |  |
| routing · `python -B -X utf8 scripts/routing_smoke_test.py --min-rank1 89 --lint-fixtures` | 0 / 5.7s | 0 / 2.58s |  |
| source · `python -B -X utf8 scripts/check_source_register.py` | 0 / 0.55s | 0 / 0.41s |  |
| token-exact · `python -B -X utf8 '<installed-engines>/chwezi-development-engine/scripts/context_inventory.py' --startup AGENTS.md --startup README.md --encoding o200k_base --max-startup-tokens 8000 --root .` | 1 / 46.75s | 1 / 13.98s | 18220 startup tokens, limit 8,000 |
| token-lint · `python -B -X utf8 '<installed-engines>/chwezi-engine-agents/scripts/check_token_budget.py' --strict .` | 0 / 0.67s | 0 / 0.33s | 0 finding(s) |
| work-graph · `python -B -X utf8 scripts/validate_work_graph.py templates/work-graph.yml` | 0 / 0.68s | 0 / 0.56s |  |

The source and routing checks operate on skills; emulator, simulator and framework runs add independent runtime observations. The pre-existing oversized startup scenario rose from 18,153 to 18,220 tokens against an 8,000-token budget. Actual provider billing was unmeasured. The baseline Windows destructive-command hook passed 60/61 checks. The candidate passed 61/61.

The candidate ran every `auto-agents/tests/test_*.py` module under its own unittest discovery process, with up to four processes at once. Ran 167 tests in 381.96s across 12 independent modules. Skips 1. Failed modules 0.

Full serial discovery on `a5920a1d8e74d90e295c6eb36168da6b4112feb6` exited 0 in 1478.85 s. Ran 167 tests in 1476.594s. The `auto-agents/` tree was unchanged between that revision and the candidate.

## Integration with concurrent remote changes

Remote main advanced to `986b670e02eeefbea1ffb6d079a4eff96c532b63`. The mobile work integrated at `ccbff836e1100377ca023978b051a8e05f58d94f`. Only README.md and CHANGELOG.md overlapped. The merge retained both remote documents in full and added the mobile entry and release note. The app, fixture and skill contents match their prior reviewed mobile versions. The merged routing smoke passed 233/253 first choice and 253/253 top three, with 89 negative passes, zero failures and four unassessed. All 77 new Markdown links and anchors resolved. The exact startup count on the incoming main was 18,139 tokens and the merged count was 18,206, both over the 8,000-token budget. Comparing the 84 changed paths to incoming main recovered exactly the mobile change set.

### Clean merged-suite repeat

All 23 checks ran on both the incoming and merged snapshots. Their exit codes matched. The Python suite passed 294 tests with three skipped and ten subtests on each checkout. Both agent suites ran 167 tests with one skip and zero failed modules. Only the existing 8,000-token gate exited nonzero. The invocations correspond to the table above.

| Check | Incoming exit / seconds | Merged exit / seconds |
|---|---:|---:|
| applied-example | 0 / 0.86s | 0 / 0.81s |
| approval-adapters | 0 / 0.71s | 0 / 1.09s |
| codex-stored-policy | 0 / 0.73s | 0 / 1.05s |
| collisions | 0 / 2.18s | 0 / 2.34s |
| contracts | 0 / 1.72s | 0 / 1.64s |
| coverage | 0 / 1.96s | 0 / 2.1s |
| diff | 0 / 0.62s | 0 / 0.74s |
| guardrail-unit | 0 / 1.69s | 0 / 1.54s |
| guardrails | 0 / 153.8s | 0 / 153.34s |
| hook-config | 0 / 0.39s | 0 / 0.42s |
| hook-destructive | 0 / 44.66s | 0 / 47.47s |
| ingestion | 0 / 19.53s | 0 / 18.49s |
| installed-registry | 0 / 0.7s | 0 / 0.77s |
| jad-tests | 0 / 687.81s | 0 / 689.34s |
| package-budget | 0 / 2.39s | 0 / 2.53s |
| php-example | 0 / 0.99s | 0 / 0.76s |
| pytest | 0 / 319.37s | 0 / 350.73s |
| registry | 0 / 0.7s | 0 / 0.66s |
| routing | 0 / 3.28s | 0 / 3.38s |
| source | 0 / 0.63s | 0 / 0.57s |
| token-exact | 1 / 32.15s | 1 / 32.74s |
| token-lint | 0 / 0.57s | 0 / 0.54s |
| work-graph | 0 / 1.02s | 0 / 1.16s |
