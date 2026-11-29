"""Flatten a nested parts graph while preserving definitions and references."""

import argparse
import json
from copy import deepcopy
from pathlib import Path
from statistics import median
from time import perf_counter

FIXTURE = Path(__file__).parent / "fixtures" / "parts-v1.json"


def _identity(value: object) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError("expected nonempty part ID")
    return value


def flatten(nested: dict) -> dict:
    nodes = {}
    roots = []
    pending = [(roots, iter(nested["roots"]))]
    while pending:
        siblings, occurrences = pending[-1]
        try:
            occurrence = next(occurrences)
        except StopIteration:
            pending.pop()
            continue
        if not isinstance(occurrence, dict):
            raise ValueError("every catalogue occurrence must be an object")
        if occurrence.keys() == {"ref"}:
            siblings.append({"ref": _identity(occurrence["ref"])})
        else:
            part = _identity(occurrence["id"])
            if part in nodes:
                raise ValueError(f"multiple definitions for part {part!r}; use a reference")
            siblings.append({"id": part})
            children = []
            nodes[part] = {"fields": deepcopy(occurrence["fields"]), "children": children}
            pending.append((children, iter(occurrence["children"])))
    links = [
        {"parent": _identity(link["parent"]), "child": _identity(link["child"])}
        for link in nested["links"]
    ]
    return {"roots": roots, "nodes": nodes, "links": links}


def restore(flat: dict) -> dict:
    roots = []
    defined = set()
    pending = [(roots, iter(flat["roots"]))]
    nodes = flat["nodes"]
    while pending:
        siblings, occurrences = pending[-1]
        try:
            occurrence = next(occurrences)
        except StopIteration:
            pending.pop()
            continue
        if not isinstance(occurrence, dict):
            raise ValueError("every catalogue occurrence must be an object")
        if occurrence.keys() == {"ref"}:
            siblings.append({"ref": _identity(occurrence["ref"])})
        else:
            part = _identity(occurrence["id"])
            if part in defined or part not in nodes:
                raise ValueError(f"invalid definition occurrence for part {part!r}")
            defined.add(part)
            record = nodes[part]
            children = []
            siblings.append({"id": part, "fields": deepcopy(record["fields"]), "children": children})
            pending.append((children, iter(record["children"])))
    if defined != nodes.keys():
        raise ValueError("flat nodes without definition occurrences")
    return {"roots": roots, "links": deepcopy(flat["links"])}


def inspect(flat: dict) -> dict:
    nodes = flat["nodes"]
    adjacent: dict[str, list] = {part: [] for part in nodes}
    missing = set()
    for link in flat["links"]:
        if link["parent"] not in nodes:
            missing.add(("parent", link["parent"], link["child"]))
        else:
            adjacent[link["parent"]].append(link["child"])
        if link["child"] not in nodes:
            missing.add(("child", link["parent"], link["child"]))
    for part, node in nodes.items():
        for child in node["children"]:
            target = child.get("ref", child.get("id"))
            adjacent[part].append(target)
            if target not in nodes:
                missing.add(("child", part, target))

    active = set()
    seen = set()
    cycle_edges = set()
    for root in flat["roots"]:
        start = root.get("ref", root.get("id"))
        if start not in nodes:
            missing.add(("root", None, start))
            continue
        if start in seen:
            continue
        active.add(start)
        pending = [(start, iter(adjacent[start]))]
        while pending:
            part, children = pending[-1]
            target = next(children, None)
            if target is None:
                pending.pop()
                active.remove(part)
                seen.add(part)
            elif target in active:
                cycle_edges.add((part, target))
            elif target in nodes and target not in seen:
                active.add(target)
                pending.append((target, iter(adjacent[target])))
    return {
        "reachable": sorted(seen),
        "cycle_closing_edges": sorted(cycle_edges),
        "missing_endpoints": sorted(missing),
    }


def node(part: str, fields: dict, children: list) -> dict:
    return {"id": part, "fields": fields, "children": children}


def benchmark() -> dict:
    samples = {}
    for count in (2000, 8000):
        # One high-degree hub, n spokes and a hot component referenced by every spoke.
        spokes = [node(f"workbench-{i}", {"bay": i}, [{"ref": "adapter"}]) for i in range(count)]
        roots = [node("stock", {}, spokes + [node("adapter", {}, [{"ref": "stock"}])])]
        fixture = {"roots": roots, "links": []}
        durations = []
        for _ in range(7):
            started = perf_counter()
            result = flatten(fixture)
            roundtrip = restore(result)
            diagnostics = inspect(result)
            durations.append((perf_counter() - started) * 1000)
            if roundtrip != fixture or len(diagnostics["reachable"]) != count + 2:
                raise AssertionError("skewed transformation disagrees with the fixture")
        samples[count] = {
            "runs_ms": [round(value, 3) for value in durations],
            "median_ms": round(median(durations), 3),
            "nearest_rank_p95_ms": round(max(durations), 3),
        }
    return samples


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixture", type=Path, default=FIXTURE)
    parser.add_argument("--benchmark", action="store_true")
    args = parser.parse_args()
    if args.benchmark:
        print(json.dumps(benchmark(), indent=2))
    else:
        original = json.loads(args.fixture.read_text(encoding="utf-8"))
        flat = flatten(original)
        print(json.dumps(dict(roundtrip=restore(flat) == original, **inspect(flat)), indent=2))
