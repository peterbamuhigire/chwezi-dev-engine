"""Offline workshop planner. Run with Python 3.13 and UTF-8 JSON Lines."""

from __future__ import annotations

import json
import sys
import unicodedata
from bisect import bisect_right
from collections import deque
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from fractions import Fraction
from heapq import heappop, heappush, nsmallest
from math import isfinite
from typing import Any


Record = dict[str, Any]


class InvalidInput(ValueError):
    """A request violates a declared input condition."""


def graph_state(adjacency: list[set[int]]) -> Record:
    unseen, active, done = 0, 1, 2
    colours = bytearray(len(adjacency))
    positions = [0] * len(adjacency)
    finished: list[int] = []
    for root in range(len(adjacency)):
        if colours[root] != unseen:
            continue
        trail = [root]
        frames = [iter(adjacency[root])]
        colours[root] = active
        while frames:
            neighbour = next(frames[-1], None)
            if neighbour is None:
                frames.pop()
                vertex = trail.pop()
                colours[vertex] = done
                finished.append(vertex)
            elif colours[neighbour] == active:
                return {"status": "cycle", "cycle": trail[positions[neighbour]:] + [neighbour]}
            elif colours[neighbour] == unseen:
                colours[neighbour] = active
                positions[neighbour] = len(trail)
                trail.append(neighbour)
                frames.append(iter(adjacency[neighbour]))
    return {"status": "ordered", "order": finished[::-1]}


def graph(request: Record) -> Record:
    n = request["n"]
    if n < 0:
        raise InvalidInput
    adjacency: list[set[int]] = [set() for _ in range(n)]
    for start, finish in request["edges"]:
        if not (0 <= start < n and 0 <= finish < n):
            raise InvalidInput
        adjacency[start].add(finish)
    initial = graph_state(adjacency)
    if "updates" not in request:
        return initial

    states = [initial]
    for operation, start, finish in request["updates"]:
        if not (0 <= start < n and 0 <= finish < n):
            raise InvalidInput
        if operation == "add":
            adjacency[start].add(finish)
        elif operation == "remove":
            adjacency[start].discard(finish)
        else:
            raise InvalidInput(f"Unsupported graph operation: {operation}")
        states.append(graph_state(adjacency))
    return {"status": "ok", "states": states}


@dataclass(slots=True)
class Walk:
    minutes: int
    objective: int
    edge: int
    previous: Walk | None


def path_response(walk: Walk | None) -> Record:
    if walk is None:
        return {"status": "unreachable"}
    edges = []
    node = walk
    while node.previous is not None:
        edges.append(node.edge)
        node = node.previous
    return {
        "status": "ok", "edge_ids": edges[::-1],
        "objective": walk.objective, "minutes": walk.minutes,
    }


def time_distances(
    adjacency: list[list[tuple[int, int, int]]], start: int, budget: int,
    finish: int | None = None,
) -> tuple[dict[int, int], dict[int, tuple[int, int]]]:
    distances = {start: 0}
    parents: dict[int, tuple[int, int]] = {}
    queue = [(0, start)]
    while queue:
        minutes, vertex = heappop(queue)
        if minutes != distances[vertex]:
            continue
        if vertex == finish:
            break
        for neighbour, travel, edge in adjacency[vertex]:
            candidate = minutes + travel
            if candidate <= budget and candidate < distances.get(neighbour, budget + 1):
                distances[neighbour] = candidate
                parents[neighbour] = vertex, edge
                heappush(queue, (candidate, neighbour))
    return distances, parents


