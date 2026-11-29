"""Independent checks of the repair queue's data and report contracts."""

import json
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path

import analysis
import catalogue
import ingest

HERE = Path(__file__).parent
FIXTURES = HERE / "fixtures"
BATCHES = (FIXTURES / "ingest-a.jsonl", FIXTURES / "ingest-b.jsonl")
EARLY = "2026-01-10T00:00:00Z"
LATER = "2026-01-13T00:00:00Z"


def key_status(result: dict) -> list[tuple]:
    return [
        (ticket["site"], ticket["ticket_id"], ticket["revision"], ticket["status"])
        for ticket in result["tickets"]
    ]



class InvalidOccurrenceTests(unittest.TestCase):
    def test_null_cannot_hide_following_definitions_or_references(self):
        from catalogue import flatten, restore

        with self.assertRaisesRegex(ValueError, "occurrence"):
            flatten({"roots": [None, {"id": "next", "fields": {}, "children": []}], "links": []})
        with self.assertRaisesRegex(ValueError, "occurrence"):
            restore({"roots": [None, {"ref": "unknown"}], "nodes": {}, "links": []})


class ReplayTests(unittest.TestCase):
    def test_hand_ledger_at_both_cutoffs(self):
        early = ingest.materialize(BATCHES, EARLY)
        later = ingest.materialize(BATCHES, LATER)
        self.assertEqual(key_status(early), [
            ("Atlas", "R-101", 1, "open"),
            ("Birch", "R-101", 2, "open"),
            ("Birch", "R-102", 1, "open"),
        ])
        self.assertEqual(key_status(later), [("Atlas", "R-101", 2, "closed"), ("Birch", "R-101", 2, "open")])
        self.assertEqual(later["blocked_tickets"], [{"site": "Birch", "ticket_id": "R-102"}])
        self.assertEqual(later["tickets"][0]["text"], "Pressure regulator replaced and tested.")
        self.assertEqual(early["counts"], dict(input=11, invalid=3, unavailable=3, duplicate=1, conflict=0, accepted=4))
        self.assertEqual(later["counts"], dict(input=11, invalid=3, unavailable=1, duplicate=1, conflict=2, accepted=4))
        self.assertEqual([(row["source"], row["line"], row["reason"]) for row in later["quarantine"]], [
            ("ingest-a.jsonl", 3, "conflicting revision"),
            ("ingest-a.jsonl", 5, "invalid status"),
            ("ingest-a.jsonl", 6, "invalid UTF-8 or JSON"),
            ("ingest-b.jsonl", 3, "unsupported schema_version"),
            ("ingest-b.jsonl", 4, "conflicting revision"),
        ])
        self.assertEqual([row["line"] for row in early["tickets"][0]["origins"]], [1, 4])

    def test_batch_replay_and_reordering(self):
        expected = ingest.materialize(BATCHES, LATER)
        self.assertEqual(ingest.materialize((*BATCHES, *BATCHES), LATER), expected)
        self.assertEqual(ingest.materialize(reversed(BATCHES), LATER), expected)

    def test_line_permutation_preserves_derived_state(self):
        with tempfile.TemporaryDirectory() as directory:
            paths = []
            for batch in BATCHES:
                path = Path(directory) / batch.name
                path.write_bytes(b"\n".join(reversed(batch.read_bytes().splitlines())) + b"\n")
                paths.append(path)
            original = ingest.materialize(BATCHES, LATER)
            permuted = ingest.materialize(paths, LATER)
            for field in ("counts", "blocked_tickets"):
                self.assertEqual(permuted[field], original[field])
            self.assertEqual(key_status(permuted), key_status(original))
            self.assertNotEqual(permuted["sources"], original["sources"])

    def test_invalid_utf8_is_quarantined_and_schema_never_admits_labels(self):
        raw = BATCHES[0].read_bytes().splitlines()[0]
        row = json.loads(raw)
        row["future_label"] = "priority"
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "corrupt.jsonl"
            path.write_bytes(b"\xff\n" + json.dumps(row).encode("utf-8") + b"\n" + raw + b"\n")
            result = ingest.materialize([path], EARLY)
            self.assertEqual([item["reason"] for item in result["quarantine"]],
                             ["invalid UTF-8 or JSON", "fields differ from schema"])
            self.assertEqual(key_status(result), [("Atlas", "R-101", 1, "open")])


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.tickets = FIXTURES / "resolution-tickets-v1.csv"
        self.labels = FIXTURES / "resolution-labels-v1.csv"

    def test_subgroup_counts_and_reversal(self):
        groups, totals = analysis.summarize(self.tickets, self.labels)
        expected = {
            "Atlas": ((8, 10, 1, 11), (9, 10, 0, 10)),
            "Birch": ((1, 5, 0, 5), (6, 20, 2, 22)),
            "All sites": ((9, 15, 1, 16), (15, 30, 2, 32)),
        }
        for site, pair in [("All sites", totals), *groups.items()]:
            self.assertEqual(
                tuple((c.resolved, c.observed, c.missing, c.eligible) for c in pair),
                expected[site],
            )
        self.assertTrue(analysis.is_reversal(groups, totals))
        self.assertEqual([count.rate for count in totals], [Fraction(3, 5), Fraction(1, 2)])
        for hypothetical_before, hypothetical_after in ((9, 17), (10, 15)):
            # Even if all missing outcomes resolved in the later period and none in the
            # earlier one, the pooled decline remains. The opposite assignments widen it.
            self.assertGreater(Fraction(hypothetical_before, 16), Fraction(hypothetical_after, 32))

    def test_late_label_does_not_rewrite_initial_decision(self):
        _, before = analysis.summarize(self.tickets, self.labels)
        _, backfilled = analysis.summarize(self.tickets, self.labels, "2026-04-10T00:00:00Z")
        self.assertEqual((before[1].resolved, before[1].missing), (15, 2))
        self.assertEqual((backfilled[1].resolved, backfilled[1].missing), (16, 1))
        _, early = analysis.summarize(self.tickets, self.labels, "2026-04-03T00:00:00Z")
        self.assertEqual((early[0].eligible, early[0].observed, early[0].missing), (1, 0, 1))
        self.assertIsNone(early[0].rate)

    def test_reversal_also_flags_declining_sites_under_an_improving_pool(self):
        north = analysis.Counts(1, 6), analysis.Counts(0, 3)
        south = analysis.Counts(5, 0), analysis.Counts(7, 2)
        totals = analysis.Counts(6, 6), analysis.Counts(7, 5)
        groups = {"North": north, "South": south}
        self.assertTrue(analysis.is_reversal(groups, totals))
        self.assertIn("Site rates fell while the combined rate improved.",
                      analysis.render(groups, totals, analysis.AS_OF))
        self.assertFalse(analysis.is_reversal({"North": north, "South": (south[0], south[0])}, totals))
        self.assertFalse(analysis.is_reversal({"North": north, "South": (analysis.Counts(), south[1])}, totals))

    def test_generated_report_matches_the_committed_artifact(self):
        groups, totals = analysis.summarize(self.tickets, self.labels)
        rendered = analysis.render(groups, totals, analysis.AS_OF)
        self.assertEqual(rendered.encode("utf-8"), (HERE / "operator-report.html").read_bytes())
        self.assertIn('<th scope="row">All sites</th><td>15/30</td><td>2</td><td>32</td>', rendered)
        self.assertLess(len(rendered.encode()), 40 * 1024)

    def test_action_names_only_affected_sites_in_each_period(self):
        earlier = analysis.Counts(2, 1, 1)
        later = analysis.Counts(1, 1)
        groups = {"A & B": (earlier, later), "Other": (later, later)}
        page = analysis.render(groups, (earlier.plus(later), later.plus(later)), analysis.AS_OF)
        self.assertIn("Earlier openings: A &amp; B (1).", page)
        self.assertNotIn("Later openings:", page)
        self.assertIn('title="2/3 known outcomes: 66.67%"', page)
        self.assertIn("All eligible openings have known outcomes",
                      analysis.render({"B": (later, later)}, (later, later), analysis.AS_OF))
        empty = (analysis.Counts(), analysis.Counts())
        self.assertIn("No eligible openings", analysis.render({}, empty, analysis.AS_OF))


