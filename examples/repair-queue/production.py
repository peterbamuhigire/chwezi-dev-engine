"""Rehearse local shadow scoring, artefact failure, rollback and label backfill."""
import argparse
from hashlib import sha256
import json
import math
from pathlib import Path
import tempfile
from time import perf_counter_ns, process_time_ns
import tracemalloc

import triage

INITIAL_LABEL_CUTOFF = triage.utc("2026-10-15T00:00:00Z")
SERVING_BUDGET = {"p95_ms": 10, "python_peak_bytes": 2 * 1024 * 1024, "rollback_ms": 250}
BUNDLE_SCHEMA = "repair-queue-bundle-v1"
CODE_FILES = (Path(__file__), Path(triage.__file__))


def code_id():
    return triage.fingerprint({path.name: sha256(path.read_text(encoding="utf-8").encode()).hexdigest()
                               for path in CODE_FILES})


def compile_bundle(route, model, threshold, data_id, development_data_id):
    config = {"route": route, "threshold": threshold, "development_data_id": development_data_id}
    manifest = {"schema": BUNDLE_SCHEMA, "data_id": data_id, "code_id": code_id(),
                "feature_id": triage.fingerprint(triage.FEATURE_SPEC),
                "model_id": triage.fingerprint(model), "configuration_id": triage.fingerprint(config)}
    return {"id": triage.fingerprint(manifest), "manifest": manifest, "model": model, "config": config}


def save_json(path, value):
    # The destination changes only after the complete file has been closed.
    body = json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n"
    with tempfile.NamedTemporaryFile(dir=path.parent, mode="w", encoding="utf-8",
                                     newline="\n", delete=False) as staged:
        staged.write(body)
    temporary = Path(staged.name)
    try:
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def validate_bundle(bundle, expected_id):
    if not isinstance(bundle, dict) or set(bundle) != {"id", "manifest", "model", "config"}:
        raise ValueError("invalid bundle envelope")
    manifest, config, model = bundle["manifest"], bundle["config"], bundle["model"]
    expected_fields = {"schema", "data_id", "code_id", "feature_id", "model_id", "configuration_id"}
    if (not isinstance(manifest, dict) or set(manifest) != expected_fields
            or bundle["id"] != expected_id or triage.fingerprint(manifest) != expected_id
            or manifest["schema"] != BUNDLE_SCHEMA
            or manifest["code_id"] != code_id()
            or manifest["feature_id"] != triage.fingerprint(triage.FEATURE_SPEC)
            or manifest["model_id"] != triage.fingerprint(model)
            or manifest["configuration_id"] != triage.fingerprint(config)):
        raise ValueError("bundle identity, contents or runtime contract mismatch")
    if (not isinstance(config, dict) or set(config) != {"route", "threshold", "development_data_id"}
            or config["route"] not in {"rule", "centroid"}):
        raise ValueError("invalid serving configuration")
    if config["route"] == "rule":
        if model is not None or config["threshold"] is not None:
            raise ValueError("rule bundle cannot contain a model or threshold")
        return
    if (type(config["threshold"]) not in {int, float} or config["threshold"] not in triage.THRESHOLDS
            or not isinstance(model, dict) or set(model) != {"idf", "centroids"}):
        raise ValueError("invalid centroid configuration or model")
    idf, centroids = model["idf"], model["centroids"]
    if (not isinstance(idf, dict) or not idf or not isinstance(centroids, dict)
            or set(centroids) != set(triage.CLASSES)):
        raise ValueError("invalid model vocabulary or class set")
    for weights in [idf, *centroids.values()]:
        if (not isinstance(weights, dict) or not weights or not weights.keys() <= idf.keys()
                or any(type(weight) not in {int, float} or not math.isfinite(weight) or weight <= 0
                       for weight in weights.values())):
            raise ValueError("invalid vocabulary weight")


def load_bundle(directory, expected_id):
    if (not isinstance(expected_id, str) or len(expected_id) != 64
            or any(character not in "0123456789abcdef" for character in expected_id)):
        raise ValueError("invalid bundle identifier")
    bundle = json.loads((directory / f"{expected_id}.json").read_text(encoding="utf-8"))
    validate_bundle(bundle, expected_id)
    return bundle


