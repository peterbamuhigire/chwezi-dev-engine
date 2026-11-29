"""Repeat the skewed replay and parts benchmarks on a local Python runtime."""

import json
import tempfile
import tracemalloc
from pathlib import Path
from statistics import median
from time import perf_counter

import catalogue
from ingest import materialize


def replay_measurements() -> dict:
    source = Path(__file__).parent / "fixtures" / "ingest-a.jsonl"
    original = json.loads(source.read_bytes().splitlines()[0])
    measurements = {}
    with tempfile.TemporaryDirectory() as directory:
        for size in (2000, 8000):
            # Ninety percent of rows repeat the hot ticket, the others have distinct IDs.
            path = Path(directory) / "delivery.jsonl"
            rows = (
                dict(original, ticket_id=f"R-{index}") if index % 10 == 0 else original
                for index in range(size)
            )
            path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
            durations = []
            for _ in range(7):
                started = perf_counter()
                result = materialize([path, path], "2026-01-10T00:00:00Z")
                durations.append((perf_counter() - started) * 1000)
                counts = result["counts"]
                assert counts["input"] == size
                assert counts["accepted"] == len(result["tickets"]) == size // 10 + 1
                assert counts["duplicate"] == size - size // 10 - 1
            tracemalloc.start()
            try:
                materialize([path, path], "2026-01-10T00:00:00Z")
                _, peak = tracemalloc.get_traced_memory()
            finally:
                tracemalloc.stop()
            measurements[size] = {
                "runs_ms": [round(value, 3) for value in durations],
                "median_ms": round(median(durations), 3),
                "nearest_rank_p95_ms": round(max(durations), 3),
                "peak_python_allocated_bytes": peak,
            }
    return measurements


if __name__ == "__main__":
    print(json.dumps({"replay": replay_measurements(), "catalogue": catalogue.benchmark()}, indent=2))
