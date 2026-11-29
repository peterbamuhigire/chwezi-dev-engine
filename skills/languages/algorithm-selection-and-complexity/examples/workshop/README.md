# Offline workshop planner

Run the module on CPython 3.13 with `python -B planner.py`. Send one UTF-8 JSON object per line. For example:

`{"family":"jobs","input":{"jobs":[[0,2,5],[2,3,8],[1,4,10]]}}`

returns `{"status":"ok","selected":[0,1],"value":13}`.

The module has no third-party dependencies, network calls or persistent state. Each request validates its declared invalid conditions. An unsupported family, mode or operation produces an invalid response and a standard error diagnostic. Both JSON input and output are materialised one request at a time. Complexity below refers to the algorithms unless it includes output explicitly. Integer operation counts omit the cost of processing individual bits.

## Prerequisite order

Directed edges mean earlier-to-later precedence. Adjacency sets implement duplicate and idempotent update semantics. Iterative depth-first search marks active vertices on the current trail. An edge to an active vertex closes a cycle from that vertex's trail position, with a two-entry witness for a self-loop. If every trail finishes, reversing the finish sequence yields a valid topological order because each edge's destination finished before its source. Every edge and vertex is examined at most once per state, so each graph terminates in O(n + m) expected time and uses O(n + m) working space including adjacency. The response retains a witness for each state. A cycle ends traversal for that state and updates can still remove it.

Recompute after edits. A maintained topological order adds complexity, and a full witness is already required after each update. A workload dominated by repeated large-graph queries with cheaper certificate requirements would reopen this choice.

## Travel

All edges are validated before searching, including negative minutes in a disconnected component. Time mode uses Dijkstra when the hop cap is absent or at least n - 1. Nonnegative minutes allow an optimum with every cycle removed, so a shortest simple path obeys that cap. A heap pop with a current distance settles that distance, and predecessor edge IDs reconstruct the route. Unconstrained time takes O((n + m) log(m + 2)) time and O(n + m) space.

A tighter time hop cap and every adjusted request use hop layers. Within each vertex and layer keep nondominated (minutes, objective) labels. A label with no more minutes, no greater objective and no more hops can replace another label before any common suffix, including a suffix with negative adjustment. Reverse Dijkstra supplies a lower bound on minutes still needed to reach the target. The search considers the target at every layer, including layer zero, and continues expanding it. This permits profitable revisits. The search terminates after the cap or once no new label survives. It reports unreachable when there was no admissible target label.

For hop cap H and integer time budget B, a vertex has at most L = B + 1 distinct minute labels per layer. A conservative bound for layered work after reverse Dijkstra is O(H(mL + nL log(L + 1))) time and O(n + m + HnL) space including retained predecessor chains. Memory depends on reachable nondominated states, so no array is allocated using the full numeric budget. Parallel choices with minute weights 1, 2, 4 and onward and opposing costs can still make the frontier exponential in the number of layers. Dijkstra on adjusted totals would invalidate its settlement guarantee, and unlayered shortest paths would discard admissibility information.

The ordinary request left admissible signed-walk length unspecified. The public contract requires a hop cap in adjusted mode. A zero-minute self-loop of adjustment -1 can drive the objective arbitrarily low under a fixed time budget and arbitrarily many hops. The CLI rejects an adjusted request that omits the cap. The contract gives no production cap, workload distribution or latency target. Those capacity decisions remain `NOT_ASSESSED`.

## Nonoverlapping jobs

Sort positive-duration half-open intervals by finish. For each interval, binary search the compatible prefix ending at or before its start. The optimal value for a prefix either skips its last job or takes it plus an optimal compatible prefix. Zero represents the empty choice, and backwards reconstruction follows recorded decisions. The recurrence terminates after n entries, with O(n log(n + 1)) time and O(n) space. A nonpositive duration is invalid. A greedy earliest-finish choice maximises an unweighted count, which is a different objective.

## Rolling inventory

A one-pass merge consumes time-ordered events before same-minute queries. A queue contains distinct logical events in the interval (t - window, t], and a count map reflects that queue. Expired entries are dropped before ranking. The merge consumes the remaining input after the final query to validate ordering and conflicts. Selection can use a bounded heap when k is small, with the key `(-count, sku)`.

