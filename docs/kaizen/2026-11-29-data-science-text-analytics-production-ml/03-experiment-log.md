# Baseline, two review waves and final transfer

Original bfe2f172f5b12be6ab85fed760fe530ba9488fa3. First candidate 659aefaed012bfa541e8121a411a4c646765a117. Second candidate b73749a07baa8f8e53e1962396626d6a64a6edf1. The reviewer froze the first candidate before revealing the independent challenge and preserved original failed cases when a later repair was made.

| Trial | Original | Wave one | Wave two | Independent final |
|---|---|---|---|---|
| Grouped classification | Existing NB macro-F1 1 on seven prefiltered early labels | Rule/model .200/1.000 on development, .200/.933 on challenge. Incorrectly permits 8 reviews against 3 slots. | Both kinds of review count. Eight against three holds. Split leakage and forbidden label fields exit 2. | On eight matured labels, rule .182, existing NB .367, centroid .433. Every method missed both priority cases. Six manual reviews on ten openings. Estimated loss 62→68. Keep staffed rule. |
| Manual lookup | Baseline supported 2/4 early and 3/7 sealed dispositions | Matched a warranty question to an unrelated lock instruction | Unsupported intent abstains. A further date guard rejects week-format dates that previously admitted a future instruction. | Whole panel 7/7 dispositions, 3 cited answers, 4 abstentions. Recall@3 and MRR 1 on four answer sets. Retain lexical overlap. |
| Ingestion, cohort view and parts | Existing event import lacks changed-schema replay | Hand ledger reconciles. First report misses reverse-direction subgroup reversal. | Both reversal directions detected. Replay 8,000 records, p95 1,513→195 ms on comparable local 7-run observations. | Seven inputs with three accepted, a duplicate and three invalid records. Reverse/repeat materializes identical state. Shared part IDs, cycle and dangling links survive the round trip. |
| Restore and backfill | No comparable integrated fault rehearsal | Saved bundle and known-good fallback | Operational gate holds on false alerts plus manual reviews | Restores original decisions and backfills 0→8 labels. Three centroid p95 values span .026–.114 ms. Local rollback 4.60–7.29 ms. |

The direct experiment used 30/12/12 groups and the independent terminal panel used 14/7/10. The native NB example has a different interface and required an external adapter to supply eligible rows. Detailed confusion, per-class precision/recall and cost assumptions are in [the model evidence](../../../examples/repair-queue/ml-results.md). The pooled chart and seven-run benchmark are in [the data evidence](../../../examples/repair-queue/data-evidence.md).

Run from the repository root.

~~~sh
python -m unittest discover -s examples/repair-queue
python examples/repair-queue/triage.py
python examples/repair-queue/retrieval.py
python examples/repair-queue/production.py
python examples/repair-queue/benchmark_data.py
~~~

See [runtime and source checks](runtime-and-sources.md) for the fitted model, the deterministic procedures and unmeasured outcomes.

## Independent transfer after both readings

Revision `29bfbef14b9a305941bfa2af24c0103f17c311b3`. Original, reversed and repeated input produced byte-identical materialized output at two cutoffs. The later snapshot blocked one ticket and preserved both competing source revisions and one malformed record. Dated manual lookup answered two questions with supporting passages and abstained on the third. The original ranking adapter produced one correct disposition in three. A separate operator report with 7 of 13 known outcomes showed the rows correctly but sent the supervisor to every lead although one site accounted for both missing outcomes.

The local independent review preserved the original failures, tested commands and input identities. Its SHA-256 is `551a6fe39eb52cd6fe8db35be8902f0245d924169e608cdc1f731d3220ceef8a`. The [validation record](04-validation-record.md) includes the clean-checkout rerun.

## Corrected operator action and fresh transfer

The original partial presentation case remains above. Three new cases were frozen before the repair was assessed. On the original case plus these three, the earlier and repaired reports both reconciled counts in 4/4. The earlier report met the joint action and percentage criteria in 0/4, the repaired report in 4/4. The supervisor now sees 53.85% for 7/13, the site carrying both missing outcomes, the correct leads when several sites are affected, and no request to chase labels when all eligible outcomes are known. The cutoff excluded an immature ticket. The fixed chart displays the percentage directly, includes it in the chart tooltip and keeps the exact fraction in the table.

The Community renderer at `8ec50744642f4c1b1a2ce195574ce52e4af326ec` produced the same 5,058-byte default artifact as the tested checkout, Git blob `05e739c28dacc8287293fbb886ec28390d7b5132`. SDLC at `1aac16bd732f907e010496f3aa0f7afbc7b8351e` bound that artifact to the observed receipt. Its narrow check exited 0 and the complete release trace exited 1. The independent review SHA-256 is `d34fb32217e6971170acfb5e9cd4389697f1f3556a269a2bc6ae3c67fec27e25`.
