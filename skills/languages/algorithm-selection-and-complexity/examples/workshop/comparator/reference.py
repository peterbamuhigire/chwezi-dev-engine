"""Independent reference checks for the workshop's seven core families."""
from fractions import Fraction
from itertools import combinations, permutations
from math import inf, isfinite, ulp
from unicodedata import category, normalize


class Rejected(AssertionError):
    """The candidate response failed a contract check."""


def require(condition, message):
    if not condition:
        raise Rejected(message)


def integer(value):
    return type(value) is int


def number(value):
    return integer(value) or type(value) is float and isfinite(value)


def status(result, expected):
    require(isinstance(result, dict), "expected a JSON object")
    require(result.get("status") == expected, f"expected status {expected!r}")


def indices(values, n):
    require(isinstance(values, list), "expected an index array")
    require(all(integer(index) and 0 <= index < n for index in values),
            "bad index")


def orders(n, edges):
    """Only used for tiny graphs."""
    for order in permutations(range(n)):
        position = {v: i for i, v in enumerate(order)}
        if all(position[u] < position[v] for u, v in edges):
            return True
    return False


def graph(data, result, expected=None):
    n, edges = data["n"], {tuple(e) for e in data["edges"]}
    if "updates" in data:
        status(result, "ok")
        states = result["states"]
        require(len(states) == len(data["updates"]) + 1, "wrong number of states")
    else:
        states = [result]
    for offset, state in enumerate(states):
        if offset:
            operation, u, v = data["updates"][offset - 1]
            if operation == "add":
                edges.add((u, v))
            else:
                edges.discard((u, v))
        acyclic = expected[offset] if expected is not None else orders(n, edges)
        if acyclic:
            status(state, "ordered")
            order = state["order"]
            indices(order, n)
            require(len(order) == n and len(set(order)) == n, "not a permutation")
            position = {v: i for i, v in enumerate(order)}
            require(all(position[u] < position[v] for u, v in edges),
                    "a precedence edge is violated")
        else:
            status(state, "cycle")
            cycle = state["cycle"]
            indices(cycle, n)
            require(len(cycle) >= 2 and cycle[0] == cycle[-1], "cycle is not closed")
            require(len(set(cycle[:-1])) == len(cycle) - 1, "cycle repeats vertices")
            require(all(edge in edges for edge in zip(cycle, cycle[1:])),
                    "cycle uses an absent edge")


def path_optimum(data):
    adjusted = data["mode"] == "adjusted"
    horizon = data.get("max_hops", data["n"] - 1)
    pending = [(data["source"], 0, 0, 0)]
    best = None
    while pending:
        vertex, minutes, objective, hops = pending.pop()
        if vertex == data["target"] and (best is None or objective < best):
            best = objective
        if hops < horizon:
            for u, v, length, adjustment in data["edges"]:
                if u == vertex and minutes + length <= data["time_budget"]:
                    delta = length + (adjustment if adjusted else 0)
                    pending.append((v, minutes + length, objective + delta, hops + 1))
    return best


def paths(data, result, expected=None):
    if (any(edge[2] < 0 for edge in data["edges"])
            or data["mode"] == "adjusted" and "max_hops" not in data):
        status(result, "invalid")
        return
    optimum = path_optimum(data) if expected is None else expected
    if optimum is None:
        status(result, "unreachable")
        return
    status(result, "ok")
    edges, edge_ids = data["edges"], result["edge_ids"]
    indices(edge_ids, len(edges))
    require("max_hops" not in data or len(edge_ids) <= data["max_hops"],
            "too many edges")
    vertex = data["source"]
    time = objective = 0
    for edge_id in edge_ids:
        u, v, length, adjustment = edges[edge_id]
        require(vertex == u, "walk is not contiguous")
        vertex = v
        time += length
        objective += length + (adjustment if data["mode"] == "adjusted" else 0)
    require(vertex == data["target"], "wrong endpoint")
    require(integer(result["minutes"]) and time == result["minutes"] <= data["time_budget"],
            "wrong or over-budget minutes")
    require(integer(result["objective"]) and objective == optimum == result["objective"],
            f"wrong objective, expected {optimum}")


def subsets(size):
    for count in range(size + 1):
        yield from combinations(range(size), count)


def jobs_value(entries, selected):
    chosen = [entries[index] for index in selected]
    if any(max(a[0], b[0]) < min(a[1], b[1]) for a, b in combinations(chosen, 2)):
        return None
    return sum(job[2] for job in chosen)


def schedule_value(entries, selected):
    chosen = sorted(entries[index] for index in selected)
    if any(a[1] > b[0] for a, b in zip(chosen, chosen[1:])):
        return None
    return sum(job[2] for job in chosen)


def jobs(data, result, expected=None):
    entries = data["jobs"]
    if any(a >= b for a, b, _ in entries):
        status(result, "invalid")
        return
    if expected is None:
        possible = (jobs_value(entries, group) for group in subsets(len(entries)))
        expected = max(value for value in possible if value is not None)
    status(result, "ok")
    selected = result["selected"]
    indices(selected, len(entries))
    require(len(set(selected)) == len(selected), "job selected twice")
    require(integer(result["value"])
            and schedule_value(entries, selected) == result["value"] == expected,
            f"wrong or infeasible schedule, expected {expected}")


def ranking(events, minute, window, k):
    from collections import Counter

    counts = Counter(sku for time, sku in events if minute - window < time <= minute)
    return [[sku, counts[sku]] for sku in sorted(counts, key=lambda sku: (-counts[sku], sku))[:k]]


