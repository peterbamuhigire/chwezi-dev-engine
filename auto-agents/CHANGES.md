# auto-agents change log (for porting)

Read this before you update another copy of the runner tools: the community copy in `chwezi-engine-agents/auto-agents`, a copy in another engine, or a project install. Each entry says what changed, why (the incident that proved it), which files changed and how to port the change. The canonical copy is `chwezi-development-engine/auto-agents`. Project copies are updated with `propagate.py <repo> --apply` while their driver is stopped. Never hand-edit a project copy without releasing the same change here.

## How to port a release

1. Diff the release commit in this repository (`git log -- auto-agents`; each release commit subject starts `auto-agents <version>:`).
2. Apply the code and its tests together. Keep the copy's own `config.json`, `PLAN.md` and `ENGINE.md` verification profile.
3. Run `python -B -m unittest discover -s auto-agents/tests` in the target, then `python release.py --version <version>` there (add `--add <file>` for new files) so its manifest matches.
4. Record the port in the target's changelog or handoff, with test counts. Unrun checks are `NOT_ASSESSED`.
5. Every release is research data (owner rule, 26 Nov 2026). Give each new version a full entry here: why (the incident and its evidence), what changed, tests, files and porting notes. Then run `python scripts/jidoka_releases.py` in `chwezi-agentic-research` and commit the updated `data/reference/jidoka_releases.csv` there, so the study can attribute run outcomes to the version that produced them.

The community copy (`chwezi-engine-agents`) was at 2.2.7 on 19 Nov 2026, so it lacks every entry below.

## 2.7.2 (23 Dec 2026): a crash in the memory queue no longer blocks the run

- **Why:** Garage, 23 December 2026. The PC lost power while an agent job waited for host memory. The driver journals an operation before that wait and writes the job's `spec.json` after it, so the saved operation had no job. Every `resume` and `recover` then blocked with `No such file or directory: ...spec.json`, and the journal had to be edited by hand. Any crash in `waiting_memory` since 2.6.0 could do this.
- **What:** `job_receipt` in `execution.py` reads such an operation as `prepared`, so `resume` launches it under the same run and `recover` clears a run that is already blocked. A missing spec still blocks when the journal's `job_id` names the job or the job folder holds a file left by a worker, because the job may then have run.
- **Tests:** four regressions in `tests/test_recovery.py`: resume of an agent and of a gate job, a later gate after a reboot, `recover` on a blocked run, and the three cases that must still block. A physical power cut during the queue remains `NOT_ASSESSED`.
- **Files:** `execution.py`, `tests/test_recovery.py`, `CHANGES.md`, `manifest.json`.
- **Porting notes:** No configuration change. Propagate with drivers stopped.

## 2.7.1 (12 Dec 2026): default Codex runs to GPT-6.3 Astra

- **Why:** Peter selected Astra 6.3 for Codex. Unpinned projects previously inherited different host defaults.
- **What:** The Codex adapter supplies `--model gpt-6.3-astra` when the runner arguments supply neither a model nor a profile. Explicit selections, Claude, permissions and effort stay under owner control.
- **Tests:** The adapter regression in `tests/test_recovery.py` covers both skill modes, explicit model flags, configuration overrides, profiles and Claude isolation.
- **Files:** `driver.py`, `tests/test_recovery.py`, `README.md`, `CHANGES.md`, `manifest.json`.
- **Porting notes:** Propagate with drivers stopped. Review project-owned Codex pins separately because they override this default.

## 2.7.0 (10 Dec 2026): field changes R1–R14 from the token-economy study

- **Why:** the study *Token economy of agentic delivery* (paper v2.0, 6 Dec 2026, Table R1) measured 22 days of Jidoka and Kaizen runs on five PCs and proposed fourteen changes, each with its field evidence and the measure that would show it worked:
  - R1: 92 of 198 blocks came from the plan (Table F4), many from owner edits made during a run.
  - R2: 14 invalid contracts; 4 blocks waiting for other lanes.
  - R3: 211 of 1,211 AI reviews failed work that had passed its checks.
  - R4: 74 failed agent sessions; one lane passed six full gates without publishing (Table F7).
  - R5: cost per accepted slice ranged from $0.54 to $5.88 (Table F3); run-budget blocks (2.5.7, 2.5.9).
  - R8: 110 recoveries, operator minutes NOT_ASSESSED.
  - R9: two gates never failed in 48 runs and used 1.78 hours (Table F6).
  - R10: 27.3% and 14.0% of read calls repeated a file (Table F5); one plan reached 272 KB.
  - R11: Opus and Sonnet arms differed in cost and first-pass yield, on different work.
  - R12: usage limits on three days; a host nearly overheated (2.6.0).
  - R13: results could not be split by release; commit-subject proxies only.
  - R14: the runner/interactive comparison rests on 10 interactive sessions (Table F2).

  R6 and R7 (review receipts and review rounds) belong to the Kaizen phase runner and the site driver, which have a review stage; Jidoka has none.
