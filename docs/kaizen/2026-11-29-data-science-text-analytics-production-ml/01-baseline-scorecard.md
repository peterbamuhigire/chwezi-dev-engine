# Evidence coverage across ten dimensions

Initial published score **40/100**, with a ceiling of 65. Retained local evidence coverage **90/100**. Two observations per dimension are worth 50 points each. A point requires a demonstrated result. Missing coverage earns zero. These scores summarize the explicitly listed checks, not product or organization-wide maturity.

| Dimension | Two observable checks | Initial /100 | Retained /100 | Evidence and limits |
|---|---|---:|---:|---|
| Product decision | A fixed baseline can score text; release uses both subgroup errors and staff capacity. | 50 | 100 | Old NB baseline and all-labelled 8/3 review-budget counterexample. |
| Architecture and ownership | Separate ML and manual lookup; separate delayed labels from serving input. | 50 | 100 | Existing distinct examples. The new CLIs reject inference fields containing labels. |
| Correctness and dependency hygiene | Run original classifier; reproduce the repair example without third-party packages. | 50 | 100 | Old train/score and retained standard-library test suite. |
| Test depth | Test supported answers; separately test incorrect scope and label leakage. | 50 | 100 | Existing retrieval tests, new warranty abstention and split/field negatives. |
| Security and privacy | Use original fixtures with no client corpus; exercise a production authorization boundary. | 50 | 50 | Local synthetic inputs only. Real service authorization unassessed. |
| Reliability and capacity | Measure sample inference latency; rehearse combined manual capacity and recovery. | 0 | 100 | Distributions in ml-results and two waves of cache timings. |
| Data integrity and audit | Replay an accepted key; test late correction plus changed-schema quarantine. | 50 | 100 | Baseline event import covered narrower idempotency. Independent 7-input final ledger. |
| Operator experience | Expose significant subgroup reversal; observe an actual shift supervisor using the report. | 0 | 50 | Both reversal orientations, browser accessibility tree and narrow/zoom renders. Human trial open. |
| Build and recovery | Demonstrate a saved fitted model; recover decisions after a damaged bundle and backfill. | 50 | 100 | Original NB and production rehearsal with 0→8 outcomes. |
| Documentation and handoff | Name the engineering owner; provide a normal path from question to checked decision. | 50 | 100 | Engineering README and repair-queue entry. |

For each row, two demonstrated checks are PASS in the listed scope with direct evidence. One of two is partial coverage, and an unexecuted criterion is NOT_ASSESSED. A directly observed wrong decision is FAIL even where a second criterion passes. Confidence is limited to these fixtures and versions. The revision, primary case panels, stop conditions and cap were frozen before implementation. This numerical crosswalk was computed afterwards from the pinned evidence, so it is a retrospective audit and was not a preregistered forecast. See the [experiments](03-experiment-log.md) and [command ledger](04-validation-record.md).