def layered_walk(
    edges: list[tuple[int, int, int, int]], adjacency: list[list[tuple[int, int, int]]],
    lower_minutes: dict[int, int], source: int, target: int, budget: int,
    hops: int, adjusted: bool,
) -> Walk | None:
    if source not in lower_minutes:
        return None
    initial = Walk(0, 0, -1, None)
    frontier = {source: [initial]}
    records = {source: [initial]}
    best = initial if source == target else None

    for _ in range(hops):
        candidates: dict[int, dict[int, Walk]] = {}
        for vertex, walks in frontier.items():
            for neighbour, travel, edge in adjacency[vertex]:
                remaining = lower_minutes.get(neighbour)
                if remaining is None:
                    continue
                cost = travel + edges[edge][3] if adjusted else travel
                for walk in walks:
                    minutes = walk.minutes + travel
                    if minutes + remaining > budget:
                        continue
                    objective = walk.objective + cost
                    by_minutes = candidates.setdefault(neighbour, {})
                    current = by_minutes.get(minutes)
                    if current is None or objective < current.objective:
                        by_minutes[minutes] = Walk(minutes, objective, edge, walk)

        frontier = {}
        for vertex, by_minutes in candidates.items():
            previous = records.get(vertex, [])
            historical = iter(previous)
            earlier = next(historical, None)
            cheapest: int | None = None
            accepted = []
            for minutes, walk in sorted(by_minutes.items()):
                while earlier is not None and earlier.minutes <= minutes:
                    cheapest = earlier.objective if cheapest is None else min(cheapest, earlier.objective)
                    earlier = next(historical, None)
                if cheapest is not None and cheapest <= walk.objective:
                    continue
                cheapest = walk.objective
                accepted.append(walk)
                if vertex == target and (best is None or walk.objective < best.objective):
                    best = walk
            if accepted:
                frontier[vertex] = accepted
                combined = sorted(previous + accepted, key=lambda walk: (walk.minutes, walk.objective))
                minimal: list[Walk] = []
                for walk in combined:
                    if not minimal or walk.objective < minimal[-1].objective:
                        minimal.append(walk)
                records[vertex] = minimal
        if not frontier:
            break
    return best


def paths(request: Record) -> Record:
    n = request["n"]
    source, target = request["source"], request["target"]
    mode, hops = request["mode"], request.get("max_hops")
    budget = request["time_budget"]
    edges = request["edges"]
    if n <= 0 or not (0 <= source < n and 0 <= target < n) or budget < 0:
        raise InvalidInput
    if mode not in {"time", "adjusted"}:
        raise InvalidInput(f"Unsupported travel mode: {mode}")
    if (mode == "adjusted" and hops is None) or (hops is not None and hops < 0):
        raise InvalidInput
    adjacency: list[list[tuple[int, int, int]]] = [[] for _ in range(n)]
    reverse: list[list[tuple[int, int, int]]] = [[] for _ in range(n)]
    for index, (start, finish, travel, _) in enumerate(edges):
        if travel < 0 or not (0 <= start < n and 0 <= finish < n):
            raise InvalidInput
        adjacency[start].append((finish, travel, index))
        reverse[finish].append((start, travel, index))

    if mode == "time" and (hops is None or hops >= n - 1):
        distances, parents = time_distances(adjacency, source, budget, target)
        if target not in distances:
            return {"status": "unreachable"}
        minutes = distances[target]
        edge_ids = []
        vertex = target
        while vertex != source:
            vertex, edge_id = parents[vertex]
            edge_ids.append(edge_id)
        return {"status": "ok", "edge_ids": edge_ids[::-1], "objective": minutes, "minutes": minutes}

    assert hops is not None
    lower_minutes, _ = time_distances(reverse, target, budget)
    return path_response(
        layered_walk(edges, adjacency, lower_minutes, source, target, budget, hops, mode == "adjusted")
    )


