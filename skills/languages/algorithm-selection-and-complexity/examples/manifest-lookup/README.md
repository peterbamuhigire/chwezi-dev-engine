# Look up the records on a shelf

A returns desk receives an ordered manifest. Staff need the record IDs on a particular shelf in manifest order. Record ID is the primary key. Several records can share a shelf. A replacement manifest can remove a record, move one to a different shelf or reuse the same shelf name.

Run `python -B manifest_lookup.py` here to check the expected IDs after replacement. The deliberately stale index returns the wrong IDs on the second manifest. Run `python -B manifest_lookup.py --benchmark` for a separate comparison. Both commands use the Python standard library.

A scan visits each row and emits its ID if its shelf matches. After each row the result is exactly the matching prefix in input order. To prepare for repeated lookups, group the IDs from that same iteration by shelf and freeze each group as a tuple. After each insert the list for each shelf equals the ordered matching prefix. Replacing the manifest invalidates every group. A caller that already has an ID-keyed dictionary can query that key directly when looking up a single record by ID.

For a manifest of N rows, the scan takes O(N) time per request and O(K) space to return K matches. Building the groups takes expected O(N) time and O(N) extra space under ordinary hashing. Looking up a shelf and taking the length of its existing tuple costs expected O(1). Sending all K IDs also costs at least O(K). The script measures a consumer asking for a count on the returned tuple. A network response that serialises every ID needs its own measurement.

Each JSON line gives one manifest size, query count and fixed workload (repeated hot hit or repeated miss). Within a workload, changing the query count preserves the key distribution. The ordering fixture deliberately puts J3 before J0 on the same shelf. On the same input it verifies every shelf, including the missing shelf, and checks the totals consumed during timing. One warm-up precedes seven measured runs with alternating order. Times are nanoseconds. The index allocation peak is measured separately with tracemalloc and excludes the loaded rows. Compare the complete build and lookup time per revision. If build costs B nanoseconds and scan and indexed queries cost S and I on the same distribution, indexing pays off when Q × (S − I) exceeds B. Refresh frequency changes Q. For a single first-record lookup by primary key this secondary-key experiment does not apply.

The comparison starts after the manifest has been loaded into memory. Check the real import, required ordering, concurrent replacement, transport and consumer before changing a service. Keep the scan available to verify a new index and to restore simpler behaviour if the workload changes.

