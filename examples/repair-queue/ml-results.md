# Repair queue triage, manual and replay evidence

Run these from the repository root with Python 3.13.7. The examples use the standard library and original synthetic inputs. See the [frozen study](ml-preregistration.md) for assumed review costs, stop conditions and sample design. Ticket events follow the repair-network field names used by ingestion. This benchmark has a purpose-built labelled cohort and does not assert a join to the separate ingest reconciliation ledger.

```sh
python -B examples/repair-queue/triage.py
python -B examples/repair-queue/triage.py --leaky-control
python -B examples/repair-queue/retrieval.py
python -B examples/repair-queue/production.py
python -B -m unittest discover -s examples/repair-queue -p test_ml.py -v
```

Use `--tickets` and `--labels` together to replay JSON arrays. The ticket array requires `ticket_id, group_id, site, revision, opened_at, effective_at, observed_at, text`. The disposition array requires `ticket_id, label, observed_at`. Only opening text reaches the scorer. Use `--manual` and `--queries` for replacements matching the supplied [passages](fixtures/manual-passages.json) and [queries](fixtures/manual-queries.json). Use `production.py --output PATH` to retain bundles and evidence in a new isolated directory under that path.

## Original route

At `bfe2f172` the Python ML reference ran a multinomial Naive Bayes example with 18 training and six test tickets. It learned 203 terms. Held-out recall was 2/3 urgent and 3/3 routine. That separate fixture had no development policy, group or site and time holdout and no replay of delayed labels. The adaptation metadata example reported inference `NOT_ASSESSED`. The original curated retrieval example ranked the expected passage first in both relevant cases and caught one unsupported claim. Its negation ablation demonstrated the false acceptance produced by judging against normalised text alone. These routes used different cases and remain available.

## Triage

The default run evaluates 63 input versions consolidated to 30 train, 12 development and 12 holdout groups. The learned model fits cosine centroids from the 118-term TF-IDF vocabulary of training openings. Development threshold costs for 0, .05, .10, .15, .20 and .30 were 0, 0, 3, 3, 6 and 12 assumed staff-minutes. Each sent two priority notifications. The frozen tie-break selected 0. A zero margin or no vocabulary match still abstains. The margin is the difference between the nearest and next-nearest centroids and has no probability interpretation.

| Slice and method | Macro-F1 | Coverage | Priority alerts | False priority alerts | Missed priority | Assumed staff-minutes |
|---|---:|---:|---:|---:|---:|---:|
| Development rule | .638 | 12/12 | 3 | 2 | 1/2 | 45 |
| Development centroid | 1.000 | 12/12 | 2 | 0 | 0/2 | 0 |
| Cedar rule | .700 | 12/12 | 2 | 1 | 1/2 | 37 |
| Cedar centroid | .867 | 12/12 | 1 | 0 | 1/2 | 25 |

Cedar class sizes were seven routine, three parts and two priority. With columns routine, parts, priority, abstain, the rule's confusion rows were `6,0,1,0`, `1,2,0,0`, `1,0,1,0`. Centroid rows were `7,0,0,0`, `0,3,0,0`, `1,0,1,0`. The CLI emits unrounded per-class precision, recall and F1. Cedar priority precision improved from 1/2 to 1/1. Both methods sent the sizzling loom ticket to routine when the dispatcher needed immediate review. Retain the rule and staffed review. Lower fixture cost does not meet the zero missed-priority gate.

The deliberately leaky CLI exits 2 with `inference accepts only the opening text field`. The tests also alter a later ticket note and a held-out label and confirm that fitting and threshold selection remain unchanged. They reject group or normalised duplicate text crossing the partition and reject a label predating prediction.

## Manual

Both rankers returned Recall@3 1.000 and MRR@3 .917 over six queries with relevant current passages. Five claims had valid supporting spans and all three required abstentions succeeded. Retain plain overlap.

- The local shift card ranked first for `current-authority`. The answer cited the governing 90-second instruction at rank two. The same manual returned 30 seconds on 31 August and excluded that passage on its 1 September expiration date.
- For `conflicting-peers`, both applicable passages were retrieved. Their disagreement prevented an answer. `obsolete-only` had no current passage. `scope-unknown` abstained even with lexical hits. The tray tag answer preserved the original negation.
- The query oracle is evaluated after answering. Changing its expected claim leaves the retrieved passages and returned extract unchanged. This deterministic extraction example has no generated answer quality measurement.

## Production replay

The genuine centroid model runs on saved synthetic opening text. Fault injection alters a bundle on disk, removes it from the active path and sends invalid request input. A fresh active load rejects the altered artifact, a missing model returns an abstention, and rollback reloads the identified rule. All 12 rule decisions after rollback matched their saved baseline. The training data, model, configuration, feature contract and code each have a distinct manifest ID.

The first assessment had eight observed labels and four pending. It could establish no matured priority outcome. When the final four labels arrived, the same decision log exposed one missed priority. Replaying duplicate decisions produced identical scores. The replay saw 44 unseen token occurrences out of 84 at Cedar. The operational verdict was to retain the staffed rule.

One Windows run yielded 300 warm observations per route. Rule p50/p95/p99 were 0.0160/0.0403/0.0508 ms. Centroid was 0.0379/0.0814/0.1026 ms. Peak traced inference allocation was 1,778/1,962 bytes, rule/centroid. The bundle files were 679/9,808 bytes and rollback took 6.6733 ms. These are local measurements and vary across runs. Memory tracing was a separate pass and reports Python allocations during warm serving. Production throughput, end-to-end latency, staffing costs and billing remain `NOT_ASSESSED`.

