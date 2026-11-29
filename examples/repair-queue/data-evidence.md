# Repair queue data and operator report

At the start of a shift the queue lead checks which sites have unresolved work
and follows up on missing outcomes before allocating the next shift. The
operator uses ticket state known at the cutoff and a separate descriptive view
of resolution within 48 hours of opening. Keep both as local examples. A
causal conclusion, automated priority rule or production release requires
additional evidence.

## Reproduce

Run from the repository root with Python 3.11 or later. The worked example uses
only the standard library. The local test runtime was CPython 3.13.7 on Windows.

```sh
python examples/repair-queue/ingest.py --as-of 2026-01-10T00:00:00Z examples/repair-queue/fixtures/ingest-a.jsonl examples/repair-queue/fixtures/ingest-b.jsonl
python examples/repair-queue/analysis.py --output examples/repair-queue/operator-report.html
python examples/repair-queue/catalogue.py
python examples/repair-queue/benchmark_data.py
python -m unittest discover -s examples/repair-queue -p test_data.py
```

Open [the operator report](operator-report.html) locally. Read the finding,
compare the earlier and later bars in each site row, then verify the counts in
the tables before contacting the site leads. The chart uses a zero-to-100
scale, labels every bar and has an equivalent text table. The report has no
remote resources. It uses platform sans serif for reading and Georgia or a
platform serif for headings, with no font files bundled. For the offline
report, the registration set a 40 KiB size and a one-second local open budget.

## Contracts

- Input JSONL is versioned synthetic fixture data. Site and ticket ID form the
  ticket key. A positive revision identifies a version. Version 1 has
  `text` and version 2 has `description`, which normalises into `text`.
  Timestamps are UTC. The effective and observed timestamps must both be on
  or before `--as-of`. A scheduled state may be observed before it takes
  effect. The highest available revision wins. Same-version identical payloads
  retain all source positions. Same-version variants are quarantined, and a
  conflict in the latest available revision blocks that ticket from the
  snapshot. Each source position includes a file digest.
- `counts.input` counts lines of unique source artifacts, identified by
  basename and SHA-256. Every line is assigned to accepted (one per valid
  available revision), duplicate, conflict, unavailable, or invalid.
  Quarantine is an offline audit output and can include row errors discovered
  after the decision clock. Only `tickets` represents as-of decision data.
  Keep run metadata and quarantined lines out of prediction inputs. The sample
  has no concurrent writer, mutable checkpoint, database or production feed.
- Resolution analysis has a separate opening roster and label file. Join by
  site and ticket ID. Include tickets opened in the indicated half-open UTC
  periods and aged at least 48 hours at cutoff. The metric is resolved within
  48 hours divided by tickets with a known 48-hour outcome. An outcome arriving
  after cutoff or absent from the label file is reported missing. Blank
  resolution in a visible observation at or after 48 hours means unresolved.
  Labels remain outside ingestion and any prediction path.
- Catalogue definitions carry identity, fields and ordered children. Later
  occurrences of an existing part use references. Unresolved link endpoints
  are reported and preserved. Definitions enter through the declared root
  structures, so this format has no separate disconnected-node inventory.
  Cycle-closing edges describe one deterministic traversal and do not
  enumerate all cyclic edges. The independent oracle
  asserts reachable IDs, shared relay references, one closing edge, the
  missing parent and representative fields after a JSON round trip.

## Check by hand

At 10 January UTC, Atlas R-101 revision 1, Birch R-101 revision 2 and Birch
R-102 revision 1 are open. At 13 January, Atlas R-101 is closed under revision
2, Birch R-101 is still open, and the two Birch R-102 revision 1 deliveries
disagree. The future-effective Birch revision 3 stays unavailable at both
cutoffs. Available ledger entries reconcile as follows.

| Cutoff (January UTC) | Source lines | Accepted revisions | Duplicate | Unavailable | Invalid | Conflicting rows | Output tickets |
|---|---:|---:|---:|---:|---:|---:|---:|
| 10 | 11 | 4 | 1 | 3 | 3 | 0 | 3 |
| 13 | 11 | 4 | 1 | 1 | 3 | 2 | 2 |

The rejected lines are A5 (invalid status), A6 (corrupt JSON), and B3
(unsupported revision of the schema). A3 and B4 are the conflicting ticket
variants at the later cutoff. The original pipeline route covers resumable
watermarks and versioned upserts. Applying the ordinary latest-revision view
to the two Atlas deliveries produces `closed` in both delivery orders, whereas
the decision at 10 January sees `open`. That comparison is a small baseline
reproduction of the route's gap for historical decisions.