- **What:**
  - R13 (`evidence.py`, new): every event carries `release`; `started` carries `config_digest`; `blocked` carries `block_class` (repeated_failure, approval_missing, plan_invalid, plan_amended, agent_failed, verification_limit, stop_or_budget, infrastructure, waiting_lanes); `accepted` carries the slice range (`from`, `commits`, `slice`, `task_ids`, `trailer_share`). The prompt asks for `Jidoka-Run/Task/Kind/Attempt` commit trailers.
  - R1 (`amend.py`, new): a committed owner change to the plan or contract is recorded (`owner_amendment_seen`) and merged into the worktree at the next slice boundary (`owner_amendment_adopted`), after `fetch` shows it on the remote target when publishing. A conflict or an unpushed owner commit stops the run with `owner_amendment_waiting`. A new run inherits a waiting amendment. Uncommitted owner edits still block.
  - R2, R3, R14 (`plan_contract.py`, `driver.py`): optional task `class`, `size`, `risk`; optional `approval` with an acceptance digest; `cross_check` (contract tasks the plan does not name; missing labels when required) and `lane_overlaps`; new actions `check-plan`, `approve --by`, `install-hook`; keys `require_approval`, `require_task_class`.
  - R4: a gate failure signature (volatile text removed, sha256) and a patch signature (`git patch-id --stable`) per slice; the slice stops with a `repeated_failure` event when either recurs `max_same_failure` times (default 2).
  - R5: `slice_seconds`, `slice_tokens` (Claude transcripts; null when absent or Codex) and `within_budget` on `accepted`; optional `slice_budget`, enforced only before repair sessions.
  - R8: `recover --cause --minutes --note` logs `deliberate_recovery` with the block it ends; `stop`/`cancel` log operator acts; each block writes `BLOCK.md`.
  - R9: every gate is timed (`key`, `seconds`); `gate-stats.json`; optional `gate_order: adaptive` and `gate_skip`.
  - R10: the prompt names files the last three accepted slices changed (`CONTEXT:`) and, above `plan_split_bytes`, asks for completed phases to be archived (`PLAN SIZE:`, event `plan_size`).
  - R11: optional `model_assignment` (Claude): arms alternate by slice number, stay with a slice through repairs and restarts, and are recorded on `agent_receipt` and `accepted`.
  - R12: the host governor appends each admission decision to `admissions.jsonl`; provider limits write `usage_limit` (`kind`, `reset_in`, `job_id`).
  - `config()` now validates every key through `validate_config`.
- **Review (9 Dec 2026):** an independent Opus review of the whole branch, and a second review by a parallel session, found these defects. All were fixed before release, each with a test that failed first:
  - an amendment adopted after the completion gate became the verified checkpoint with no gate, so the run ended `done` without acting on it. The merge is now a pending candidate that is gated, and a plan already marked DONE gets one reassessment session (`OWNER AMENDMENT:` prompt);
  - adoption could absorb an unverified worktree commit. It now waits (`unverified`);
  - the owner contract was validated after the merge. It is now validated before;
  - the wait messages said "resume", which does nothing for a stopped run. They now say `driver.py start`;
  - the pre-commit hook also ran inside run worktrees. It now exits in linked worktrees;
  - `check-plan` failed when lanes share one contract. Contracts are now checked once against all their plans;
  - `recover` kept the repeated-failure records and the slice clock, so it blocked or stopped again at once. It now clears both;
  - Slice and Final gates shared one statistics key. The key now carries a hash of the whole command.
- **Tests:** `tests/test_field_changes.py` (new, 62 tests) and a new governor test. Changed expectations under R1: four tests in `tests/test_contract_authority.py` (`test_live_owner_plan_change_blocks_next_worker_for_both_hosts` now expects the merged owner change to be gated before it is obeyed; an owner plan commit the run lacks is now recorded as an amendment, not a block; `test_owner_plan_commit_the_run_lacks_still_blocks_after_catching_up` is renamed `test_owner_plan_commit_the_run_lacks_is_recorded_as_amendment`) and `test_owner_plan_change_does_not_reinterpret_saved_operation` in `tests/test_recovery.py`. Windows, 9 Dec 2026, after the review fixes: 252 tests, 251 passed, 1 skipped (2.6.1: 189). `scripts/test_engine.py`: 560 passed, 14 skipped, 1 failed (`test_no_banned_family_in_engine` on three 28 Nov art-trial HTML files under `docs/kaizen/`, present on `main` before this release); `tests.maintenance.test_maintenance`: 7 OK.
- **Files:** `evidence.py` (new), `amend.py` (new), `execution.py`, `driver.py`, `plan_contract.py`, `governor.py`, `PLAN-TEMPLATE.md`, `tests/test_field_changes.py` (new), `tests/test_contract_authority.py`, `tests/test_recovery.py`, `tests/test_governor.py`, `README.md`, `CHANGES.md`, `manifest.json`.
- **Porting notes:** no digest change while the new keys are absent, so an unfinished 2.6.1 run resumes after propagation. `slice_budget` and `plan_split_bytes` stay out of the digest; the other new keys enter it. R1 changes behaviour: an owner plan commit no longer blocks; push it to the target so the run can adopt it. Propagate while runs are stopped or blocked, then run `install-hook` in each owner checkout that has a contract.
- **Research record:** registered in `chwezi-agentic-research/data/reference/jidoka_releases.csv`; the pre-registration amendment for the new measures is in `studies/jidoka-kaizen/PREREGISTRATION.md`.