The Python Software Foundation 3.13 reference was checked on 29 November 2026 for the scoped contracts of [perf_counter_ns and process_time_ns](https://docs.python.org/3.13/library/time.html), [allocation tracing](https://docs.python.org/3.13/library/tracemalloc.html) and [SHA-256](https://docs.python.org/3.13/library/hashlib.html). These APIs were exercised on the installed patch version above. Recheck on interpreter or measurement changes. Content hashes detect drift against the expected ID. An authenticated release registry and protection against malicious replacement of both the pointer and the bundle are outside this local exercise.

## Independent second wave

The reviewer exercised `659aefae` with separately authored inputs and found two semantic failures.

| Challenge | Wave-one result | Correction in `b73749a0` |
|---|---|---|
| All 12 dispositions mature and centroid routes produce two priority notifications and six abstentions | The candidate had lower assumed cost, 18 vs 58 minutes, and no missed priority. The gate counted two priority notifications against the three-per-12 capacity and returned `consider_staffed_shadow`. | Both work items consume the dispatcher allocation. The gate reports eight combined reviews against three and retains the staffed rule. |
| Current passages exist for the queried mechanism, but the query asks about warranty coverage | The ranker found the mechanism and returned an unrelated lock setting. | Exact-topic lookup remains supported. A more specific query needs matching detail in the selected passage. The warranty query abstains even when retrieval finds a current passage. |

The code reports capacity separately from quality and the label-maturity gate. The manual check uses a lexical scope heuristic for this curated corpus. Other paraphrases, mixed-intent queries and arbitrary source text require separate evaluation. The fixed experiment again produced the same metric values and verdicts above, and all 11 focused tests passed.

Five Windows reruns of the revised replay had 300 in-process warm calls per route per run. Centroid p50 ranged .0322-.0642 ms, p95 .0581-.1456 ms and p99 .0753-.9607 ms. Rule p95 ranged .0172-.0407 ms. Recovery ranged 4.2537-9.2460 ms. Peak traced centroid allocation was 1,962 bytes in every run. Process CPU readings were 0 or 15.625 ms for the centroid loop. These short runs hit clock resolution and do not estimate a CPU cost per request. Every run restored the same decisions and met the local timing and allocation budgets. The candidate bundle ID, including the revised code identity, was `21abd9ef5dc0dc5c8dc41d81eeaa03046b9e78302fa0708449c478c8b4e8e6b6`.

A separate date boundary test supplied week notation for 27 July. The prior code accepted that value and applied the September instruction because it compared the string with calendar dates. Both query and passage dates now require canonical calendar notation. The malformed CLI query exits 2 with `expected calendar date YYYY-MM-DD`; the historical calendar query still returns the older instruction. This behaviour was verified against the [Python 3.13 date parser reference](https://docs.python.org/3.13/library/datetime.html#datetime.date.fromisoformat) and the installed runtime on 29 November 2026.

## Sealed transfer

The independent reviewer ran the ordinary CLIs against separately frozen inputs at `4d7b877c`. No held-out terms or questions were used for further fitting or threshold selection.

- The 35 event versions produced 14 train, seven development and ten holdout groups. Eight of ten holdout dispositions had matured. Rule and centroid macro-F1 were .1818 and .4333 on those eight. Both missed both known priority cases. The candidate covered four of ten openings, requested six manual reviews and sent zero priority notifications. Estimated burden increased from 62 to 68 staff-minutes. The CLI retained the staffed rule.
- Manual retrieval had Recall@3 and MRR@3 of 1.000 on four queries with relevant passages. Seven of seven answer dispositions passed, comprising three cited answers and four abstentions. The original warranty and combined-capacity counterexamples also passed after repair.
- Replay started with zero observed labels and backfilled to eight against unchanged predictions. The known-good rule restored the same decisions. Across three local runs, centroid p95 was .026-.114 ms, rollback was 4.60-7.29 ms, and peak process working set was 21.25-21.32 MiB. The process figure includes the interpreter and differs from traced allocations during inference. Billing remains `NOT_ASSESSED`.

The cohort is synthetic and small. These results support the local fallback decision and the tests for rejecting a candidate. They leave any claim about accuracy at a real repair site unassessed. Reopen the release decision only with representative opening messages, matured dispositions and observed reviewer capacity.

### What happened to the eight adjudicated openings

Rows are observed labels. The four count columns show the actual output. Precision is zero when the method made no prediction for that class. Abstentions remain visible when calculating recall.

| Method | Observed | Routine | Parts | Priority | Abstain | Precision | Recall |
|---|---|---:|---:|---:|---:|---:|---:|
| rule | routine | 3 | 0 | 0 | 0 | 0.375 | 1.000 |
| rule | parts | 3 | 0 | 0 | 0 | 0.000 | 0.000 |
| rule | priority | 2 | 0 | 0 | 0 | 0.000 | 0.000 |
| centroid | routine | 2 | 0 | 0 | 1 | 1.000 | 0.667 |
| centroid | parts | 0 | 1 | 0 | 2 | 1.000 | 0.333 |
| centroid | priority | 0 | 0 | 0 | 2 | 0.000 | 0.000 |

Five of the eight known outcomes fell in the model’s abstention column. The sixth abstention was on an opening with a pending label. All six used a staff slot at decision time. Neither method raised a false priority alert in this panel. Do not treat zero alerts as evidence that the dispatch policy is effective.
