"""Reproduce the baseline's bounded synthetic workload timings."""

from __future__ import annotations

import json
import platform
import statistics
import time
import unicodedata
from collections.abc import Callable
from typing import Any

import planner


def time_case(
    name: str, run: Callable[[], planner.Record], validate: Callable[[planner.Record], bool],
) -> dict[str, Any]:
    seconds = []
    for _ in range(5):
        start = time.perf_counter()
        result = run()
        seconds.append(time.perf_counter() - start)
        if not validate(result):
            raise RuntimeError(f"Invalid result for {name}")
    return {"name": name, "median_ms": round(statistics.median(seconds) * 1000, 3), "runs": len(seconds)}


def main() -> None:
    chain = [(i, i + 1) for i in range(49999)]
    path_edges = [(i, i + 1, 1, 0) for i in range(49999)]
    pair_edges = [
        edge for layer in range(13)
        for edge in ((layer, layer + 1, 0, 0), (layer, layer + 1, 1 << layer, -2 << layer))
    ]
    jobs = [(i, i + 2, 1) for i in range(50000)]
    events = [(i, str(i), str(i % 256)) for i in range(50000)]
    queries = list(range(99, 50000, 100))
    same_value_round = dict(
        jobs=[(3, 2, 1)] * 800, requires=[], mandatory=[], capacity=800,
        travel_budget=400, node_limit=0,
    )
    gapped_round = dict(
        jobs=[(3, 2, 1), (3, 1, 2)] * 25, requires=[], mandatory=[],
        capacity=26, travel_budget=27, node_limit=300,
    )
    cases = [
        time_case("graph/50k-chain", lambda: planner.graph(dict(n=50000, edges=chain)),
                  lambda r: r["order"] == list(range(50000))),
        time_case("paths/50k-chain", lambda: planner.paths(dict(
            n=50000, edges=path_edges, source=0, target=49999, time_budget=49999, mode="time",
        )), lambda r: r["objective"] == 49999 and len(r["edge_ids"]) == 49999),
        time_case("paths/13-exponential-frontier", lambda: planner.paths(dict(
            n=14, edges=pair_edges, source=0, target=13, time_budget=8191, mode="adjusted", max_hops=13,
        )), lambda r: r["objective"] == -8191 and r["minutes"] == 8191),
        time_case("jobs/50k-overlapping-pairs", lambda: planner.jobs({"jobs": jobs}),
                  lambda r: r["value"] == 25000 and len(r["selected"]) == 25000),
        time_case("stream/50k-events-500-queries", lambda: planner.stream(dict(
            window=1000, k=10, events=events, queries=queries,
        )), lambda r: len(r["answers"]) == 500 and r["answers"][-1][0] == ("0", 4)),
        time_case("strings/50k-repeated-characters", lambda: planner.strings(dict(
            labels=["a" * 50000], pattern="a" * 20,
        )), lambda r: len(r["matches"][0]) == 49981 and r["matches"][0][-1] == [49980, 49980, 50000]),
        time_case("numeric/60k-cancelling-readings", lambda: planner.numeric({
            "readings": [1e300, 1.0, -1e300] * 20000,
        }), lambda r: r["stable"] == 20000 and r["naive"] == 0.0),
        time_case("composite/800-equal-resource-jobs", lambda: planner.composite(same_value_round),
                  lambda r: r["status"] == "optimal" and r["value"] == 1200 and r["explored"] == 0),
        time_case("composite/50-competing-resource-jobs", lambda: planner.composite(gapped_round),
                  lambda r: r["status"] == "best_known" and r["value"] <= 51 <= r["upper_bound"]
                  and r["explored"] == 300),
    ]
    print(json.dumps({
        "python": platform.python_version(), "platform": platform.platform(),
        "unicode": unicodedata.unidata_version, "cases": cases,
        "composite_bounded_result": planner.composite(gapped_round),
    }, indent=2))


if __name__ == "__main__":
    main()