## 2.6.1 (29 Nov 2026): an owner commit the run lacks no longer blocks when it leaves the plan alone

- **Why:** Garage (29 Nov 2026). The 2.6.0 propagation committed the runner upgrade in Garage's owner checkout and rebased it onto `origin/main`. That pulled 266 of the run's published slices, which edit the plan. The owner plan blob (`85e9273`) differed from the one saved at run start (`621a247`). The owner HEAD now held two runner commits the run lacked, so the 2.5.8 rule (owner HEAD is an ancestor of the worktree HEAD) did not apply. Garage's watchdog recovery then blocked every 5 minutes with "The owner checkout plan changed". Yet the plan at the owner HEAD was byte-identical to the plan at the merge base with the run (`538471e`, slice 382): no owner intent was new.
- **What:** `Execution.owner_follows_run` also follows the owner checkout when the owner HEAD is not an ancestor of the run, provided the plan (or plan-contract) blob at the owner HEAD equals the blob at `merge-base(owner HEAD, worktree HEAD)` and the observed blob. Owner commits the run lacks that change the plan or contract still block, as before. The same `owner_checkout_followed` event is written.
- **Tests:** `test_owner_commit_the_run_lacks_that_leaves_the_plan_alone_does_not_block` in `tests/test_contract_authority.py`. On 2.6.0 it fails with "Owner plan or contract changed during this run". `test_owner_plan_commit_the_run_lacks_still_blocks_after_catching_up` still passes. Windows, 29 Nov 2026: 189 tests, 188 passed, 1 skipped.
- **Files:** `execution.py`, `tests/test_contract_authority.py`, `README.md`, `CHANGES.md`, `manifest.json`.
- **Porting notes:** no configuration key, spec field or digest change. Propagate while runs are stopped or blocked. Owner checkouts can now take runner upgrades during an unfinished run without blocking it.
- **Research record:** registered in `chwezi-agentic-research/data/reference/jidoka_releases.csv`.

## 2.6.0 (29 Nov 2026): a host-wide memory governor admits every JAD job on the PC

