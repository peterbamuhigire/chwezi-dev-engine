"""Compare two ways to find records by a secondary key in a replacement manifest."""
import argparse
from collections import defaultdict
from random import Random
from statistics import median
import json
import platform
from time import perf_counter_ns
import tracemalloc


def scan(rows, shelf):
    return tuple(record for record, location in rows if location == shelf)


def make_index(rows):
    postings = defaultdict(list)
    for record, location in rows:
        postings[location].append(record)
    return {location: tuple(records) for location, records in postings.items()}


def lookup(index, shelf):
    return index.get(shelf, ())


def check():
    old = (("J1", "east"), ("J4", "west"), ("J2", "east"))
    new = (("J2", "west"), ("J3", "east"), ("J0", "east"))
    first, current = make_index(old), make_index(new)
    expected = {"east": ("J3", "J0"), "west": ("J2",), "missing": ()}
    for shelf, records in expected.items():
        assert scan(new, shelf) == lookup(current, shelf) == records
    assert lookup(first, "east") != expected["east"]
    assert make_index([]) == {}
    print("PASS: two revisions, ordered matches, missing shelf, empty manifest, stale-index control")


def measure(rows, keys, indexed):
    start = perf_counter_ns()
    index = make_index(rows) if indexed else None
    ready = perf_counter_ns()
    count = 0
    for key in keys:
        result = lookup(index, key) if indexed else scan(rows, key)
        # Both consumers ask how many matching IDs the lookup returns.
        count += len(result)
    end = perf_counter_ns()
    return {"build_ns": ready-start, "query_ns": end-ready, "total_ns": end-start, "ids": count}


def benchmark():
    random = Random(5471)
    for size in (32, 4096):
        rows = tuple((i, random.randrange(32)) for i in range(size))
        tracemalloc.start()
        index = make_index(rows)
        live, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        for key in range(33):
            assert lookup(index, key) == scan(rows, key)
        for workload, key in (("hot hit", 0), ("miss", 32)):
            for queries in (1, 16, 256):
                keys = [key] * queries
                samples = {"scan": [], "index": []}
                for repetition in range(8):
                    for indexed in ((True, False) if repetition % 2 else (False, True)):
                        row = measure(rows, keys, indexed)
                        if repetition:
                            samples["index" if indexed else "scan"].append(row)
                assert {r["ids"] for group in samples.values() for r in group} == {sum(len(scan(rows,k)) for k in keys)}
                print(json.dumps({"python": platform.python_version(), "rows": size, "queries": queries, "workload": workload,
                    "index_live_bytes": live, "index_peak_bytes": peak, "samples": samples,
                    "median_total_ns": {mode: median(r["total_ns"] for r in runs) for mode,runs in samples.items()}}))


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O to enable correctness checks")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--benchmark", action="store_true")
    args = parser.parse_args()
    check()
    if args.benchmark:
        benchmark()

