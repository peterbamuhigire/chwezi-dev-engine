import copy
from pathlib import Path
import tempfile
import unittest

import production
import retrieval
import triage


class TriageTest(unittest.TestCase):
    def setUp(self):
        self.tickets = triage.read_array(triage.FIXTURES / "triage-tickets.json")
        self.labels = triage.read_array(triage.FIXTURES / "triage-labels.json")

    def test_fixture_freezes_group_boundary_and_operation(self):
        report = triage.assess(self.tickets, self.labels)
        self.assertEqual(report["groups"], {"train": 30, "development": 12, "holdout": 12})
        self.assertEqual(report["input_versions"], 63)
        self.assertEqual(report["training_class_counts"], {"routine": 18, "parts": 7, "priority": 5})
        self.assertEqual(report["threshold"], 0)
        self.assertEqual(report["reports"]["development"]["model"]["assumed_staff_minutes"], 0)
        rule, model = (report["reports"]["holdout"][key] for key in ("rule", "model"))
        self.assertEqual(rule["assumed_staff_minutes"], 37)
        self.assertEqual(model["assumed_staff_minutes"], 25)
        self.assertEqual(model["confusion"]["priority"],
                         {"routine": 1, "parts": 0, "priority": 1, "abstain": 0})
        self.assertEqual(report["decision"], "keep_rule_and_review")

    def test_combined_dispatch_workload_rejects_a_cheaper_model(self):
        replacements = dict(zip((f"HO-{index:02d}" for index in (1, 2, 4, 5, 6, 7)), (
            "mica violet collar", "opal intake retainer", "zephyr label press",
            "rivet sleeve clipper", "dovetail spacer", "ruby quill retractor",
        )))
        replacements["HO-11"] = "Immediately disconnect exposed conductor near machine"
        tickets = [{**row, "text": replacements[row["ticket_id"]]}
                   if row["revision"] == 1 and row["ticket_id"] in replacements else row
                   for row in self.tickets]
        report = triage.assess(tickets, self.labels)
        model = report["reports"]["holdout"]["model"]
        self.assertEqual((model["labels_observed"], model["priority_alerts"],
                          model["manual_reviews"], model["dispatch_reviews"]), (12, 2, 6, 8))
        self.assertEqual([key for key, passed in report["release_checks"].items() if not passed],
                         ["within_dispatch_review_capacity"])
        self.assertEqual(report["decision"], "keep_rule_and_review")

    def test_future_text_and_holdout_label_never_change_model_or_threshold(self):
        expected = triage.assess(self.tickets, self.labels)
        tickets = [{**row, "text": "supervisor finished marker"} if row["ticket_id"] == "TR-02"
                   and row["revision"] == 2 else row for row in self.tickets]
        labels = [{**row, "label": "routine"} if row["ticket_id"] == "HO-11" else row
                  for row in self.labels]
        actual = triage.assess(tickets, labels)
        for key in ("training_id", "model_id", "threshold", "development_thresholds"):
            self.assertEqual(actual[key], expected[key], key)
        self.assertNotEqual(actual["reports"]["holdout"]["model"]["confusion"],
                            expected["reports"]["holdout"]["model"]["confusion"])

    def test_normalised_duplicate_and_group_cross_partition_are_rejected(self):
        origin, heldout = self.tickets[0], next(row for row in self.tickets if row["site"] == "Cedar")
        for change, error in (({"group_id": origin["group_id"]}, "group crosses partitions"),
                              ({"text": origin["text"].upper() + "!"}, "duplicate crosses partitions")):
            with self.subTest(change=change):
                rows = [{**row, **change} if row == heldout else row for row in self.tickets]
                with self.assertRaisesRegex(ValueError, error):
                    triage.grouped_openings(rows)

    def test_extra_inference_field_and_early_labels_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "only the opening text"):
            triage.rule_predict({"text": "maintenance", "label": "routine"})
        _, index = triage.grouped_openings(self.tickets)
        labels = [{**self.labels[0], "observed_at": "2026-06-01T00:00:00Z"}]
        with self.assertRaisesRegex(ValueError, "predates prediction"):
            triage.label_history(labels, index)

    def test_empty_vocabulary_match_abstains_and_counts_review(self):
        splits, openings = triage.grouped_openings(self.tickets)
        histories = triage.label_history(self.labels, openings)
        model, threshold, _, _ = triage.fit_and_select(splits, histories)
        output = triage.model_predict(model, {"text": "xenotherm lodestar"}, threshold)
        self.assertEqual(output, triage.ABSTAIN)
        metric = triage.measure({"A": output}, {"A": "priority"})
        self.assertEqual((metric["manual_reviews"], metric["missed_priority"],
                          metric["assumed_staff_minutes"], metric["coverage"]), (1, 1, 28, 0))


