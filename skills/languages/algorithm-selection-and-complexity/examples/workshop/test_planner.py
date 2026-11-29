"""Independent bounded comparators for the public workshop planner contracts."""

from __future__ import annotations

import itertools
import json
import math
import random
import subprocess
import sys
import unittest
import unicodedata
from fractions import Fraction

import planner


class PlannerTest(unittest.TestCase):
    def test_graph_witnesses(self) -> None:
        rng = random.Random(837)
        for n in range(1, 10):
            edges = [(0, 0), (0, 0)]
            updates = [("remove", 0, 0)]
            updates.extend(
                (rng.choice(("add", "remove")), rng.randrange(n), rng.randrange(n))
                for _ in range(30)
            )
            active = set(edges)
            result = planner.graph(dict(n=n, edges=edges, updates=updates))
            self.assertEqual(len(result["states"]), len(updates) + 1)
            for index, state in enumerate(result["states"]):
                if index:
                    operation, u, v = updates[index - 1]
                    if operation == "add":
                        active.add((u, v))
                    else:
                        active.discard((u, v))
                if state["status"] == "cycle":
                    cycle = state["cycle"]
                    self.assertEqual(cycle[0], cycle[-1])
                    self.assertEqual(len(set(cycle[:-1])), len(cycle) - 1)
                    self.assertTrue(set(zip(cycle, cycle[1:])) <= active)
                else:
                    order = state["order"]
                    self.assertEqual(sorted(order), list(range(n)))
                    positions = {vertex: pos for pos, vertex in enumerate(order)}
                    self.assertTrue(all(positions[u] < positions[v] for u, v in active))
        self.assertEqual(planner.graph(dict(n=0, edges=[])), {"status": "ordered", "order": []})
        length = 5000
        line = [(i, i + 1) for i in range(length - 1)]
        self.assertEqual(planner.graph(dict(n=length, edges=line))["order"], list(range(length)))

    def test_paths_against_walk_enumeration(self) -> None:
        rng = random.Random(299)
        for _ in range(400):
            n = rng.randrange(1, 5)
            edges = [
                (rng.randrange(n), rng.randrange(n), rng.randrange(5), rng.randrange(-6, 6))
                for _ in range(rng.randrange(9))
            ]
            source, target = rng.randrange(n), rng.randrange(n)
            budget = rng.randrange(7)
            mode = rng.choice(("time", "adjusted"))
            request = dict(n=n, edges=edges, source=source, target=target, time_budget=budget, mode=mode)
            if mode == "adjusted" or rng.randrange(2):
                request["max_hops"] = rng.randrange(5)
            hops = request.get("max_hops", n - 1)
            walks = [(source, 0, 0)]
            objective = []
            for _ in range(hops + 1):
                objective.extend(cost for vertex, _, cost in walks if vertex == target)
                walks = [
                    (end, spent + minutes, cost + minutes + (adjustment if mode == "adjusted" else 0))
                    for vertex, spent, cost in walks
                    for start, end, minutes, adjustment in edges
                    if start == vertex and spent + minutes <= budget
                ]
            result = planner.paths(request)
            if objective:
                self.assertEqual(result["objective"], min(objective), request)
                self.assertLessEqual(len(result["edge_ids"]), hops)
                minutes = cost = 0
                vertex = source
                for edge_id in result["edge_ids"]:
                    start, vertex_end, travel, charge = edges[edge_id]
                    self.assertEqual(vertex, start)
                    vertex = vertex_end
                    minutes += travel
                    cost += travel + (charge if mode == "adjusted" else 0)
                self.assertLessEqual(minutes, budget)
                self.assertEqual(vertex, target)
                self.assertEqual((minutes, cost), (result["minutes"], result["objective"]))
            else:
                self.assertEqual(result, {"status": "unreachable"}, request)

    def test_paths_signed_revisit_and_wide_arithmetic(self) -> None:
        huge = 10**25
        edges = [(0, 1, huge, 0), (1, 1, 0, -huge * 2), (0, 1, huge, 1)]
        request = dict(n=2, edges=edges, source=0, target=1, time_budget=huge, max_hops=4)
        self.assertEqual(planner.paths(request | {"mode": "adjusted"})["objective"], -huge * 5)
        self.assertEqual(planner.paths(request | {"mode": "time"})["objective"], huge)
        with self.assertRaises(planner.InvalidInput):
            planner.paths(request | {"mode": "time", "edges": [(1, 1, -1, 0)]})
        request.pop("max_hops")
        with self.assertRaises(planner.InvalidInput):
            planner.paths(request | {"mode": "adjusted"})

    def test_jobs_against_subset_enumeration(self) -> None:
        rng = random.Random(714)
        for _ in range(100):
            entries = [
                (start, start + rng.randrange(1, 5), rng.randrange(-10, 20))
                for start in (rng.randrange(12) for _ in range(rng.randrange(10)))
            ]

            def compatible(items: list[int]) -> bool:
                return all(
                    entries[i][1] <= entries[j][0] or entries[j][1] <= entries[i][0]
                    for i, j in itertools.combinations(items, 2)
                )

            optimum = max(
                sum(entries[i][2] for i in items)
                for mask in range(1 << len(entries))
                if compatible(items := [i for i in range(len(entries)) if mask >> i & 1])
            )
            result = planner.jobs({"jobs": entries})
            self.assertTrue(compatible(result["selected"]))
            self.assertEqual(result["value"], optimum)
            self.assertEqual(sum(entries[i][2] for i in result["selected"]), optimum)
        with self.assertRaises(planner.InvalidInput):
            planner.jobs({"jobs": [(2, 2, 10)]})

    def test_stream_against_full_rescans(self) -> None:
        rng = random.Random(570)
        skus = ("a", "Z", "中", "â")
        for _ in range(60):
            events = sorted((rng.randrange(15), str(i), rng.choice(skus)) for i in range(30))
            source = sorted(events + events[::4])
            window = rng.randrange(1, 8)
            k = rng.randrange(6)
            queries = sorted(rng.randrange(20) for _ in range(12))
            expected = []
            for minute in queries:
                counts = [
                    (sku, sum(window_sku == sku for t, _, window_sku in events if minute - window < t <= minute))
                    for sku in skus
                ]
                expected.append(sorted((x for x in counts if x[1]), key=lambda x: (-x[1], x[0]))[:k])
            self.assertEqual(planner.inventory_answers(iter(source), iter(queries), window, k), expected)
        with self.assertRaises(planner.InvalidInput):
            planner.inventory_answers(iter([(0, "old", "A"), (99, "old", "A")]), [4], 2, 1)
        with self.assertRaises(planner.InvalidInput):
            planner.inventory_answers(iter([(4, "e", "A"), (3, "f", "B")]), [], 2, 0)
        with self.assertRaises(planner.InvalidInput):
            planner.inventory_answers(iter([]), [4, 3], 2, 1)

    def test_unicode_offsets_and_overlaps(self) -> None:
        cases = [
            (["Straße", "ßß", "s"], "ss", [[[4, 4, 5]], [[0, 0, 1], [1, 0, 2], [2, 1, 2]], []]),
            (["e\u0301É", "e\u0301", "e"], "É", [[[0, 0, 2], [1, 2, 3]], [[0, 0, 2]], []]),
            (["\u0301\u0300Ａ𐐀Ａ"], "a𐐨a", [[[2, 2, 5]]]),
            (["🇺🇬", "\u0301\u0300a"], "\u0300", [[], [[1, 0, 2]]]),
            (["aaaa"], "aa", [[[0, 0, 2], [1, 1, 3], [2, 2, 4]]]),
        ]
        for labels, needle, expected in cases:
            self.assertEqual(planner.strings(dict(labels=labels, pattern=needle))["matches"], expected)
        rng = random.Random(832)

        def mapped(s: str) -> tuple[str, list[tuple[int, int]]]:
            cuts = [0] + [
                i for i, char in enumerate(s) if i and not unicodedata.category(char).startswith("M")
            ] + [len(s)]
            parts, mapping = [], []
            for start, end in zip(cuts, cuts[1:]):
                normalized = unicodedata.normalize("NFKC", s[start:end])
                part = unicodedata.normalize("NFKC", normalized.casefold())
                parts.append(part)
                mapping.extend([(start, end)] * len(part))
            return "".join(parts), mapping

        alphabet = "aAＡéÉe\u0301\u05b0ßẞ𐐀𐐨中ﬃ"
        for _ in range(150):
            label = "".join(rng.choices(alphabet, k=rng.randrange(55)))
            needle = "".join(rng.choices(alphabet, k=rng.randrange(1, 5)))
            text, mapping = mapped(label)
            pattern, _ = mapped(needle)
            expected = [
                [pos, mapping[pos][0], mapping[pos + len(pattern) - 1][1]]
                for pos in range(len(text)) if text.startswith(pattern, pos)
            ]
            self.assertEqual(planner.strings(dict(labels=[label], pattern=needle))["matches"], [expected])
        with self.assertRaises(planner.InvalidInput):
            planner.strings(dict(labels=[], pattern=""))

    def test_numeric_against_exact_rationals(self) -> None:
        max_float = sys.float_info.max
        subnormal = float.fromhex("0x0.0000000000001p-1022")
        samples = [
            [], [1e16, 1.0, -1e16], [max_float, max_float], [max_float, max_float, -max_float],
            [subnormal, -subnormal, subnormal], [max_float, math.ulp(max_float) / 2],
            [-max_float, -math.ulp(max_float) / 2], [1.0, 2**-53], [-0.0],
        ]
        rng = random.Random(61)
        samples.extend(
            [math.ldexp(rng.uniform(-1, 1), rng.randrange(-1074, 1024)) for _ in range(100)]
            for _ in range(60)
        )
        for readings in samples:
            result = planner.numeric({"readings": readings})
            naive = 0.0
            for reading in readings:
                naive += reading
            self.assertEqual(result["naive"], naive if math.isfinite(naive) else None)
            exact = sum(map(Fraction, readings), Fraction())
            try:
                rounded = float(exact)
            except OverflowError:
                self.assertEqual(result["status"], "overflow")
            else:
                self.assertEqual(result["status"], "ok")
                self.assertLessEqual(abs(Fraction(result["stable"]) - exact), Fraction(math.ulp(rounded)))

    def test_composite_against_subset_enumeration(self) -> None:
        rng = random.Random(616)
        for _ in range(210):
            n = rng.randrange(10)
            ordering = rng.sample(range(n), n)
            requires = [(ordering[i], ordering[j]) for i in range(n) for j in range(i) if rng.random() < 0.23]
            entries = [(rng.randrange(-10, 20), rng.randrange(6), rng.randrange(6)) for _ in range(n)]
            mandatory = {i for i in range(n) if rng.random() < 0.13}
            capacity, travel_budget = rng.randrange(15), rng.randrange(15)
            request = dict(
                jobs=entries, requires=requires, mandatory=list(mandatory),
                capacity=capacity, travel_budget=travel_budget,
            )

            def feasible(selected: set[int]) -> bool:
                return (
                    mandatory <= selected
                    and all(job not in selected or prerequisite in selected for job, prerequisite in requires)
                    and sum(entries[i][1] for i in selected) <= capacity
                    and sum(entries[i][2] for i in selected) <= travel_budget
                )

            values = [
                sum(entries[i][0] for i in selected)
                for mask in range(1 << n)
                if feasible(selected := {i for i in range(n) if mask >> i & 1})
            ]
            for limit in (None, 0, 1, 4):
                result = planner.composite(request if limit is None else request | {"node_limit": limit})
                if limit is not None:
                    self.assertLessEqual(result["explored"], limit)
                if not values:
                    self.assertEqual(result["status"], "infeasible")
                    continue
                self.assertTrue(feasible(set(result["selected"])))
                self.assertEqual(sum(entries[i][0] for i in result["selected"]), result["value"])
                self.assertGreaterEqual(result["upper_bound"], max(values))
                if result["status"] == "optimal":
                    self.assertEqual(result["value"], max(values))
                    self.assertEqual(result["value"], result["upper_bound"])
                else:
                    self.assertEqual(result["status"], "best_known")
                    self.assertIsNotNone(limit)
                    self.assertLess(result["value"], result["upper_bound"])
        with self.assertRaises(planner.InvalidInput):
            planner.composite(dict(jobs=[(1, 0, 0)], requires=[(0, 0)], mandatory=[], capacity=0, travel_budget=0))
        request = dict(jobs=[(5, 1, 0), (50, 1, 1)], requires=[(1, 0), (1, 0)], mandatory=[1, 1])
        below = planner.composite(request | dict(capacity=1, travel_budget=1, node_limit=0))
        self.assertEqual(below, dict(status="infeasible", explored=0))
        at_limit = planner.composite(request | dict(capacity=2, travel_budget=1, node_limit=0))
        self.assertEqual(at_limit, dict(status="optimal", explored=0, selected=[0, 1], value=55, upper_bound=55))

    def test_joint_resource_certificate(self) -> None:
        req = dict(jobs=[(3, 2, 1), (3, 1, 2)] * 25, requires=[], mandatory=[],
                   capacity=26, travel_budget=27, node_limit=300)
        result = planner.composite(req)
        self.assertEqual((result["status"], result["value"], result["upper_bound"]),
                         ("optimal", 51, 51))
        self.assertLess(result["explored"], 300)
        limited = planner.composite(req | {"node_limit": 0})
        self.assertEqual(limited["status"], "best_known")
        self.assertLess(limited["value"], limited["upper_bound"])
        # A zero-charge job invalidates the positive per-job charge argument.
        result = planner.composite(req | {"jobs": req["jobs"] + [(10, 0, 0)]})
        self.assertLessEqual(result["value"], 61)
        self.assertGreaterEqual(result["upper_bound"], 61)

    def test_json_lines_process(self) -> None:
        payload = [
            {"family": "strings", "input": {"labels": ["Straße"], "pattern": "ß"}},
            {"family": "unknown", "input": {}},
            {"family": "stream", "input": {"window": 1, "k": 1, "events": [[3, "x", "μ"]], "queries": [3]}},
        ]
        lines = "".join(json.dumps(x, ensure_ascii=False) + "\n" for x in payload)
        output = subprocess.run(
            [sys.executable, "-B", planner.__file__], input=lines, encoding="utf-8", capture_output=True, check=True,
        )
        self.assertEqual(
            list(map(json.loads, output.stdout.splitlines())),
            [{"status": "ok", "matches": [[[4, 4, 5]]]}, {"status": "invalid"}, {"status": "ok", "answers": [[["μ", 1]]]}],
        )
        self.assertIn("Unsupported family", output.stderr)


if __name__ == "__main__":
    unittest.main()