def jobs(request: Record) -> Record:
    entries = request["jobs"]
    if any(start >= end for start, end, _ in entries):
        raise InvalidInput
    ordered = sorted(range(len(entries)), key=lambda index: entries[index][1])
    ends = [entries[index][1] for index in ordered]
    best = [0]
    predecessors = []
    taken = []
    for position, index in enumerate(ordered):
        start, _, value = entries[index]
        previous = bisect_right(ends, start, hi=position)
        predecessors.append(previous)
        include = value + best[previous]
        taken.append(include > best[-1])
        best.append(max(include, best[-1]))

    selected = []
    count = len(ordered)
    while count:
        if taken[count - 1]:
            selected.append(ordered[count - 1])
            count = predecessors[count - 1]
        else:
            count -= 1
    return {"status": "ok", "selected": selected[::-1], "value": best[-1]}


def logical_events(events: Iterable[tuple[int, str, str]]) -> Iterator[tuple[int, str]]:
    seen: dict[str, tuple[int, str]] = {}
    previous = -1
    for minute, event_id, sku in events:
        if minute < 0 or minute < previous:
            raise InvalidInput
        previous = minute
        original = seen.get(event_id)
        if original is not None:
            if original != (minute, sku):
                raise InvalidInput
            continue
        seen[event_id] = minute, sku
        yield minute, sku


def inventory_answers(
    events: Iterable[tuple[int, str, str]], queries: Iterable[int], window: int, k: int,
) -> list[list[tuple[str, int]]]:
    if window <= 0 or k < 0:
        raise InvalidInput
    source = logical_events(events)
    upcoming = next(source, None)
    active: deque[tuple[int, str]] = deque()
    counts: dict[str, int] = {}
    answers = []
    previous = -1
    for minute in queries:
        if minute < 0 or minute < previous:
            raise InvalidInput
        previous = minute
        cutoff = minute - window
        while active and active[0][0] <= cutoff:
            _, sku = active.popleft()
            counts[sku] -= 1
            if counts[sku] == 0:
                del counts[sku]
        while upcoming is not None and upcoming[0] <= minute:
            event_minute, sku = upcoming
            if event_minute > cutoff:
                active.append(upcoming)
                counts[sku] = counts.get(sku, 0) + 1
            upcoming = next(source, None)
        answers.append(nsmallest(k, counts.items(), key=lambda pair: (-pair[1], pair[0])))

    # Validate events beyond the final query, including conflicts with expired IDs.
    for _ in source:
        pass
    return answers


def stream(request: Record) -> Record:
    return {
        "status": "ok",
        "answers": inventory_answers(request["events"], request["queries"], request["window"], request["k"]),
    }


def transformed_spans(text: str) -> Iterator[tuple[str, int, int]]:
    start = 0
    for end in range(1, len(text) + 1):
        if end == len(text) or not unicodedata.category(text[end]).startswith("M"):
            normal = unicodedata.normalize("NFKC", text[start:end])
            yield unicodedata.normalize("NFKC", normal.casefold()), start, end
            start = end


def prefix_lengths(pattern: str) -> list[int]:
    prefixes = [0] * len(pattern)
    matched = 0
    for index in range(1, len(pattern)):
        while matched and pattern[index] != pattern[matched]:
            matched = prefixes[matched - 1]
        if pattern[index] == pattern[matched]:
            matched += 1
        prefixes[index] = matched
    return prefixes


def label_matches(label: str, pattern: str, prefixes: list[int]) -> list[list[int]]:
    matched = 0
    transformed_index = 0
    starts: deque[int] = deque(maxlen=len(pattern))
    matches = []
    for span, start, end in transformed_spans(label):
        for code_point in span:
            starts.append(start)
            while matched and code_point != pattern[matched]:
                matched = prefixes[matched - 1]
            if code_point == pattern[matched]:
                matched += 1
            if matched == len(pattern):
                matches.append([transformed_index - len(pattern) + 1, starts[0], end])
                matched = prefixes[matched - 1]
            transformed_index += 1
    return matches


def strings(request: Record) -> Record:
    pattern = "".join(span for span, _, _ in transformed_spans(request["pattern"]))
    if not pattern:
        raise InvalidInput
    prefixes = prefix_lengths(pattern)
    return {
        "status": "ok",
        "matches": [label_matches(label, pattern, prefixes) for label in request["labels"]],
    }