For E event records and A(t) active SKU counts at query t, expected time is O(E + Q + sum over queries of A(t) log(1 + min(A(t), k))), treating hash and string comparisons as unit operations and zero-k ranking as constant. The active queue and count map take O(W + A) space for up to W active occurrences and A active SKUs, plus one lookahead. **Exact global retry validation separately retains O(U) records for U distinct event IDs over the whole request**, plus bytes for ID and SKU strings. Outputs have their own storage. A cache bounded by the event window would overlook conflicts against expired IDs. A memory-bounded production implementation needs a bound on the global ID domain or an authoritative external exact ID store. Neither is supplied. Disorder, a conflicting retry, or an invalid window or k rejects the request.

## Multilingual label search

Each leading run of marks or non-mark code point with following marks forms one span. Each span uses the contract's NFKC, casefold, NFKC sequence. KMP carries the length of the longest viable pattern prefix after each transformed code point and falls back through the prefix table, retaining overlaps. A ring of the last P contributing original starts, together with the current span's end, gives the original code-point range for a match of length P. An expansion can yield a repeated original range at a distinct transformed match position. Empty transformed patterns are invalid. Every span and its emitted characters are processed to termination.

After Unicode transformation, matching takes O(P + T + R) time for T transformed label code points and R matches, plus transformation cost. Working storage is O(P) beyond input, output and the largest original or transformed span. The segmentation is contract-specific and leaves grapheme-, locale- and collation-aware interpretation unspecified. The local run used Unicode tables version 15.1.0. [Python 3.13 Unicode data reference](https://docs.python.org/3.13/library/unicodedata.html)

## Mixed-magnitude totals

Each finite binary64 reading is an exact integer multiple of 2 raised to -1074. `as_integer_ratio()` supplies its numerator and power-of-two denominator. The accumulator shifts to that common unit, so the running integer represents the exact sum and never incurs float cancellation or intermediate overflow. The final `Fraction` conversion rounds once to binary64. A separate left-to-right ordinary accumulator reproduces the naive operation and reports null if nonfinite. A final conversion overflow reports `overflow`. An empty sum is zero.

For N samples there are O(N) conversions and integer additions, with accumulator width at most 2,098 plus ceil(log2(N + 1)) magnitude bits. Working space is that accumulator plus transient operands and the final conversion. The method terminates after consuming the finite array. On the local interpreter, `[max, max, -max]` produces a stable finite result with a null naive sum. [Python 3.13 float numeric types](https://docs.python.org/3.13/builtins/stdtypes.html) · [Python 3.13 rational arithmetic](https://docs.python.org/3.13/library/fractions.html)

## Profitable field rounds

Travel is a per-job resource charge. The prerequisite DAG yields bit masks for each job's prerequisite closure and descendants, both including the job. The mandatory closure is contained in every feasible result. Its load and travel are independent minimums because all resource charges are nonnegative. If either is above its limit then infeasibility is proved with zero expansions. Otherwise the mandatory closure is itself feasible and a deterministic greedy pass can improve it. The local test sets capacity 1 for a mandatory chain of load 2. At capacity 2 and the same travel budget that case succeeds at value 55, again with zero expansions.

A search state stores the selected mask, surviving undecided positive jobs, remaining amounts for each resource, and accumulated reward. Every explored state is one state removed from the stack for evaluation. The initial closure, one greedy incumbent and the root relaxation preceding search do not count as expansions. Including a job adds each missing prerequisite once. Excluding a job removes its descendants from future choices. An optimum can omit optional nonpositive jobs that are neither mandatory nor prerequisites of selected positives. Branching on positives plus their forced closures therefore covers at least one optimum. Each branch fixes at least one undecided positive job. An infeasible inclusion is discarded immediately.

For a bound, drop prerequisite costs, negative rewards and mutual effects. Over individually affordable positive jobs, apply density-sorted fractional knapsack to load alone and travel alone, with free rewards first. Each relaxation bounds every allowable completion. Floor the gains because feasible rewards are integer, then add current value to the smaller gain. When the initial gap is positive, sum the two residual budgets. If every optional positive job consumes at least d > 0 combined integer units, at most floor((capacity + travel)/d) such jobs fit. Multiply that count by the largest optional reward and add forced value for another root upper bound. Omitting nonpositive rewards and prerequisite charges can only raise this bound. A zero-charge optional positive disables this certificate. Prune if the state bound cannot exceed the incumbent. Exhaustion or agreement with the root bound proves optimality. If the node limit is reached with an open gap, return the checked feasible answer as `best_known` and the root bound as a conservative certificate. At zero nodes the mandatory proof or root-bound equality may still settle the answer. Cycles and negative resources are invalid.

For n jobs, e prerequisite pairs and p positive jobs, masks use O(n^2) bits in the worst case and O((n + e)n) conservative preprocessing bit work. Density sorting takes O(p log(p + 1)) comparisons. The search can explore O(2^p) nodes without a cap. Each expansion scans O(n) jobs and manipulates masks of up to n bits. The depth-first frontier retains O(p) states, each with two masks and numeric totals. A full two-resource integer dynamic-programming array would depend on both numeric limits and would still need a way to represent closure. This method suits small exact instances and larger instances that the bound settles quickly. The node cap bounds expansions, with presolve and cost per expansion varying by instance.

## Verification and operational limits

| Check | Evidence |
| --- | --- |
| Contract and witnesses | `python -B -m pytest -q -p no:cacheprovider` passed 9 tests. Fixed seeds cover 400 walk enumerations, 100 interval subset enumerations, 60 inventory rescans, 150 offset comparisons, 60 mixed-exponent numeric samples and 210 field-round subset enumerations, each with exact and three capped variants. |
| Failure behaviour | Tests cover disconnected negative minutes, missing signed hop cap, zero-length job, late retry conflict, event and query disorder, empty pattern, naive-only overflow, sum overflow, prerequisite cycles and mandatory closure overload. |
| Process integration | A UTF-8 multi-request subprocess verifies one result per input and continuation after an unsupported family. |
| Build and local review | In-memory `compile()` passed for the three Python files. The implementation was reviewed against the public contract and checked locally for obvious secret strings, dynamic execution, bare exception handlers and placeholder code. No third-party packages are imported by the module. |
| Gaps | Independent held-out evaluation, project-specific capacity, peak RSS, cross-interpreter portability, static type checking and dedicated linting were `NOT_ASSESSED` for this submission. |

Five runs per workload using `python -B benchmark.py`. Timings are median elapsed algorithm milliseconds with fixtures constructed in advance and correctness checked after each run. Environment observed on 2026-11-29 was CPython 3.13.7 on Windows 11 build 26200 with Xeon E5-1620 v4. No production timing gate was given.

| Workload | Median ms |
| --- | ---: |
| Prerequisite chain of 50,000 vertices | 178.680 |
| Time routing along 49,999 unit edges | 207.203 |
| Adjusted routing with 13 layers and 8,192 nondominated terminal labels | 41.622 |
| 50,000 overlapping interval jobs | 118.382 |
| 50,000 inventory events and 500 queries | 232.376 |
| 50,000 repeated label characters and a length-20 pattern | 129.402 |
| 60,000 large cancelling sensor readings | 74.098 |
| 800 equal-resource jobs, settled at value 1,200 with zero expansions | 11.777 |
| 50 competing-resource jobs, 300 expansions, incumbent 51 and bound 76 | 11.849 |

The competing-resource fixture has independent optimum 51. Each job consumes three total resource units, both limits sum to 53, and 17 jobs fit. The original solver left a gap. The combined-count bound now certifies 51 after 118 expansions on this fixture. At zero expansions the observed incumbent remains 42 and the upper bound is 51. The timing table records the frozen original; replay the benchmark for the installed version.

Rollback consists of switching the invoking script back to its prior planner module. This module creates no migrations, background jobs or stored state. Keep `planner.py`, `test_planner.py` and `benchmark.py` together to reproduce the checks. Interpret `invalid`, `unreachable`, `infeasible` and `best_known` according to the relevant family before applying a result.


[JSON Lines request and response contracts](CONTRACT.md) · [Depot-return and interactive stream contracts](TRANSFER.md) · [Transfer design decisions](TRANSFER-DECISIONS.md)

For a build/query and allocation comparison on the synthetic workload, run from this directory:

```sh
python -B phase_bench.py --module retained=planner.py --sizes 1000 6000 20000 --warmups 2 --repeats 7 --output phase-results.json
python -B -m unittest -q test_planner test_transfer
```

For the independent 135-case development bank, run `python -B comparator/compare.py planner.py`. Its [single-case mode](comparator/README.md) shows the failing request if a witness or objective is wrong.
