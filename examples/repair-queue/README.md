# Choose the next shift’s repair queue

A fictional repair network wants to shorten its unresolved queue. At shift handover a lead can check the site counts, request missing outcomes and assign a limited number of tickets to staff. The study uses original synthetic data and the Python standard library.

1. [Replay the incoming batches](data-evidence.md#reproduce). Check the cutoff, repeated revisions, changed schema and quarantined records against the ledger.
2. [Open the operator report](operator-report.html). Compare the sites before acting on the pooled rate. The same trial checks a recursive parts catalogue against a separately written oracle.
3. [Run the triage, passage and recovery trials](ml-results.md). Compare the fixed rule with a fitted text model and examine false alerts, missed priorities, manual workload and the effect of late labels.
4. Keep the staffed rule. The synthetic classifier improved average classification performance but missed an urgent ticket in the original withheld cohort. The dated lexical manual answered supported questions with a passage and abstained where evidence was inadequate.

Run the entire focused suite from the repository root with `python -m unittest discover -s examples/repair-queue`. The separate fixtures exercise different failure modes and share the event vocabulary. The small samples support repeatable checks. Their staffing costs and queue outcomes do not estimate effects on a live network.