def activate(directory, expected_id):
    bundle = load_bundle(directory, expected_id)
    save_json(directory / "active.json", {"id": expected_id})
    return bundle


def load_active(directory):
    pointer = json.loads((directory / "active.json").read_text(encoding="utf-8"))
    if not isinstance(pointer, dict) or set(pointer) != {"id"}:
        raise ValueError("invalid active pointer")
    return load_bundle(directory, pointer["id"])


def serve(bundle, features):
    if bundle is None:
        return {"label": triage.ABSTAIN, "reason": "model_unavailable", "bundle_id": None}
    config = bundle["config"]
    try:
        if config["route"] == "rule":
            label = triage.rule_predict(features)
        else:
            label = triage.model_predict(bundle["model"], features, config["threshold"])
    except ValueError:
        return {"label": triage.ABSTAIN, "reason": "invalid_input", "bundle_id": bundle["id"]}
    return {"label": label,
            "reason": "operator_review" if label == triage.ABSTAIN else "suggested_queue",
            "bundle_id": bundle["id"]}


def benchmark(bundle, requests, repetitions=25):
    for features in requests:
        serve(bundle, features)
    durations = []
    cpu_start = process_time_ns()
    for _ in range(repetitions):
        for features in requests:
            start = perf_counter_ns()
            serve(bundle, features)
            durations.append((perf_counter_ns() - start) / 1_000_000)
    cpu_ms = (process_time_ns() - cpu_start) / 1_000_000
    durations.sort()

    def percentile(rank):
        return durations[math.ceil(len(durations) * rank) - 1]

    # Trace a separate pass so that allocation tracing does not inflate latency.
    tracemalloc.start()
    try:
        for features in requests:
            serve(bundle, features)
        _, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    return {"warm_samples": len(durations), "min_ms": durations[0], "p50_ms": percentile(.5),
            "p95_ms": percentile(.95), "p99_ms": percentile(.99), "max_ms": durations[-1],
            "process_cpu_ms": cpu_ms, "python_peak_bytes": peak}


def audit_predictions(bundle, rows):
    return [{"ticket_id": row.ticket_id, "site": row.site,
             "prediction_at": row.prediction_at.isoformat(),
             **serve(bundle, row.features())} for row in rows]


def score_backfill(predictions, histories, as_of):
    decisions = {}
    for record in predictions:
        previous = decisions.setdefault(record["ticket_id"], record)
        if record != previous:
            raise ValueError(f"conflicting replay decisions: {record['ticket_id']}")
    index = {ticket_id: record["label"] for ticket_id, record in decisions.items()}
    return {"predictions_id": triage.fingerprint(list(decisions.values())),
            "label_cutoff": as_of.isoformat(),
            **triage.measure(index, triage.labels_as_of(histories, as_of))}


