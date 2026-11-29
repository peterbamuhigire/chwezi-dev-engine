import itertools
import json
from pathlib import Path
import random
import subprocess
import sys
import unittest

from transfer import clarify, return_route


def exhaustive_state_relaxation(n, edges, depot, required, budget):
    required = set(required)
    initial = (depot, frozenset(required & {depot}))
    best = {initial: 0}
    for _ in range(n * 2 ** len(required)):
        old = best.copy()
        for (position, seen), cost in old.items():
            for start, end, minutes in edges:
                if start != position or cost + minutes > budget:
                    continue
                goal = (end, seen | (required & {end}))
                best[goal] = min(cost + minutes, best.get(goal, budget + 1))
        if best == old:
            break
    return best.get((depot, frozenset(required)))


class TransferTests(unittest.TestCase):
    def test_route_against_small_independent_oracle(self):
        rng = random.Random(1129)
        for _ in range(160):
            n = rng.randrange(1, 5)
            depot = rng.randrange(n)
            visits = rng.choices(range(n), k=rng.randrange(5))
            edges = [(a, b, rng.randrange(5)) for a, b in itertools.product(range(n), repeat=2) if rng.random() < 0.5]
            budget = rng.randrange(15)
            response = return_route(dict(n=n, depot=depot, visits=visits, edges=edges, time_budget=budget))
            expected = exhaustive_state_relaxation(n, edges, depot, visits, budget)
            self.assertEqual(response.get("minutes"), expected)
            if expected is None:
                self.assertEqual(response, {"status": "unreachable"})
                continue
            position, cost, seen = depot, 0, {depot}
            for edge_id in response["edge_ids"]:
                start, position_next, minutes = edges[edge_id]
                self.assertEqual(position, start)
                position = position_next
                seen.add(position)
                cost += minutes
            self.assertEqual(position, depot)
            self.assertEqual(cost, expected)
            self.assertTrue(set(visits).issubset(seen))

    def test_endpoint_and_required_visits_are_separate(self):
        known = {"destination": "warehouse", "objective": "minutes", "budget": 50}
        result = clarify({"brief": "Which route should the courier take?", "known": known})
        self.assertEqual(result["questions"], ["Which intermediate visits must every admissible walk include?"])

    def test_decimal_protocol_matches_exact_integer_contract(self):
        # Build the text directly so the parent process retains its default parser limit.
        digits = "1" + "0" * 4350
        request = '{"family":"route_return","input":{"n":2,"depot":0,"visits":[1],"edges":[[0,1,'
        request += digits + '],[1,0,0]],"time_budget":' + digits + '}}'
        run = subprocess.run([sys.executable, str(Path(__file__).with_name("transfer.py"))],
                             input=request + "\n", text=True, encoding="utf-8", capture_output=True, check=True)
        reply = json.loads(run.stdout, parse_int=str)
        self.assertEqual((reply["status"], reply["minutes"]), ("ok", digits))

    def test_large_exact_return_total(self):
        size = 2 ** 66
        data = dict(n=3, depot=0, visits=[0, 1, 1, 2], edges=[(0, 1, size), (1, 2, 0), (2, 0, size)], time_budget=2 * size)
        self.assertEqual(return_route(data), {"status": "ok", "minutes": 2 * size, "edge_ids": [0, 1, 2]})

    def test_persistent_pipe_and_atomic_rejections(self):
        with subprocess.Popen([sys.executable, str(Path(__file__).with_name("transfer.py"))], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8") as process:
            def request(family, **data):
                process.stdin.write(json.dumps(dict(family=family, input=data)) + "\n")
                process.stdin.flush()
                return json.loads(process.stdout.readline())

            def stream(action, **data):
                return request("stream_online", action=action, **data)

            ok, invalid = {"status": "ok"}, {"status": "invalid"}
            self.assertEqual(stream("close"), invalid)
            self.assertEqual(stream("open", window=2, k=2), ok)
            self.assertEqual(stream("event", minute=0, event_id="e", sku="é"), ok)
            self.assertEqual(stream("event", minute=0, event_id="e", sku="é"), ok)
            self.assertEqual(stream("event", minute=0, event_id="f", sku="a"), ok)
            self.assertEqual(stream("query", minute=0)["answer"], [["a", 1], ["é", 1]])
            self.assertEqual(stream("event", minute=0, event_id="e", sku="é"), invalid)
            self.assertEqual(stream("event", minute=20, event_id="e", sku="é"), invalid)
            self.assertEqual(stream("query", minute=2)["answer"], [])
            self.assertEqual(stream("query", minute=2)["answer"], [])
            self.assertEqual(stream("open", window=0, k=1), invalid)
            self.assertEqual(stream("event", minute=3, event_id="e", sku="a"), invalid)
            self.assertEqual(stream("close"), ok)
            self.assertEqual(stream("query", minute=4), invalid)
            self.assertEqual(stream("open", window=1, k=0), ok)
            self.assertEqual(stream("event", minute=3, event_id="e", sku="a"), ok)
            self.assertEqual(stream("query", minute=3)["answer"], [])
            response = request("clarify", brief="Find matches in Unicode labels", known={"normalization": "NFKC"})
            self.assertEqual(response["status"], "clarify")
            self.assertEqual(len(response["questions"]), 1)
            self.assertIn("position", response["questions"][0])
            process.stdin.close()
            self.assertEqual(process.wait(timeout=5), 0)


if __name__ == "__main__":
    unittest.main()
