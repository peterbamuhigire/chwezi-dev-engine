"""Time and trace workshop planner phases on public synthetic fixtures."""

from __future__ import annotations

import argparse
import gc
import hashlib
import importlib.util
import json
import os
import platform
import statistics
import sys
import time
import tracemalloc
import unicodedata
from collections.abc import Callable, Iterator
from pathlib import Path
from types import ModuleType
from typing import Any


def load_module(specification: str, index: int) -> tuple[str, Path, ModuleType]:
    label, separator, raw_path = specification.partition("=")
    if not separator or not label or not raw_path:
        raise ValueError("Use --module LABEL=PATH")
    path = Path(raw_path).resolve()
    spec = importlib.util.spec_from_file_location(f"planner_bench_candidate_{index}", path)
    if spec is None or spec.loader is None:
        raise ValueError(f"Cannot import module at {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return label, path, module


def check(condition: bool, description: str) -> None:
    if not condition:
        raise RuntimeError(f"Result failed validation: {description}")


def measure(
    operation: Callable[[], Any], validate: Callable[[Any], None], warmups: int, repeats: int,
) -> dict[str, Any]:
    for _ in range(warmups):
        validate(operation())
    samples = []
    for _ in range(repeats):
        gc.collect()
        start = time.perf_counter_ns()
        result = operation()
        samples.append((time.perf_counter_ns() - start) / 1_000_000)
        validate(result)
        del result
    gc.collect()
    tracemalloc.start()
    try:
        result = operation()
        retained, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    validate(result)
    median = statistics.median(samples)
    return {
        "median_ms": round(median, 6),
        "median_absolute_deviation_ms": round(statistics.median(abs(x - median) for x in samples), 6),
        "minimum_ms": round(min(samples), 6), "maximum_ms": round(max(samples), 6),
        "samples_ms": [round(x, 6) for x in samples],
        "traced_peak_bytes": peak, "traced_retained_bytes": retained,
    }


def normal_spans(text: str) -> Iterator[tuple[str, int, int]]:
    boundaries = [
        index for index, char in enumerate(text)
        if index == 0 or unicodedata.category(char)[0] != "M"
    ]
    for start, end in zip(boundaries, boundaries[1:] + [len(text)]):
        yield unicodedata.normalize("NFKC", unicodedata.normalize("NFKC", text[start:end]).casefold()), start, end


def normalize_pattern(text: str) -> str:
    return "".join(transformed for transformed, _, _ in normal_spans(text))


def label_result(labels: list[str], pattern: str, use_find: bool) -> dict[str, Any]:
    matches = []
    for label in labels:
        pieces = []
        offsets = []
        for transform, start, end in normal_spans(label):
            pieces.append(transform)
            offsets.extend([(start, end)] * len(transform))
        text = "".join(pieces)
        width = len(pattern)
        hits = []
        if use_find:
            position = text.find(pattern)
            while position != -1:
                hits.append([position, offsets[position][0], offsets[position + width - 1][1]])
                position = text.find(pattern, position + 1)
        else:
            for position in range(len(text) - width + 1):
                if text.startswith(pattern, position):
                    hits.append([position, offsets[position][0], offsets[position + width - 1][1]])
        matches.append(hits)
    return {"status": "ok", "matches": matches}


def label_fixtures(size: int) -> Iterator[tuple[str, list[str], str]]:
    yield "ascii_sparse_hits", ["ab" * (size // 2) + "seam", "x" * size], "seam"
    yield "ascii_dense_overlap", ["a" * size, "a" * size], "a" * 32
    yield "multilingual_expansion", [
        "Ée\u0301ßＡ𐐀" * (size // 6), "中\u0301Ssßé" * (size // 6),
    ], "Ss"


def graph_fixtures(size: int) -> Iterator[tuple[str, list[tuple[int, int]], bool]]:
    chain = [(i, i + 1) for i in range(size - 1)]
    yield "chain_dag", chain, False
    yield "layered_dag", [(i, i + step) for step in (1, 3, 7) for i in range(size - step)], False
    yield "late_cycle", chain + [(size - 1, size - 2)], True


def graph_adjacency(size: int, edges: list[tuple[int, int]]) -> list[set[int]]:
    adjacency: list[set[int]] = [set() for _ in range(size)]
    for start, end in edges:
        adjacency[start].add(end)
    return adjacency


def graph_validity(result: dict[str, Any], size: int, edges: set[tuple[int, int]], cycle: bool) -> None:
    if cycle:
        check(result["status"] == "cycle", "cycle status")
        witness = result["cycle"]
        check(len(witness) >= 2 and witness[0] == witness[-1], "closed cycle")
        check(len(set(witness[:-1])) == len(witness) - 1, "simple cycle")
        check(set(zip(witness, witness[1:])) <= edges, "cycle edges")
        return
    check(result["status"] == "ordered", "acyclic status")
    order = result["order"]
    check(set(order) == set(range(size)) and len(order) == size, "order permutation")
    position = {vertex: index for index, vertex in enumerate(order)}
    check(all(position[u] < position[v] for u, v in edges), "order precedence")


def dispatch(module: ModuleType, family: str, request: dict[str, Any]) -> Any:
    function = getattr(module, family, None)
    if callable(function):
        return function(request)
    return module.dispatch({"family": family, "input": request})


def trials(args: argparse.Namespace, candidates: list[tuple[str, Path, ModuleType]]) -> list[dict[str, Any]]:
    results = []

    def record(
        name: str, family: str, shape: str, size: int, phase: str,
        operation: Callable[[], Any], validation: Callable[[Any], None],
    ) -> None:
        results.append({
            "method": name, "family": family, "fixture": shape, "nominal_scale": size,
            "phase": phase, **measure(operation, validation, args.warmups, args.repeats),
        })

    for size in args.sizes:
        for shape, labels, raw_pattern in label_fixtures(size):
            pattern = normalize_pattern(raw_pattern)
            expected = label_result(labels, pattern, use_find=False)
            request = {"labels": labels, "pattern": raw_pattern}

            def result_check(result: Any) -> None:
                check(result == expected, f"{shape} result")

            def normalized_check(result: Any) -> None:
                check(result == pattern, f"{shape} normalised pattern")

            record("builtin_find", "strings", shape, size, "build_pattern",
                   lambda: normalize_pattern(raw_pattern), normalized_check)
            record("builtin_find", "strings", shape, size, "query_labels",
                   lambda: label_result(labels, pattern, use_find=True), result_check)
            record("builtin_find", "strings", shape, size, "end_to_end",
                   lambda: label_result(labels, normalize_pattern(raw_pattern), use_find=True), result_check)

            for name, _, module in candidates:
                record(name, "strings", shape, size, "end_to_end",
                       lambda: dispatch(module, "strings", request), result_check)
                helpers = ("transformed_spans", "prefix_lengths", "label_matches")
                if all(callable(getattr(module, helper, None)) for helper in helpers):
                    def prepare_pattern() -> tuple[str, list[int]]:
                        text = "".join(part for part, _, _ in module.transformed_spans(raw_pattern))
                        return text, module.prefix_lengths(text)

                    prepared = prepare_pattern()

                    def prepared_check(result: Any) -> None:
                        text, prefixes = result
                        normalized_check(text)
                        for i, length in enumerate(prefixes):
                            prefix = text[: i + 1]
                            expected_border = max(
                                j for j in range(len(prefix)) if prefix.startswith(prefix[len(prefix) - j:])
                            )
                            check(length == expected_border, "KMP border")
                        check(len(prefixes) == len(text), "prefix table length")

                    record(name, "strings", shape, size, "build_pattern", prepare_pattern, prepared_check)
                    record(name, "strings", shape, size, "query_labels", lambda: {
                        "status": "ok", "matches": [module.label_matches(label, *prepared) for label in labels],
                    }, result_check)

        for shape, edges, cyclic in graph_fixtures(size):
            request = {"n": size, "edges": edges}
            expected_edges = set(edges)
            built = graph_adjacency(size, edges)

            def adjacency_check(adjacency: list[set[int]]) -> None:
                check(len(adjacency) == size, "adjacency length")
                check({(u, v) for u, row in enumerate(adjacency) for v in row} == expected_edges, "adjacency edges")

            def result_check(result: Any) -> None:
                graph_validity(result, size, expected_edges, cyclic)

            record("adjacency_list", "graph", shape, size, "build_adjacency",
                   lambda: graph_adjacency(size, edges), adjacency_check)
            for name, _, module in candidates:
                record(name, "graph", shape, size, "end_to_end",
                       lambda: dispatch(module, "graph", request), result_check)
                if callable(getattr(module, "graph_state", None)):
                    record(name, "graph", shape, size, "query_witness",
                           lambda: module.graph_state(built), result_check)
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--module", action="append", required=True, help="Repeat LABEL=PATH for multiple candidates")
    parser.add_argument("--sizes", nargs="+", type=int, default=[1000, 6000, 20000])
    parser.add_argument("--warmups", type=int, default=2)
    parser.add_argument("--repeats", type=int, default=7)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.warmups < 0 or args.repeats <= 0 or min(args.sizes) < 32:
        parser.error("Need nonnegative warmups, positive repeats and sizes >= 32")
    candidates = [load_module(module, i) for i, module in enumerate(args.module)]
    labels = [item[0] for item in candidates]
    if len(set(labels) | {"builtin_find", "adjacency_list"}) != len(labels) + 2:
        parser.error("Give each candidate a distinct name; builtin_find and adjacency_list are reserved")
    result = {
        "work_id": "2026-11-29-workshop-public-phase-benchmark-v1",
        "environment": {
            "processor": platform.processor(), "logical_cpus": os.cpu_count(),
            "python": platform.python_version(), "implementation": platform.python_implementation(),
            "platform": platform.platform(), "unicode": unicodedata.unidata_version,
        },
        "config": {"sizes": args.sizes, "warmups": args.warmups, "repeats": args.repeats},
        "candidates": [{
            "name": name, "filename": path.name, "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "graph_query_adapter": callable(getattr(module, "graph_state", None)),
            "strings_query_adapter": all(callable(getattr(module, helper, None)) for helper in (
                "transformed_spans", "prefix_lengths", "label_matches",
            )),
        } for name, path, module in candidates],
        "cases": trials(args, candidates),
    }
    content = json.dumps(result, indent=2, allow_nan=False) + "\n"
    if args.output:
        args.output.write_text(content, encoding="utf-8")
    else:
        print(content, end="")


if __name__ == "__main__":
    main()
