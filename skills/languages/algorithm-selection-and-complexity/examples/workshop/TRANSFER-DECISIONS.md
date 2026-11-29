# Transfer implementation decision

The route state is `(current vertex, required-visit set)`. Nonnegative edge
times allow a bounded A* search on that product. Shortest distance back to
the depot is consistent by the edge triangle inequality, and a valid lower
bound even when more visits are required. Dropping states whose accumulated
cost plus that bound exceeds the budget cannot drop a feasible solution.
The first current goal is optimal. Strict improvements record predecessor
edge IDs, so a zero-cost cycle does not cause predecessor churn. Budget and
all path arithmetic use Python integers. The state graph is finite. Worst
case it has N × 2^R states and M × 2^R transitions with R distinct required
non-depot vertices. Heap entries can grow with successful relaxations. No
scale bound or production timing guarantee was supplied.

The stream tracks the closed-most-recent query minute and nondecreasing
action watermark separately. A deque expires at the lower exclusive
boundary. Rank keys sort by descending count then exact code-point SKU.
Validate an identity conflict before advancing or expiring. A reset occurs
only after valid open. Distinct ever-seen IDs take O(U) records until close
even when every item has expired. The deque and count map use O(W + A)
records for W current-window events and A active SKUs. Per-event updates
and expiration are amortized O(1) under normal hash operation. Ranking
takes O(A log(1 + min(A,k))) comparisons for positive k. String bytes,
reply allocation and Python overhead are additional. Exact detection with
bounded total state would need a bounded ID domain or external exact store.

Run `python -B -m unittest -v test_transfer` in this directory. The suite
holds the pipe open, writes only after reading each reply and independently
checks 160 seeded product-state instances. It includes large integer costs,
expiry boundaries, late retries, invalid-state atomicity, re-open and
non-ASCII tie order. The clarification rules address common task vocabulary,
and cannot guarantee relevance for unrestricted natural-language briefs.