def numeric(request: Record) -> Record:
    units = 0
    naive = 0.0
    for reading in request["readings"]:
        number = float(reading)
        if not isfinite(number):
            raise InvalidInput
        naive += number
        numerator, denominator = number.as_integer_ratio()
        units += numerator << (1075 - denominator.bit_length())
    reported_naive = naive if isfinite(naive) else None
    try:
        stable = float(Fraction(units, 1 << 1074))
    except OverflowError:
        return {"status": "overflow", "naive": reported_naive}
    return {"status": "ok", "naive": reported_naive, "stable": stable}


def indices(mask: int) -> Iterator[int]:
    while mask:
        bit = mask & -mask
        yield bit.bit_length() - 1
        mask ^= bit


def fractional_gain(
    ordered: list[int], entries: list[tuple[int, int, int]], available: int,
    remaining: int, resource: int,
) -> int:
    gain = 0
    for job in ordered:
        if not (available >> job) & 1:
            continue
        value = entries[job][0]
        cost = entries[job][resource]
        if cost > remaining:
            return gain + value * remaining // cost
        gain += value
        remaining -= cost
    return gain


@dataclass(frozen=True, slots=True)
class RoundState:
    selected: int
    available: int
    capacity: int
    travel: int
    value: int


def with_job(
    state: RoundState, job: int, ancestors: list[int], entries: list[tuple[int, int, int]],
) -> RoundState | None:
    missing = ancestors[job] & ~state.selected
    value, capacity, travel = state.value, state.capacity, state.travel
    for addition in indices(missing):
        reward, load, charge = entries[addition]
        value += reward
        capacity -= load
        travel -= charge
        if capacity < 0 or travel < 0:
            return None
    return RoundState(state.selected | missing, state.available & ~missing, capacity, travel, value)


def round_bound(
    state: RoundState, entries: list[tuple[int, int, int]], density_orders: list[list[int]],
) -> int:
    eligible = 0
    for job in indices(state.available):
        _, load, travel = entries[job]
        if load <= state.capacity and travel <= state.travel:
            eligible |= 1 << job
    return state.value + min(
        fractional_gain(density_orders[0], entries, eligible, state.capacity, 1),
        fractional_gain(density_orders[1], entries, eligible, state.travel, 2),
    )