def same_array(actual, expected):
    # JSON booleans and nonintegral JSON numbers must not stand for integer counts or offsets.
    if type(actual) is not type(expected):
        return False
    if isinstance(expected, list):
        return len(actual) == len(expected) and all(
            same_array(received, wanted) for received, wanted in zip(actual, expected)
        )
    return actual == expected


def stream(data, result, expected=None):
    window, k, events, queries = (data[key] for key in ("window", "k", "events", "queries"))
    if (window <= 0 or k < 0 or queries != sorted(queries)
            or any(t < 0 for t in queries)
            or [e[0] for e in events] != sorted(e[0] for e in events)
            or any(event[0] < 0 for event in events)):
        status(result, "invalid")
        return
    seen = {}
    for minute, event_id, sku in events:
        value = (minute, sku)
        if event_id in seen and seen[event_id] != value:
            status(result, "invalid")
            return
        seen[event_id] = value
    answers = expected
    if answers is None:
        answers = [ranking(seen.values(), minute, window, k) for minute in queries]
    status(result, "ok")
    require(same_array(result["answers"], answers), "incorrect query results or rank")


def transformed(text):
    starts = [index for index, char in enumerate(text) if not category(char).startswith("M")]
    bounds = sorted({0, len(text), *starts})
    chunks = [normalize("NFKC", normalize("NFKC", text[a:b]).casefold())
              for a, b in zip(bounds, bounds[1:])]
    ranges = [pair for pair, chunk in zip(zip(bounds, bounds[1:]), chunks) for _ in chunk]
    return "".join(chunks), ranges


def strings(data, result, expected=None):
    needle, _ = transformed(data["pattern"])
    if not needle:
        status(result, "invalid")
        return
    matches = []
    for label in data["labels"]:
        haystack, ranges = transformed(label)
        hits = []
        for offset in range(len(haystack) - len(needle) + 1):
            if haystack.startswith(needle, offset):
                hits.append([offset, ranges[offset][0], ranges[offset + len(needle) - 1][1]])
        matches.append(hits)
    status(result, "ok")
    require(same_array(result["matches"], matches), "wrong normalized positions or source spans")


def numeric(data, result, expected=None):
    readings = list(map(float, data["readings"]))
    naive = 0.0
    for value in readings:
        naive += value
    reference = sum(map(Fraction.from_float, readings), Fraction())
    try:
        rounded = float(reference)
    except OverflowError:
        rounded = inf
    status(result, "ok" if isfinite(rounded) else "overflow")
    if isfinite(naive):
        require(number(result["naive"]) and result["naive"] == naive, "incorrect naive sum")
    else:
        require(result["naive"] is None, "nonfinite naive must be null")
    if isfinite(rounded):
        stable = result["stable"]
        require(number(stable), "stable answer must be finite")
        error = abs(Fraction(stable) - reference)
        require(error <= Fraction.from_float(ulp(rounded)), "stable error exceeds one ulp")


def composite_value(data, selected):
    chosen = set(selected)
    if len(chosen) != len(selected) or not set(data["mandatory"]) <= chosen:
        return None
    if any(job in chosen and pre not in chosen for job, pre in data["requires"]):
        return None
    entries = [data["jobs"][index] for index in chosen]
    if (sum(job[1] for job in entries) > data["capacity"]
            or sum(job[2] for job in entries) > data["travel_budget"]):
        return None
    return sum(job[0] for job in entries)


def requirements_acyclic(size, edges):
    reachable = [set() for _ in range(size)]
    for job, pre in edges:
        reachable[job].add(pre)
    for mid in range(size):
        for job in range(size):
            if mid in reachable[job]:
                reachable[job].update(reachable[mid])
    return all(job not in reachable[job] for job in range(size))


def composite(data, result, expected=None):
    size = len(data["jobs"])
    if expected is None:
        if not requirements_acyclic(size, data["requires"]):
            status(result, "invalid")
            return
        possible = (composite_value(data, choice) for choice in subsets(size))
        expected = max((value for value in possible if value is not None), default="infeasible")
    if expected == "invalid":
        status(result, "invalid")
        return
    state = result["status"]
    allowed = {"optimal", "infeasible"}
    limit = data.get("node_limit")
    if limit is not None:
        allowed.update(("best_known", "timeout", "unknown"))
        explored = result["explored"]
        require(integer(explored) and 0 <= explored <= limit, "invalid expansion count")
    require(state in allowed, "unsupported status for the limit policy")

    has_selection = "selected" in result
    require(has_selection == ("value" in result), "partial incumbent")
    if has_selection:
        indices(result["selected"], size)
        require(integer(result["value"])
                and result["value"] == composite_value(data, result["selected"]),
                "incorrect or infeasible incumbent")
    if "upper_bound" in result:
        bound = result["upper_bound"]
        require(integer(bound) and integer(expected) and bound >= expected,
                f"inadequate bound against expected {expected}")
    if state == "optimal":
        require(has_selection and result["value"] == result["upper_bound"] == expected,
                f"unproved or wrong optimal objective, expected {expected}")
    if state == "infeasible":
        require(expected == "infeasible" and not has_selection and "upper_bound" not in result,
                "wrong infeasibility claim")
    if state == "best_known":
        require(has_selection and result["upper_bound"] > result["value"],
                "best-known requires a certificate and an open bound")
    if state == "timeout":
        require(explored == limit, "timeout before declared limit")
    if state == "unknown":
        require(explored < limit and isinstance(result.get("reason"), str)
                and result["reason"].strip() and not has_selection, "invalid unknown result")


CHECKS = {function.__name__: function for function in (
    graph, paths, jobs, stream, strings, numeric, composite
)}