def rehearse(tickets, labels, directory):
    splits, all_openings = triage.grouped_openings(tickets)
    histories = triage.label_history(labels, all_openings)
    model, threshold, _, data_id = triage.fit_and_select(splits, histories)
    rows = splits["holdout"]
    if not rows:
        raise ValueError("replay requires Cedar holdout openings")
    dev_labels = triage.labels_as_of(histories, triage.START_HOLDOUT)
    dev_id = triage.fingerprint([(row.identity(), dev_labels.get(row.ticket_id))
                                 for row in splits["development"]])
    known_good = compile_bundle("rule", None, None, triage.fingerprint([]), None)
    candidate = compile_bundle("centroid", model, threshold, data_id, dev_id)
    rule_path, candidate_path = (directory / f"{bundle['id']}.json" for bundle in (known_good, candidate))
    save_json(rule_path, known_good)
    save_json(candidate_path, candidate)

    baseline = activate(directory, known_good["id"])
    baseline_decisions = audit_predictions(baseline, rows)
    shadow = activate(directory, candidate["id"])
    shadow_decisions = audit_predictions(shadow, rows)
    # Save the decision log before simulating label delivery or model loss.
    log = directory / "shadow-decisions.json"
    save_json(log, shadow_decisions)
    candidate_bytes = candidate_path.stat().st_size
    requests = [row.features() for row in rows]
    timings = {name: benchmark(bundle, requests)
               for name, bundle in (("rule", baseline), ("centroid", shadow))}
    events = [{"event": "baseline_active", "id": baseline["id"]},
              {"event": "isolated_shadow_active", "id": shadow["id"]}]

    bad_input = serve(shadow, {"text": 13})
    corrupted = {**candidate, "config": {**candidate["config"], "threshold": "bad"}}
    save_json(candidate_path, corrupted)
    try:
        load_active(directory)
    except ValueError:
        events.append({"event": "corrupt_bundle_rejected", "id": candidate["id"]})
    else:
        raise AssertionError("corrupt shadow bundle accepted")
    unavailable = candidate_path.with_suffix(".unavailable")
    candidate_path.replace(unavailable)
    start = perf_counter_ns()
    try:
        load_active(directory)
    except FileNotFoundError:
        failed = serve(None, requests[0])
        events.append({"event": "model_unavailable_abstention", "id": candidate["id"]})
    else:
        raise AssertionError("missing shadow bundle accepted")
    recovered = activate(directory, known_good["id"])
    # Exercise the first scored request through the restored route before stopping the clock.
    recovered_first = serve(recovered, requests[0])
    rollback_ms = (perf_counter_ns() - start) / 1_000_000
    if recovered_first["label"] != baseline_decisions[0]["label"]:
        raise AssertionError("first rollback decision differs")
    replayed = audit_predictions(load_active(directory), rows)
    restored = replayed == baseline_decisions
    events.append({"event": "rollback_completed", "id": recovered["id"], "results_match": restored})
    save_json(candidate_path, candidate)
    unavailable.unlink()

    saved = triage.read_array(log)
    before = score_backfill(saved, histories, INITIAL_LABEL_CUTOFF)
    after = score_backfill(saved, histories, triage.END_HOLDOUT)
    backfill_idempotent = after == score_backfill(saved + saved, histories, triage.END_HOLDOUT)
    token_counts = {"known": 0, "unknown": 0}
    for request in requests:
        for token in triage.feature_tokens(request):
            token_counts["known" if token in model["idf"] else "unknown"] += 1
    budgets_met = (timings["centroid"]["p95_ms"] <= SERVING_BUDGET["p95_ms"]
                   and timings["centroid"]["python_peak_bytes"] <= SERVING_BUDGET["python_peak_bytes"]
                   and rollback_ms <= SERVING_BUDGET["rollback_ms"])
    return {"versions": {"known_good": {"id": known_good["id"], **known_good["manifest"]},
                         "shadow": {"id": candidate["id"], **candidate["manifest"]}},
            "events": events, "corrupted_input": bad_input, "unavailable_model": failed,
            "rollback_ms": rollback_ms, "replayed_baseline_matches": restored,
            "backfill": {"before": before, "after": after, "idempotent": backfill_idempotent,
                         "unchanged_predictions": before["predictions_id"] == after["predictions_id"]},
            "withheld_site": "Cedar", "withheld_token_counts": token_counts,
            "artefact_bytes": {"rule": rule_path.stat().st_size, "centroid": candidate_bytes},
            "timings": timings, "serving_budget": SERVING_BUDGET, "local_budgets_met": budgets_met,
            "billing_status": "NOT_ASSESSED",
            "decision": "retain_known_good_rule_and_staffed_review"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tickets", type=Path, default=triage.FIXTURES / "triage-tickets.json")
    parser.add_argument("--labels", type=Path, default=triage.FIXTURES / "triage-labels.json")
    parser.add_argument("--output", type=Path, help="parent directory for an isolated replay run")
    args = parser.parse_args()
    try:
        tickets, labels = triage.read_array(args.tickets), triage.read_array(args.labels)
        if args.output is None:
            with tempfile.TemporaryDirectory(prefix="repair-queue-") as temporary:
                report = rehearse(tickets, labels, Path(temporary))
        else:
            args.output.mkdir(parents=True, exist_ok=True)
            directory = Path(tempfile.mkdtemp(prefix="repair-queue-", dir=args.output))
            report = rehearse(tickets, labels, directory)
            report["run_directory"] = str(directory)
            save_json(directory / "replay.json", report)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(report, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