class CatalogueTests(unittest.TestCase):
    def test_serialized_roundtrip_and_independent_graph_facts(self):
        nested = json.loads(catalogue.FIXTURE.read_text(encoding="utf-8"))
        flat = json.loads(json.dumps(catalogue.flatten(nested)))
        self.assertEqual(catalogue.restore(flat), nested)
        self.assertEqual(set(flat["nodes"]), {"lift-station", "carriage", "controller", "relay-K4", "test-pump"})
        self.assertEqual(flat["nodes"]["controller"]["fields"]["voltage"], {"value": 24, "unit": "V"})
        for parent in ("carriage", "test-pump"):
            self.assertEqual(flat["nodes"][parent]["children"], [{"ref": "relay-K4"}])
        self.assertEqual(catalogue.inspect(flat), {
            "reachable": ["carriage", "controller", "lift-station", "relay-K4", "test-pump"],
            "cycle_closing_edges": [("controller", "relay-K4")],
            "missing_endpoints": [("parent", "retired-lift", "carriage")],
        })

    def test_deep_definition_chain_and_cyclic_reference(self):
        child = {"ref": "0"}
        for index in range(1500, -1, -1):
            child = {"id": str(index), "fields": {"index": index}, "children": [child]}
        flat = catalogue.flatten({"roots": [child], "links": []})
        self.assertEqual(len(catalogue.inspect(flat)["reachable"]), 1501)
        self.assertEqual(catalogue.inspect(flat)["cycle_closing_edges"], [("1500", "0")])
        node = catalogue.restore(flat)["roots"][0]
        for index in range(1501):
            self.assertEqual((node["id"], node["fields"]), (str(index), {"index": index}))
            node = node["children"][0]
        self.assertEqual(node, {"ref": "0"})

    def test_conflicting_part_definitions_are_rejected(self):
        parts = {"roots": [
            {"id": "bolt", "fields": {"thread_mm": 6}, "children": []},
            {"id": "bolt", "fields": {"thread_mm": 12}, "children": []},
        ], "links": []}
        with self.assertRaisesRegex(ValueError, "multiple definitions"):
            catalogue.flatten(parts)


if __name__ == "__main__":
    unittest.main()
