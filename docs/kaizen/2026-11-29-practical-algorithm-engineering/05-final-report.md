# Which workshop guarantees changed

| Trial | Baseline | First revision | Retained revision |
|---|---:|---:|---:|
| Core development | 135/135 | 135/135 | 135/135 |
| Unseen core challenge | 86/86 | 86/86 | 86/86 |
| Scale correctness | 42/42 | 42/42 | 42/42 |
| Changed depot objective and interactive protocol, including two clarification cases | 48/50 | No separate submission | 50/50 |
| Supplementary unfamiliar clarification | 0/4 | No separate submission | 1/4 |
| 50 jobs, 300-node cap | Feasible 51, upper bound 76 | Same executable | Proved 51, upper bound 51 after 118 expansions |

The baseline and first-revision core programs were byte-identical. The independent evaluator rechecked correctness from a clean retained tree. The original transfer failure and supplemental limitations are preserved. An extra prose rule did not improve blinded scores and was discarded. No change in general natural-language competence is established.

Construction and retrieval cost can point in different directions. The pattern-matching trial at nominal scale 20,000 needed 2,586 peak traced bytes for sparse-hit queries against a prebuilt pattern, compared with 3,213,121 for a straightforward built-in match with a full offset map. Both produced the same output. Dense overlaps raised the two peaks to 6,068,362 and 8,077,129 bytes. Identical query code showed substantial timing variation across runs. Neither the memory comparison nor the reduction in search expansions supports a general wall-time speedup.

For the runnable entry point, use [the workshop guide](../../../skills/languages/algorithm-selection-and-complexity/examples/workshop/README.md). Start from the [scope](00-scope-and-evidence.md), inspect the [experiment record](03-experiment-log.md), then reproduce the [validation checks](04-validation-record.md).