class RetrievalTest(unittest.TestCase):
    def setUp(self):
        self.manual = triage.read_array(triage.FIXTURES / "manual-passages.json")
        self.queries = triage.read_array(triage.FIXTURES / "manual-queries.json")

    def test_rank_answer_and_abstention_are_independently_scored(self):
        report = retrieval.compare(self.manual, self.queries)
        self.assertEqual(report["decision"], "overlap")
        summary = report["overlap"]
        self.assertEqual((summary["retrieval_queries"], summary["recall_at_3"],
                          summary["correct_answers"], summary["correct_abstentions"]), (6, 1, 5, 3))
        cases = {case["id"]: case for case in summary["cases"]}
        current = cases["current-authority"]
        self.assertEqual((current["ranked_ids"][0], current["citation"]["id"]),
                         ("M-LOCK-NOTE", "M-LOCK-B"))
        self.assertEqual(cases["historical-boundary"]["citation"]["id"], "M-LOCK-A")
        self.assertNotIn("M-LOCK-A", cases["expiry-day"]["ranked_ids"])
        self.assertEqual(cases["conflicting-peers"]["reason"], "conflicting_authority")
        self.assertEqual(cases["obsolete-only"]["reason"], "no_current_passage")
        self.assertEqual(cases["scope-unknown"]["reason"], "unknown_topic")
        self.assertEqual(cases["negation"]["claim"], "Do not unclip the orange tag.")

    def test_non_calendar_date_cannot_select_the_wrong_revision(self):
        queries = [{**self.queries[0], "as_of": "2026-W31-1"}]
        with self.assertRaisesRegex(ValueError, "expected calendar date"):
            retrieval.compare(self.manual, queries)
        self.manual[0]["valid_until"] = "2026-W31-1"
        with self.assertRaisesRegex(ValueError, "expected calendar date"):
            retrieval.compare(self.manual, self.queries)

    def test_existing_topic_does_not_answer_warranty_question(self):
        queries = [{"id": "warranty", "text": "Does the drive lock have a warranty?",
                    "as_of": "2026-10-15", "expected_ids": [], "expected_claim": None}]
        report = retrieval.compare(self.manual, queries)
        for ranker in ("overlap", "idf"):
            case = report[ranker]["cases"][0]
            self.assertIn("M-LOCK-B", case["ranked_ids"])
            self.assertEqual(case["reason"], "query_outside_passage_scope")
            self.assertTrue(case["correct_abstention"])
            self.assertIsNone(case["citation"])

    def test_oracle_perturbation_cannot_change_the_returned_claim(self):
        expected = retrieval.compare(self.manual, self.queries)["overlap"]["cases"][0]
        queries = [{**self.queries[0], "expected_claim": "invented disposition"}]
        actual = retrieval.compare(self.manual, queries)["overlap"]["cases"][0]
        self.assertEqual(actual["claim"], expected["claim"])
        self.assertEqual(actual["ranked_ids"], expected["ranked_ids"])
        self.assertFalse(actual["correct_claim"])
        self.assertTrue(actual["valid_support"])


class ProductionTest(unittest.TestCase):
    def test_replay_restores_rule_and_scores_late_labels_without_inference(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            tickets = triage.read_array(triage.FIXTURES / "triage-tickets.json")
            labels = triage.read_array(triage.FIXTURES / "triage-labels.json")
            record = production.rehearse(tickets, labels, directory)
            self.assertEqual(production.load_active(directory)["id"], record["versions"]["known_good"]["id"])
            self.assertEqual(record["corrupted_input"]["reason"], "invalid_input")
            self.assertEqual(record["unavailable_model"]["reason"], "model_unavailable")
            self.assertTrue(record["replayed_baseline_matches"])
            backfill = record["backfill"]
            self.assertEqual((backfill["before"]["labels_observed"], backfill["after"]["labels_observed"]),
                             (8, 12))
            self.assertEqual((backfill["before"]["missed_priority"], backfill["after"]["missed_priority"]),
                             (0, 1))
            self.assertTrue(backfill["idempotent"])
            self.assertTrue(backfill["unchanged_predictions"])
            self.assertEqual(record["timings"]["centroid"]["warm_samples"], 300)

    def test_rejected_activation_keeps_previous_pointer(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            good = production.compile_bundle("rule", None, None, triage.fingerprint([]), None)
            source = directory / f"{good['id']}.json"
            production.save_json(source, good)
            production.activate(directory, good["id"])
            invalid = copy.deepcopy(good)
            invalid["manifest"]["data_id"] = "x"
            bad_id = "a" * 64
            production.save_json(directory / f"{bad_id}.json", invalid)
            with self.assertRaisesRegex(ValueError, "bundle identity"):
                production.activate(directory, bad_id)
            self.assertEqual(production.load_active(directory)["id"], good["id"])


if __name__ == "__main__":
    unittest.main()