| Site | Earlier resolved / known | Later resolved / known | Earlier missing | Later missing |
|---|---:|---:|---:|---:|
| Atlas | 8/10 | 9/10 | 1 | 0 |
| Birch | 1/5 | 6/20 | 0 | 2 |
| All sites | 9/15 | 15/30 | 1 | 2 |

Atlas rises 80% to 90% and Birch rises 20% to 30%, while the combined observed
rate falls from 60% to 50%. Birch supplies 5/15 and then 20/30 of the known
outcomes. The pooled drop remains under the most favourable missing-outcome
assignment for the later period, 9/16 versus 17/32. Birch has 14 later tickets
known to be unresolved at 48 hours. The queue lead can also confirm its two
missing outcomes. The fixture shows an association and a mix shift, with no
evidence about the benefit of a staffing change.

## Verification and choice

The replay uses a dictionary keyed by revision identity and another by
canonical payload. Expected indexing work is linear in lines plus their
contents. Stable output adds sorts of distinct keys, source positions and
quarantine records. A run-local cache reuses successful parses of up to
1,024 exact line payloads, while retaining every source position. Origins
stay in memory, so duplicates still consume space proportional to their
lineage. Catalogue traversal has an explicit stack and indexes IDs, making
traversal linear in definitions, links and child occurrences apart from
copied field values and sorted diagnostic output. References stay as IDs.

The skew benchmarks use 2,000 and 8,000 workload units, seven timing runs per
size, variation reported as all observations, and nearest-rank p95 (the max
of seven). The acceptance gates are small-to-large median growth of at most
10x and an 8,000-unit p95 of at most one second on the local host. The replay
reports separately instrumented Python allocator peak, without equating it to
process RSS. These bounds apply to the synthetic local workloads.

| Run | 2,000 median / p95 ms | 8,000 median / p95 ms | Median growth |
|---|---:|---:|---:|
| Replay, first wave | 177.122 / 251.244 | 954.524 / 1,513.283 | 5.39x |
| Replay, second wave | 64.685 / 145.806 | 143.940 / 194.678 | 2.23x |
| Catalogue, first wave | 77.438 / 267.672 | 304.217 / 485.025 | 3.93x |
| Catalogue, second wave | 161.285 / 373.502 | 492.031 / 901.443 | 3.05x |

The first replay exceeded the p95 budget. The bounded parse cache preserves
the hand-checked output and reached the registered bounds on the second
replay. Python allocator peak for the 8,000-row run was 7,486,568 bytes
before and 7,075,376 bytes after. Both waves ran on the same Windows host
under concurrent validation load. Resource variance makes the observed
speedup workload-specific. The independent second-wave review also found a
missed reversal when all site rates fell and the pooled rate rose. The
report now highlights both directions and the regression test checks
reversal, ties and missing site rates.

Use the site table and the exact cutoff query as the first release candidate.
Keep the original input digests and prior report when regenerating from an
extended label window. If reconciliation fails or blocked tickets appear,
inspect the quarantined revisions and rerun the previous accepted input set.
The latest local report is a candidate for a shift-lead walkthrough.

For a workload scenario, if a review takes 90 seconds and visiting the queue
manually takes 4 minutes once per shift, six false priority alerts would cost
9 minutes per shift before accounting for delays to real work. At 30 decisions
per shift, a hypothetical 1,000 ms per decision adds up to 30 seconds of
compute wait if calls run serially. These are sensitivity inputs. Billing,
real operator time saved, production latency and deployment recovery remain
unmeasured.

The datetime parser and duplicate-object hook were checked against the Python
3.13 library documentation on 2026-11-29. The input contract is narrower than
the library's ISO parser. No external datasets, model weights or source text
enter this workflow. [datetime reference](https://docs.python.org/3.13/library/datetime.html#datetime.datetime.fromisoformat),
[JSON reference](https://docs.python.org/3.13/library/json.html#repeated-names-within-an-object).

A malformed graph trial placed a null occurrence before a valid sibling. The first implementation interpreted null as the end of iteration and silently omitted the sibling. Both transformation directions now reject the malformed occurrence. A reference to an absent, named part remains a separate diagnostic.