- **Why:** owner report (29 Nov 2026): with JAD running across several repositories, the PC ran so many processes at once that it nearly overheated. JAD is installed in 18 checkouts on this PC (15.2 GB RAM, 12 logical CPUs; 3.4 GB available before any run). Each run limited only itself: `gate_slots` counted per repository, and nothing limited agent sessions. Concurrent runs, each with lanes, therefore started agent CLIs and PHP/Node suites with no machine-wide limit. The same day the owner raised PHP `memory_limit` to 2 GB, so one test process may now use 2 GB.
- **What:** new `governor.py`. `Execution.job` asks it for admission before preparing a new agent job (`agent` pool) or verification or integration job (`gate` pool); a git push skips it. Because admission happens before the job identity is fixed, a memory wait comes out of the run budget: the timeout is then the remaining budget, and the 2.5.7/2.5.9 budget-cut checks compare against the job's actual timeout (`job_timeout`). Admission works as follows:
  - Tickets are FIFO per pool, kernel-locked, in `%LOCALAPPDATA%\Jidoka\host`. The count-check-claim step runs under one host-wide `admission.lock`.
  - A job is admitted when fewer than `max_agents` / `max_gates` jobs of its kind run and available physical memory minus its expected footprint stays at or above `reserve_mb`. No JAD job may have started within `settle_seconds`. An agent session also gives way while a verification job waits for memory and gate slots are free.
  - Memory never blocks a job that would be the only JAD job running, or one that has waited `max_wait_seconds` (900) while no job of its kind runs.
  - A job counts while its runner holds `<id>.runner.mutex` or its supervisor holds `<id>.worker.mutex`. A job reattached after its driver restarted therefore stays counted.
  - While waiting, the run saves `waiting_memory` with the reason. STOP or the budget ends the wait with a `launch_withheld` event and `Halted`.
  - Ticket unlinks and probes tolerate Windows sharing violations.
  - Host-wide keys can be set once in the host's `settings.json`, which wins over each repository.

  Containment and observability:
  - The grant writes `limits.json` (outside the job identity). The supervisor holds the worker marker and applies a below-normal priority class to the whole job object (`nice` on POSIX).
  - Gates get a `JobMemoryLimit` cap on Windows, by default max(8192 MB, 2 x the repository's largest gate peak).
  - The supervisor's heartbeat survives `MemoryError` at the cap. The receipt records `peak_memory_mb` (`PeakJobMemoryUsed`, or `RUSAGE_CHILDREN` on POSIX).
  - A capped Windows job that fails at the cap, or prints an out-of-memory message (PHP's own `memory_limit` message excluded), records `memory_cap_hit` and gets a `[jidoka]` explanation in its log.
  - Estimates are 1.2 x the largest of the last 10 peaks (floor 256 MB).
  - New optional `memory` config object (validated, and out of the config digest), `driver.py host`, a `MEMORY:` line in `check` and host lines in `watch`. `JIDOKA_GOVERNOR=off` and `JIDOKA_HOST_DIR` are available for operators and tests.
- **Review:** an independent Opus review of the first draft found these defects, all fixed before release:
  - gate starvation behind agents;
  - a ticket unlink sharing violation that could block a run;
  - a slot lost when the runner restarted;
  - memory wait time not taken out of the job timeout;
  - a 5 GB cap that could fail parallel PHPStan or PHPUnit gates;
  - a mislabelled PHP `memory_limit` error;
  - a race across the two pools.
- **Tests:** `tests/test_governor.py` (21 tests):
  - defaults, validation and the memory verdict;
  - lone-job admission, waiting and stopping, admission once memory frees, and the slot cap;
  - settle spacing, agents giving way to a gate, the bounded wait, and a job staying counted after its runner lets go;
  - host settings overriding repository settings, peak-driven estimates and caps, the kill switch, and the digest exclusion;
  - STOP during a memory wait withholding the launch, and a memory wait shortening the job timeout to the budget;
  - Windows: the below-normal priority class (0x4000) seen by the child, the peak recorded, a 300 MB cap stopping an 800 MB allocation with the explanation, and a job without `limits.json` running as before.

  Existing suites now use a temporary `JIDOKA_HOST_DIR`.
- **Files:** `governor.py` (new), `durable.py`, `execution.py`, `driver.py`, `tests/test_governor.py` (new), the existing test modules (host isolation line), `README.md`, `CHANGES.md`, `manifest.json`.
- **Porting notes:** no spec field or job-identity change; jobs prepared before 2.6.0 reattach unchanged and run without limits. Add `governor.py` and `tests/test_governor.py` with `release.py --add`. Behaviour changes on install: at most `max_gates` verification jobs and `max_agents` sessions run at once across the PC, so concurrent runs may queue where they previously ran together. Per-repository `gate_slots` still applies inside a repository. Propagate while runs are stopped or blocked. Once every copy is on 2.6.0, every run shares one host queue. A run still on an older version is not governed, though its memory use still counts against the free-memory check.
- **Research record:** pre-registration amendment and `jidoka_releases.csv` row in `chwezi-agentic-research`.

## 2.5.9 (28 Nov 2026): an agent session cut short by the run budget stops the run instead of blocking it

- **Why:** Garage (27 Nov 2026). Session 127 of run `a2843ca3` was launched with less budget left than its 10,800 s session limit. The deadline cut it off at 21:24 local, and the run blocked with "agent timed_out; inspect job log and reconcile worktree". It had already used its 2 local recovery attempts, so the local-only reconcile path did not apply. Garage's own watchdog recovered it at 21:33. Aqar has no such watchdog. This is the agent-session form of the 2.5.7 gate defect: the session was never allowed its configured time, so the run had not failed.
- **What:** in `Execution.loop`, the session's timeout is recorded as the session limit and the budget left. A session counts as cut by the budget when it times out, the budget left was shorter than `session_timeout_seconds`, it left no clean new commit, the host did not sleep, and `recovery_policy` is `local-only`. The runner then keeps the partial work for a reconcile session (`reconcile: true`), writes a `budget_cut_session` event (job id, seconds allowed), saves `stopped` with "Run time budget reached during an agent session; recover reconciles its work", and ends the loop. This uses no recovery attempt. A clean commit left by the session still goes to the gate as before. A timeout inside the budget, or under another recovery policy, still blocks as before.
- **Tests:** `test_session_cut_short_by_run_budget_stops_and_recover_reconciles` (on 2.5.8 it fails with "BLOCKED: agent timed_out; inspect job log and reconcile worktree", Garage's reason) and `test_session_timeout_within_budget_still_blocks_without_attempts` in `tests/test_recovery.py`.
- **Files:** `execution.py`, `tests/test_recovery.py`, `README.md`, `CHANGES.md`, `manifest.json`.
- **Porting notes:** no configuration key, spec field or digest change. New event `budget_cut_session`. Propagate while a run is stopped or blocked. With 2.5.7, a run ended by its budget now always stops rather than blocks when the project is `local-only` and replay-safe, so a budget-renewal task needs to recognise only `stopped`.
- **Research record:** registered in `chwezi-agentic-research/data/reference/jidoka_releases.csv`.

## 2.5.8 (27 Nov 2026): pulling the run's own work into the owner checkout no longer blocks it

- **Why:** Aqar (27 Nov 2026). The runner publishes from its worktree, so the owner checkout falls behind `origin/main`. To push the 2.5.7 runner upgrade, the owner checkout was pulled. That brought in the run's own published slices, which edit the plan. The plan blob in the owner checkout (`da13670`) no longer matched the blob saved at run start (`479723d`), and `recover` blocked at once with "The owner checkout plan changed". Every pulled commit was an ancestor of the runner worktree HEAD, so no owner intent was new. The run was unblocked by hand (an `owner_plan_reconciled` event in its log).
- **What:** new `Execution.owner_follows_run`. When the owner plan or plan-contract blob differs from the saved one, the runner checks whether the owner HEAD is an ancestor of the worktree HEAD. If it is, the run already holds every owner commit, so the runner saves the new blob, writes an `owner_checkout_followed` event (key, previous blob, new blob, owner HEAD) and continues. This applies at setup (resume and recover) and at every operation boundary (`owner_intent`). An owner commit the run does not hold, or an uncommitted owner edit, still blocks as before. The plan contract's approved-definition digest check is unchanged.
- **Tests:** `test_owner_checkout_catching_up_with_the_run_does_not_block` (errors on 2.5.7 with "Owner plan or contract changed") and `test_owner_plan_commit_the_run_lacks_still_blocks_after_catching_up` in `tests/test_contract_authority.py`.
- **Files:** `execution.py`, `tests/test_contract_authority.py`, `README.md`, `CHANGES.md`, `manifest.json`.
- **Porting notes:** no configuration key, spec field or digest change. New event `owner_checkout_followed`. Propagate while a run is stopped or blocked. Once installed, the owner checkout can be pulled during a run.
- **Research record:** registered in `chwezi-agentic-research/data/reference/jidoka_releases.csv`.

## 2.5.7 (27 Nov 2026): a gate cut short by the run budget stops the run instead of blocking it

- **Why:** Aqar (27 Nov 2026) accepted 70 slices, then an agent session ended at 11:02:22 local, 2 min 21 s before the 24-hour deadline. The next gate (configured limit 5,400 s) was launched with the 138 s that remained (job `a6bca82b`, spec timeout 138.17 s), timed out at 11:04:44, and the run blocked with "verification timed_out; replay requires a safe verification contract". The candidate was never judged: the budget, not the gate, ended it. Because the state was "blocked" rather than "stopped on budget", an owner-authorised renewal that recovers budget stops left it alone, and the run sat idle for about six hours.
- **What:** in `Execution.verify`, the gate's timeout is recorded as configured limit and remaining budget. When a gate times out, the remaining budget was shorter than the configured limit, the host did not sleep, and `verification_replay_safe` is true, the run saves `stopped` with "Run time budget reached during verification; recover reruns the gate", writes a `budget_cut_gate` event (gate index, job id, seconds allowed), and keeps the pending candidate and its saved operation. `recover` then replays that gate on the renewed budget, exactly as for a blocked gate. The two halt callers no longer overwrite a reason already saved as `stopped`. A timeout under the gate's own limit, or without replay safety, still blocks as before.
- **Tests:** `test_gate_cut_short_by_run_budget_stops_and_recover_reruns_it` (stops, then recover reruns the gate and the run completes) and `test_gate_timeout_within_budget_still_blocks` in `tests/test_recovery.py`.
- **Files:** `execution.py`, `tests/test_recovery.py`, `CHANGES.md`, `manifest.json`.
- **Porting notes:** no configuration key, spec field or digest change. New event `budget_cut_gate`. Propagate while a run is stopped or blocked.
- **Research record:** registered in `chwezi-agentic-research/data/reference/jidoka_releases.csv`.

## 2.5.6 (26 Nov 2026): host sleep no longer times out or blocks a run

- **Why:** on 26 Nov 2026 a laptop running two runs went into Modern Standby while unplugged (08:32 to 11:01 local, mostly asleep from 09:14). Aqar's slice gate had printed only `== PHP lint` when the host slept; on wake the supervisor saw 2 h 47 min of wall time against a 90-minute limit, killed the frozen gate as `timed_out`, and the run blocked ("verification timed_out; replay requires a safe verification contract") until an operator ran `recover`. Garage's agent session lost about two of its three hours to sleep and was cut off at the session limit; its `local-only` policy reconciled the partial edits, so that run continued. Neither project had a defect: the failures were caused by host sleep.
- **What:** (1) The job supervisor measures a job's timeout in active time. `durable.ActiveClock` adds the supervisor's 0.25 s tick deltas and treats any gap over 30 s (`SUSPEND_GAP`) as host sleep, recorded in the receipt as `suspended_seconds`. Wall-clock deltas behave the same on Windows, Linux and macOS, and a backwards clock step counts as zero. (2) On Windows the supervisor asks the system not to idle-sleep while a job runs (`SetThreadExecutionState`, `keep_awake` in the receipt). This cannot override a closed lid, the power button or an explicit sleep; (1) covers those. (3) After each job, the run deadline is extended by that job's `suspended_seconds`, once per job (`suspension_credited`, `host_suspended` event), so sleep does not use up the run budget. (4) A gate that still ends `timed_out` with recorded sleep is replayed like an `interrupted` gate when `verification_replay_safe` is true, bounded by `max_recovery_attempts`; without that declaration it still blocks.
- **Tests:** `test_active_clock_excludes_host_sleep` and `test_receipt_records_keep_awake_and_no_suspension_when_awake` in `tests/test_durable.py`; `test_gate_timed_out_by_host_sleep_is_replayed_and_budget_extended` and `test_gate_timed_out_by_host_sleep_blocks_without_replay_safety` in `tests/test_recovery.py`; full suite 160 passed, 1 skipped (Windows 11, 26 Nov 2026). A real Modern Standby cycle was not reproduced in the tests (NOT_ASSESSED); the clock and replay paths are tested with simulated sleep.
- **Files:** `durable.py`, `execution.py`, `tests/test_durable.py`, `tests/test_recovery.py`, `README.md`, `CHANGES.md`, `manifest.json`.
- **Porting notes:** no configuration key, spec field or digest change. Receipts gain optional `keep_awake` and `suspended_seconds`; the run journal gains optional `suspension_credited`. A job already running under an older supervisor keeps its wall-clock timeout until it ends. Propagate while a run is stopped, or let the next session pick it up (each job launches a fresh supervisor from the installed `durable.py`).
- **Research record:** every release is also registered in `chwezi-agentic-research/data/reference/jidoka_releases.csv` (step 5 of "How to port a release").

## 2.5.5 (25 Nov 2026): a run whose plan the owner finished closes as done

- **Why:** the writing engine run blocked on an owner decision (24 Nov 2026). The owner made the decision, finished the last task on `main` and committed `STATUS: DONE`, but the run stayed "blocked" for good. Nothing told the runner that its job was finished.
- **What:** on `resume`, `run` or `start`, a `blocked` or `stopped` run is marked `done` when all of these hold: the committed owner plan starts `STATUS: DONE`; its plan contract, if configured, is committed, clean and completion-ready; no operation is unresolved; the runner worktree is clean; and the verified head and worktree HEAD are both already in the owner branch, so no runner work is lost. The status records `closed_by: owner`, `closed_from`, `owner_head` and the original block reason, says that runner gates did not run on owner commits, and writes a `closed` event. Otherwise the run stays as it was.
- **Tests:** `test_owner_completed_plan_closes_blocked_run_as_done`, `test_blocked_run_stays_blocked_until_owner_marks_done`, `test_unmerged_runner_commit_prevents_owner_close` in `tests/test_recovery.py`; full suite 156 passed, 1 skipped.
- **Files:** `execution.py`, `tests/test_recovery.py`, `README.md`, `CHANGES.md`, `manifest.json`.
- **Porting notes:** no configuration key and no digest change. Safe to propagate while a run is stopped or blocked; a scheduled `resume` then closes a finished run by itself.

## 2.5.4 (21 Nov 2026): release the two post-2.5.3 fixes

- **Why:** two commits after 2.5.3 changed managed files without a release, so the manifest hashes no longer matched and `upgrade.py` refused to install into Medic8 ("Modified managed file: README.md").
- **What:** 146e58b: README records the Codex-on-Windows trap (a linked worktree's Git metadata stays read-only under `workspace-write`; the owner may set `--sandbox danger-full-access` in `runner_args_by_runner.codex`; the runner never adds it). 2cb6bf9: `register-resume.ps1` accepts the task principal without its domain ("Peter" as well as "TECH-KOP\Peter" or the SID).
- **Tests:** the full suite is rerun; no behaviour change in the Python runner.
- **Files:** `README.md`, `register-resume.ps1`, `CHANGES.md`, `manifest.json`.
- **Porting notes:** no configuration key and no digest change. Safe to propagate while a run is stopped. After a change to any managed file, run `release.py` in the same commit.

## 2.5.3 (20 Nov 2026): the runner is named Jidoka (JAD)

- **Why:** the owner named the unattended runner **Jidoka**, the *Jidoka Automated Development* tool (JAD), so every new repository's auto runner carries one name alongside the engines' Kaizen vocabulary.
- **What:** naming only. The README title and introduction and the `run.ps1` help and error text say Jidoka. The folder `auto-agents`, file names, configuration keys, state files and the logon-resume task name are unchanged.
- **Tests:** unchanged behaviour; the full suite is rerun.
- **Files:** `README.md`, `run.ps1`, `CHANGES.md`.
- **Porting notes:** no configuration key and no digest change. Safe to propagate while a run is stopped.

## 2.5.2 (20 Nov 2026): regenerating generated files keeps the quick check

- **Why:** Medic8 lane `area-09` passed six full gates on one slice between 09:41 and 19:30 on 20 Nov 2026 and never published. Its slice feeds generated files (API inventory, API docs, asset manifest). Every time the target moved, the integration command rebuilt them, the driver treated the rebuild commit as new lane work and re-ran the full gate (about 55 minutes plus queueing), and the target moved again meanwhile.
- **What:** in `Execution.integrate`, when an integration command commits only files matched by `integration_overlap_ignore`, the quick check is kept (if the rebase already qualified for it). A rebuilt file outside those globs still forces the full gate.
- **Tests:** `test_regenerated_ignored_files_keep_the_quick_check` (fails without the change), `test_regenerated_source_file_reruns_full_gate`.
- **Files:** `execution.py`, `CHANGES.md`, `tests/test_lanes.py`.
- **Porting notes:** no configuration key and no digest change. A project whose `integration_overlap_ignore` lists generated outputs should make its quick check cover them (Medic8 adds its API inventory test and JS tests).

## 2.5.1 (20 Nov 2026): research setup line in `check`

- **Why:** the owner asked that every PC that builds or runs the runner contribute to the private research repository, so the PC used for writing a paper only needs to pull. The study repository now syncs itself across PCs (its v0.2.0).
- **What:** `driver.research_status()` adds a `RESEARCH:` line to `check` (`preflight`). It reports the clone it finds (`CHWEZI_RESEARCH_REPO`, `CHWEZI_ENGINES_ROOT`, the repository's parent folder, or `C:\wamp64\www`), the clone's `origin`, and whether the Windows task "Chwezi research daily collect" is registered. The line is informational only: it never blocks and changes no run state. README gains "Research metrics".
- **Tests:** `test_research_status_reports_missing_and_present_clone`.
- **Files:** `driver.py`, `README.md`, `CHANGES.md`, `tests/test_driver.py`.
- **Porting notes:** no configuration key and no digest change. Safe to propagate while a run is stopped.

## 2.5.0 (20 Nov 2026): Explore subagent on the cheapest model class

- **Why:** the owner's rule (20 Nov 2026) is Opus and Sonnet for the work, Haiku only for trivial mechanical work, Fable only on explicit human request. Runner sessions already started Explore subagents even though `Agent` is not on their `--allowedTools` (it needs no approval), and Explore inherited the session model. Garage's three Explore calls on 19 Nov 2026 all ran on Opus. A per-user `~/.claude/agents/Explore.md` fixes one PC only.
- **What:** new config key `subagents` (`economy` by default, or `inherit`).
  - In economy mode, `driver.subagent_args` inserts `--agents <status dir>/subagents-economy.claude.json` after the skill arguments and before the owner's arguments (`driver.managed_args`). The file defines `Explore` with tools Read, Grep and Glob and model `haiku` (`driver.EXPLORE_ECONOMY`). It is rewritten when a run starts or resumes.
  - `execution.Execution.prompt` adds one line: delegate multi-file searches to Explore, and keep judgement, edits and verification in the session.
  - `execution.job` reattaches jobs prepared by 2.4.x (skill arguments only) and before 2.4.0 (neither).
  - Codex is unchanged.
- **Live check** (Claude Code 2.1.329, 20 Nov 2026): `claude -p --agents <file>` with a marker prompt ran Explore from the file, not from the user-level definition. All five Explore responses were `claude-haiku-5-5`. `Agent` was not on `--allowedTools`.
- **Tests:** `test_subagents_mode_is_validated`, `test_economy_subagent_file_pins_read_only_explore_to_haiku`, three prompt tests, and the updated `test_adapters_preserve_explicit_arguments_and_add_no_bypass`. 151 tests, OK (1 skipped).
- **Files:** `driver.py`, `execution.py`, `README.md`, `CHANGES.md`, `tests/test_driver.py`, `tests/test_recovery.py`.
- **Porting notes:**
  - Keep owner arguments last, so an explicit `--agents` in `runner_args` wins.
  - Changing `subagents` in a project config changes the run's configuration digest. Do it only between runs.
  - Upgrading the code alone does not change the digest; the default is not written into the config.
  - The effect is measured in `chwezi-agentic-research` amendment A6.

## 2.4.1 (19 Nov 2026): absolute finder path

- **Why:** a live runner's worktree branch only gains `find_skill.py` after the upgrade commit is integrated, so a relative path could point at a missing file.
- **What:** the prompt names the driver's own copy by absolute path (`Path(execution.__file__).parent / 'find_skill.py'`). The finder still resolves engines from the agent's working directory.
- **Tests:** `test_prompt_points_to_on_demand_skill_finder` checks the absolute path.

## 2.4.0 (19 Nov 2026): skills on demand

- **Why:** each runner session loaded every enabled plugin's skill catalogue up front, 285 skill descriptions on this PC, before doing any work. The owner asked that agents reach the Writing, Development and orchestrator skills only when needed. Measured with `claude -p --output-format json` (Claude Code 2.1.327, 19 Nov 2026): 36,216 start-up tokens per request with the plugins on, 30,050 with them off. The 6,166-token difference is repeated on every turn of a session as a cache read. MCP servers made no difference, because their tools are deferred.
- **What:** new config key `skills` (`on-demand` by default, or `preload`).
  - On demand, `driver.agent_command` inserts `--settings <status dir>/skills-on-demand.claude.json` (Claude) or `-p chwezi-runner-on-demand` (Codex profile `$CODEX_HOME/chwezi-runner-on-demand.config.toml`) before the owner's arguments.
  - `driver.skill_args(cfg, write=True)` regenerates those files at run start or resume. Each file switches off every plugin enabled in the user, project and local Claude settings, or in the Codex `config.toml`.
  - `execution.Execution.prompt` adds one line pointing the agent to `find_skill.py`.
  - `execution.job` accepts a job prepared before 2.4.0 (argv without the skill arguments) so an upgraded stopped run can reattach.
- **New file `find_skill.py`:** a ranked search over the canonical folders only.
  - Development `skills/`, Writing `skills/`, orchestrator `chwezi-engine-agents` (or `skills-engine-agents`) `core/instructions/` and `skills/`, Accounting `skills/`, Knowledge Bank `plugins/*/skills/`. Marketplace, `dist/`, module and test copies are never searched.
  - Engines are found as siblings of the main checkout, or through `CHWEZI_ENGINES_ROOT` or `--engines-root`.
  - About 1.5 s over roughly 370 skills.
- **Files:** `driver.py`, `execution.py`, `find_skill.py`, `README.md`, `CHANGES.md`, `tests/test_driver.py`, `tests/test_recovery.py`, `tests/test_find_skill.py`.
- **Porting notes:**
  - The engine list lives in `find_skill.ENGINES`. Add an engine there, not in prompts.
  - A copy whose host has no plugins gets an empty profile, which is harmless.
  - Keep owner arguments last so an explicit `--settings` or `--profile` wins.
  - Codex live check (codex-cli 0.170.0, 19 Nov 2026): with the profile, a session listed 11 skills instead of 165 and used 18,792 input tokens instead of 25,500.

## 2.3.10 (19 Nov 2026): ANSI-tolerant plan reads

- **Why:** an agent rewrote `PLAN.md` with PowerShell 5.1 `Set-Content` (ANSI). Byte 0x97 then stopped the Garage run.
- **What:** plan reads use `errors='replace'` in three places in `execution.py` and in `driver.py`. The prompt asks agents to write UTF-8.
- **Tests:** an ANSI plan and a UTF-8 prompt test in `tests/test_driver.py`.

## 2.3.9 (19 Nov 2026): integration keeps evidence valid

- **Why:** integrate rebased a slice, so the contract's `tested_revision` named a pre-rebase commit and blocked the run. Contract feedback also blocked its own repair session.
- **What:**
  - `plan_contract._rebased_into_head` accepts a revision whose patch (`git patch-id --stable`) is in `merge-base..HEAD`.
  - The pre-launch contract tolerance also applies while pending gate feedback is being repaired.

## 2.3.8 (19 Nov 2026): CRLF evidence digests

- **What:** `plan_contract._evidence_digest_matches` also accepts the digest of the CRLF→LF-normalised bytes, for `core.autocrlf` checkouts.

## 2.3.7 (19 Nov 2026): one publish turn

- **What:** rebase, verify and push happen in one serialised publish turn per repository (released from macOS).

## 2.3.6 (18 Nov 2026): Windows leftovers

- **What:**
  - `dirty()` restores files whose only difference is line endings (event `eol_restored`).
  - `durable.write_heartbeat` treats a Windows `PermissionError` (antivirus lock) as best effort, not fatal.

## 2.3.5 (18 Nov 2026): recovery repairs an invalid contract

- **What:** if an interrupted session left the plan contract invalid, the next session gets the errors to repair (`contract_repair`, event `contract_feedback` stage `recovery`) instead of the run blocking.

## 2.3.0 to 2.3.4 (17 to 18 Nov 2026)

- `worktree_root` (excluded from the config digest) moves the worktree out of `.git`, because Claude Code refuses edits there. `check` warns.
- Network retries (`network_retry_seconds`, `max_network_retries`) and publish retries (`publish_retry_seconds`, `max_publish_retries`).
- `CREATE_NO_WINDOW` on Windows, and a receipt sharing retry of about 8 s (`durable.SHARING_RETRIES`).
- Gate slots first come, first served (2.3.3), and `integration_overlap_ignore` (2.3.4).
