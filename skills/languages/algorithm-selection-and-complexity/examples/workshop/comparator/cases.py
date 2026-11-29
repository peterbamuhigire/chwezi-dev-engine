"""Original development fixtures for seven algorithm contracts."""
from dataclasses import dataclass
from itertools import product
from random import Random
from sys import float_info


BIG = 1 << 70
UNIT = float.fromhex("0x0.0000000000001p-1022")
MAXIMUM = float_info.max


@dataclass(frozen=True)
class Case:
    name: str
    family: str
    data: dict
    expected: object = None

    def request(self):
        return {"family": self.family, "input": self.data}


def g(name, n, edges, updates=None, expected=None):
    data = {"n": n, "edges": edges}
    if updates is not None:
        data["updates"] = updates
    return Case(name, "graph", data, expected)


def p(name, n, edges, start, end, budget, mode="time", hops=None, expected=None):
    data = {"n": n, "edges": edges, "source": start, "target": end,
            "time_budget": budget, "mode": mode}
    if hops is not None:
        data["max_hops"] = hops
    return Case(name, "paths", data, expected)


def j(name, jobs, expected=None):
    return Case(name, "jobs", {"jobs": jobs}, expected)


def s(name, window, k, events, queries, expected=None):
    return Case(name, "stream", dict(window=window, k=k, events=events, queries=queries), expected)


def u(name, labels, pattern):
    return Case(name, "strings", dict(labels=labels, pattern=pattern))


def a(name, readings):
    return Case(name, "numeric", {"readings": readings})


def c(name, jobs, requires, capacity, travel, mandatory, limit=None, expected=None):
    data = dict(jobs=jobs, requires=requires, capacity=capacity, travel_budget=travel,
                mandatory=mandatory)
    if limit is not None:
        data["node_limit"] = limit
    return Case(name, "composite", data, expected)


def development():
    yield g("d.graph.empty", 0, [])
    yield g("d.graph.edits", 4, [[0, 1], [0, 1], [1, 2]],
            [["add", 2, 0], ["remove", 0, 1], ["remove", 0, 1]])
    yield g("d.graph.self", 1, [[0, 0]])
    for mask in range(64):
        pairs = [(u, v) for u, v in product(range(3), repeat=2) if u != v]
        yield g(f"d.graph.all3.{mask}", 3, [e for i, e in enumerate(pairs) if mask >> i & 1])

    yield p("d.paths.tied", 4, [[0, 1, 2, -50], [0, 2, 2, 1], [1, 3, 3, 0],
                               [2, 3, 3, 0]], 0, 3, 5)
    yield p("d.paths.unreachable", 3, [[0, 1, 0, 0]], 0, 2, 2)
    yield p("d.paths.mode", 3, [[0, 2, 1, 0], [0, 1, 2, -9], [1, 2, 2, 1]],
            0, 2, 4, "adjusted", 2)
    yield p("d.paths.missing-horizon", 2, [[0, 1, 1, 1]], 0, 1, 2, "adjusted")
    yield p("d.paths.negative-minutes", 3, [[0, 1, 1, 0], [2, 2, -1, 10]], 0, 1, 4)
    yield p("d.paths.zero", 1, [], 0, 0, 0)

    yield j("d.jobs.earliest-finish", [[0, 1, 2], [0, 2, 3]])
    yield j("d.jobs.touching", [[0, 2, 1], [2, 4, 4], [-2, 0, 7]])
    yield j("d.jobs.invalid", [[3, 3, 8]])
    yield j("d.jobs.empty", [])

    yield s("d.stream.boundary", 2, 2,
            [[0, "a", "tea"], [0, "a", "tea"], [1, "b", "oil"], [2, "c", "tea"]],
            [0, 1, 2, 3, 7])
    yield s("d.stream.conflict", 1, 1, [[0, "a", "tea"], [2, "a", "tea"]], [5])
    yield s("d.stream.late", 2, 1, [[2, "a", "tea"], [1, "b", "tea"]], [4])
    yield s("d.stream.zero-k", 2, 0, [[1, "b", "tea"]], [0, 1])

    yield u("d.strings.overlap", ["banana", "ANANA", ""], "ana")
    yield u("d.strings.compose", ["Cafe\u0301", "CAFÉ", "🍐cafe\u0301"], "é")
    yield u("d.strings.expand", ["ßß", "SS", "ﬃ"], "s")
    yield u("d.strings.empty", ["x", ""], "")

    yield a("d.numeric.cancellation", [1e16, 1.0, -1e16])
    yield a("d.numeric.empty", [])
    yield a("d.numeric.overflow", [MAXIMUM, MAXIMUM])
    yield a("d.numeric.temporary-overflow", [MAXIMUM, MAXIMUM, -MAXIMUM])
    yield a("d.numeric.subnormal", [UNIT, UNIT, -UNIT])

    yield c("d.composite.closure", [[-2, 1, 1], [10, 1, 2], [5, 2, 1]],
            [[1, 0]], 2, 3, [])
    yield c("d.composite.mandatory", [[6, 3, 2], [2, 1, 1]], [[1, 0]], 3, 3, [1])
    yield c("d.composite.empty", [], [], 0, 0, [])
    yield c("d.composite.cycle", [[0, 0, 0]], [[0, 0]], 0, 0, [])
    yield c("d.composite.no-expansion", [[2, 1, 1], [3, 1, 1]], [], 1, 1, [], 0)
    yield from generated("d", 48543, 9)


def generated(prefix, seed, count):
    random = Random(seed)
    for i in range(count):
        name = f"{prefix}.generated.{i}"
        edges = [[random.randrange(4), random.randrange(4), random.randrange(4),
                  random.randrange(-5, 6)] for _ in range(random.randrange(1, 8))]
        yield p(name + ".paths", 4, edges, random.randrange(4), random.randrange(4),
                random.randrange(8), "adjusted" if i % 2 else "time", random.randrange(6))
        intervals = []
        for _ in range(random.randrange(3, 10)):
            start = random.randrange(-3, 9)
            intervals.append([start, start + random.randrange(1, 6), random.randrange(-8, 13)])
        yield j(name + ".jobs", intervals)
        events, at = [], 0
        for event in range(random.randrange(4, 19)):
            at += random.randrange(3)
            events.append([at, str(event), random.choice(["a", "aa", "ñ", "Ω", "脂"])])
            if random.randrange(2) == 0:
                events.append(events[-1])
        queries = sorted(random.randrange(at + 4) for _ in range(10))
        yield s(name + ".stream", random.randrange(1, 8), random.randrange(5), events, queries)
        size = random.randrange(3, 9)
        entries = [[random.randrange(-8, 18), random.randrange(4), random.randrange(5)]
                   for _ in range(size)]
        requires = [[job, pre] for job in range(size) for pre in range(job)
                    if random.randrange(5) == 0]
        mandatory = [job for job in range(size) if random.randrange(6) == 0]
        yield c(name + ".composite", entries, requires, random.randrange(11),
                random.randrange(11), mandatory, None if i % 3 else i // 3)
        if i % 2:
            readings = [random.choice([1.0, 1e30, -1e30, UNIT, -UNIT, -0.5]) for _ in range(22)]
            yield a(name + ".numeric", readings)