def composite(request: Record) -> Record:
    entries = request["jobs"]
    n = len(entries)
    capacity, travel_budget = request["capacity"], request["travel_budget"]
    node_limit = request.get("node_limit")
    if capacity < 0 or travel_budget < 0 or (node_limit is not None and node_limit < 0):
        raise InvalidInput
    if any(load < 0 or travel < 0 for _, load, travel in entries):
        raise InvalidInput

    requires: list[set[int]] = [set() for _ in entries]
    for job, prerequisite in request["requires"]:
        if not (0 <= job < n and 0 <= prerequisite < n):
            raise InvalidInput
        requires[job].add(prerequisite)
    ordering = graph_state(requires)
    if ordering["status"] == "cycle":
        raise InvalidInput

    ancestors = [1 << job for job in range(n)]
    descendants = ancestors.copy()
    for job in reversed(ordering["order"]):
        for prerequisite in requires[job]:
            ancestors[job] |= ancestors[prerequisite]
    for job in ordering["order"]:
        for prerequisite in requires[job]:
            descendants[prerequisite] |= descendants[job]

    forced = 0
    for job in request["mandatory"]:
        if not 0 <= job < n:
            raise InvalidInput
        forced |= ancestors[job]
    forced_value = 0
    for job in indices(forced):
        value, load, travel = entries[job]
        forced_value += value
        capacity -= load
        travel_budget -= travel
    explored = 0
    if capacity < 0 or travel_budget < 0:
        result: Record = {"status": "infeasible"}
        if node_limit is not None:
            result["explored"] = explored
        return result

    positive = [
        job for job, (value, _, _) in enumerate(entries)
        if value > 0 and not (forced >> job) & 1
    ]
    available = sum(1 << job for job in positive)
    root = RoundState(forced, available, capacity, travel_budget, forced_value)

    def density(job: int, resource: int) -> tuple[bool, Fraction]:
        value, load, travel = entries[job]
        cost = (load, travel)[resource - 1]
        return cost == 0, Fraction(value, cost or 1)

    density_orders = [
        sorted(positive, key=lambda job: density(job, 1), reverse=True),
        sorted(positive, key=lambda job: density(job, 2), reverse=True),
    ]
    # Use the resource whose fractional relaxation leaves the lower upper bound.
    load_bound = fractional_gain(density_orders[0], entries, available, capacity, 1)
    travel_bound = fractional_gain(density_orders[1], entries, available, travel_budget, 2)
    branch_order = density_orders[0] if load_bound <= travel_bound else density_orders[1]

    incumbent = root
    for job in branch_order:
        if (incumbent.available >> job) & 1:
            candidate = with_job(incumbent, job, ancestors, entries)
            if candidate is not None and candidate.value > incumbent.value:
                incumbent = candidate

    root_bound = round_bound(root, entries, density_orders)
    if root_bound > incumbent.value and positive:
        # Summing the two integer resource inequalities also bounds the number
        # of positive jobs that fit. Forced jobs have already been charged.
        minimum_charge = min(entries[j][1] + entries[j][2] for j in positive)
        if minimum_charge > 0:
            count_limit = (capacity + travel_budget) // minimum_charge
            max_reward = max(entries[j][0] for j in positive)
            root_bound = min(root_bound, forced_value + count_limit * max_reward)
    stack = [root] if root_bound > incumbent.value else []
    while stack and (node_limit is None or explored < node_limit):
        state = stack.pop()
        explored += 1
        if state.value > incumbent.value:
            incumbent = state
        if incumbent.value == root_bound:
            stack.clear()
            break
        if round_bound(state, entries, density_orders) <= incumbent.value:
            continue
        job = next(job for job in branch_order if (state.available >> job) & 1)
        # Any extension excluding this job must also exclude its descendants.
        stack.append(RoundState(
            state.selected, state.available & ~descendants[job],
            state.capacity, state.travel, state.value,
        ))
        include = with_job(state, job, ancestors, entries)
        if include is not None:
            stack.append(include)

    result = {
        "status": "best_known" if stack else "optimal",
        "selected": list(indices(incumbent.selected)),
        "value": incumbent.value,
        "upper_bound": root_bound if stack else incumbent.value,
    }
    if node_limit is not None:
        result["explored"] = explored
    return result


def dispatch(request: Record) -> Record:
    handlers = {
        "graph": graph, "paths": paths, "jobs": jobs, "stream": stream,
        "strings": strings, "numeric": numeric, "composite": composite,
    }
    handler = handlers.get(request["family"])
    if handler is None:
        raise InvalidInput(f"Unsupported family: {request['family']}")
    return handler(request["input"])


def discard_constant(token: str) -> None:
    raise InvalidInput(f"Unsupported JSON numeric literal: {token}")


def main() -> None:
    # The offline protocol permits integers wider than Python's default JSON digit cap.
    sys.set_int_max_str_digits(0)
    for line in sys.stdin.buffer:
        try:
            result = dispatch(json.loads(line.decode("utf-8"), parse_constant=discard_constant))
        except (ValueError, TypeError, KeyError, OverflowError) as error:
            if str(error):
                print(error, file=sys.stderr)
            result = {"status": "invalid"}
        encoded = json.dumps(result, ensure_ascii=True, allow_nan=False, separators=(",", ":"))
        sys.stdout.buffer.write(encoded.encode("utf-8") + b"\n")
        sys.stdout.buffer.flush()


if __name__ == "__main__":
    main()
