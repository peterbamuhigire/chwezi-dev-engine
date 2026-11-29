"""Compare a fixed triage rule with a train-fitted TF-IDF centroid model."""
import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime
from hashlib import sha256
import json
import math
from pathlib import Path
import re

FIXTURES = Path(__file__).with_name("fixtures")
CLASSES = ("routine", "parts", "priority")
ABSTAIN = "abstain"
THRESHOLDS = (0, .05, .10, .15, .20, .30)
TOKEN = re.compile(r"[^\W_]+")
TICKET_FIELDS = {"ticket_id", "group_id", "site", "revision", "opened_at",
                 "effective_at", "observed_at", "text"}
FEATURE_SPEC = {"fields": ["text"], "representation": "casefolded word TF-IDF v1"}
RULE_WORDS = {
    "priority": {"urgent", "smoke", "sparking", "evacuate"},
    "parts": {"stock", "replacement", "supplier", "inventory"},
}


def fingerprint(value):
    payload = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return sha256(payload.encode("utf-8")).hexdigest()


def read_array(path):
    rows = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
        raise ValueError(f"expected a JSON array of objects in {path}")
    return rows


def utc(value):
    if not isinstance(value, str) or not value.endswith("Z") or "T" not in value:
        raise ValueError("expected a UTC timestamp with Z suffix")
    return datetime.fromisoformat(value)


START_DEV = utc("2026-09-01T00:00:00Z")
START_HOLDOUT = utc("2026-10-01T00:00:00Z")
END_HOLDOUT = utc("2026-11-01T00:00:00Z")
CUTOFFS = {"train": START_DEV, "development": START_HOLDOUT, "holdout": END_HOLDOUT}


def words(text):
    return TOKEN.findall(text.casefold())


def feature_tokens(features):
    if not isinstance(features, dict) or set(features) != {"text"}:
        raise ValueError("inference accepts only the opening text field")
    text = features["text"]
    if not isinstance(text, str) or len(text) > 2000 or not words(text):
        raise ValueError("expected opening text with words and at most 2000 characters")
    return words(text)


@dataclass(frozen=True)
class Opening:
    ticket_id: str
    group_id: str
    site: str
    prediction_at: datetime
    text: str

    def features(self):
        return {"text": self.text}

    def identity(self):
        return (self.ticket_id, self.group_id, self.site,
                self.prediction_at.isoformat(), self.text)


def partition(site, opened):
    if site in {"Atlas", "Birch"}:
        if opened < START_DEV:
            return "train"
        if opened < START_HOLDOUT:
            return "development"
    if site == "Cedar" and START_HOLDOUT <= opened < END_HOLDOUT:
        return "holdout"
    raise ValueError(f"opening outside declared site/time slices: {site} {opened}")


def grouped_openings(rows):
    groups = {}
    identities = {}
    signatures = {}
    versions = defaultdict(dict)
    for row in rows:
        if set(row) != TICKET_FIELDS:
            raise ValueError("ticket fields do not match the opening/revision contract")
        ticket_id, group, site = (row[key] for key in ("ticket_id", "group_id", "site"))
        revision = row["revision"]
        if any(not isinstance(value, str) or not value.strip() for value in (ticket_id, group, site)):
            raise ValueError("ticket, group and site must be nonempty strings")
        if type(revision) is not int or revision < 1 or revision in versions[ticket_id]:
            raise ValueError(f"invalid or duplicate revision: {ticket_id} {revision}")
        opened, effective, observed = (utc(row[key]) for key in
                                       ("opened_at", "effective_at", "observed_at"))
        if not opened <= effective <= observed:
            raise ValueError(f"invalid event/availability order: {ticket_id}")
        signature = tuple(feature_tokens({"text": row["text"]}))
        split = partition(site, opened)
        identity = (group, site, opened)
        if identities.setdefault(ticket_id, identity) != identity:
            raise ValueError(f"ticket identity changed across versions: {ticket_id}")
        if groups.setdefault(group, split) != split:
            raise ValueError(f"group crosses partitions: {group}")
        if signatures.setdefault(signature, split) != split:
            raise ValueError(f"normalized duplicate crosses partitions: {ticket_id}")
        versions[ticket_id][revision] = (effective, observed, row["text"])

    splits = {name: [] for name in CUTOFFS}
    first = {}
    all_openings = {}
    for ticket_id, revisions in versions.items():
        group, site, opened = identities[ticket_id]
        if 1 not in revisions:
            raise ValueError(f"opening revision missing: {ticket_id}")
        effective, observed, text = revisions[1]
        if effective != opened or partition(site, observed) != groups[group]:
            raise ValueError(f"opening is unavailable in its declared slice: {ticket_id}")
        if any(other_observed < observed for _, other_observed, _ in revisions.values()):
            raise ValueError(f"revision available before opening: {ticket_id}")
        opening = Opening(ticket_id, group, site, observed, text)
        all_openings[ticket_id] = opening
        previous = first.get(group)
        if previous is None or (observed, ticket_id) < (previous.prediction_at, previous.ticket_id):
            first[group] = opening
    for group, opening in sorted(first.items()):
        splits[groups[group]].append(opening)
    return splits, all_openings


def label_history(rows, openings):
    histories = defaultdict(dict)
    for row in rows:
        if set(row) != {"ticket_id", "label", "observed_at"}:
            raise ValueError("label fields do not match the disposition contract")
        ticket_id, label = row["ticket_id"], row["label"]
        observed = utc(row["observed_at"])
        if not isinstance(ticket_id, str) or ticket_id not in openings or label not in CLASSES:
            raise ValueError(f"invalid label reference or disposition: {ticket_id}")
        if observed < openings[ticket_id].prediction_at:
            raise ValueError(f"label predates prediction: {ticket_id}")
        if histories[ticket_id].setdefault(observed, label) != label:
            raise ValueError(f"conflicting dispositions at the same availability time: {ticket_id}")
    return histories


def labels_as_of(histories, as_of):
    result = {}
    for ticket_id, labels in histories.items():
        latest = max((observed for observed in labels if observed < as_of), default=None)
        if latest is not None:
            result[ticket_id] = labels[latest]
    return result


def unit_vector(values):
    length = math.sqrt(sum(value * value for value in values.values()))
    return {key: value / length for key, value in values.items()} if length else {}


def vector(tokens, idf):
    return unit_vector({token: count * idf[token] for token, count in Counter(tokens).items()
                        if token in idf})


def train_model(openings, labels):
    documents = [(feature_tokens(row.features()), labels[row.ticket_id])
                 for row in openings if row.ticket_id in labels]
    if {label for _, label in documents} != set(CLASSES):
        raise ValueError("training needs all triage classes before its cutoff")
    frequency = Counter(word for tokens, _ in documents for word in sorted(set(tokens)))
    idf = {word: math.log((len(documents) + 1) / (count + 1)) + 1
           for word, count in frequency.items()}
    totals = {label: Counter() for label in CLASSES}
    for tokens, label in documents:
        totals[label].update(vector(tokens, idf))
    return {"idf": idf, "centroids": {label: unit_vector(total) for label, total in totals.items()}}


def rule_predict(features):
    vocabulary = set(feature_tokens(features))
    for label, triggers in RULE_WORDS.items():
        if vocabulary & triggers:
            return label
    return "routine"


def model_scores(model, features):
    tokens = feature_tokens(features)
    features_vector = vector(tokens, model["idf"])
    if not features_vector:
        return None, 0.0, 0
    similarity = {}
    for label in CLASSES:
        centroid = model["centroids"][label]
        similarity[label] = sum(weight * centroid.get(word, 0.0)
                                for word, weight in features_vector.items())
    ordered = sorted(CLASSES, key=similarity.get, reverse=True)
    return ordered[0], similarity[ordered[0]] - similarity[ordered[1]], len(features_vector)


def model_predict(model, features, threshold):
    label, margin, matched = model_scores(model, features)
    if matched == 0 or margin <= threshold:
        return ABSTAIN
    return label


def ratio(numerator, denominator):
    return numerator / denominator if denominator else 0.0


def measure(predictions, labels):
    decisions = CLASSES + (ABSTAIN,)
    confusion = {label: dict.fromkeys(decisions, 0) for label in CLASSES}
    for ticket_id, prediction in predictions.items():
        if ticket_id in labels:
            confusion[labels[ticket_id]][prediction] += 1
    per_class = {}
    for label in CLASSES:
        true_positive = confusion[label][label]
        predicted = sum(row[label] for row in confusion.values())
        support = sum(confusion[label].values())
        precision, recall = ratio(true_positive, predicted), ratio(true_positive, support)
        per_class[label] = {"support": support, "precision": precision, "recall": recall,
                            "f1": ratio(2 * precision * recall, precision + recall)}
    labels_observed = sum(row["support"] for row in per_class.values())
    misses = per_class["priority"]["support"] - confusion["priority"]["priority"]
    false_alerts = confusion["routine"]["priority"] + confusion["parts"]["priority"]
    wrong_route = confusion["routine"]["parts"] + confusion["parts"]["routine"]
    abstentions = sum(pred == ABSTAIN for pred in predictions.values())
    priority_alerts = sum(pred == "priority" for pred in predictions.values())
    return {"eligible": len(predictions), "labels_observed": labels_observed,
            "labels_pending": len(predictions) - labels_observed, "confusion": confusion,
            "per_class": per_class,
            "macro_f1": sum(row["f1"] for row in per_class.values()) / len(CLASSES)
            if labels_observed else None,
            "coverage": ratio(len(predictions) - abstentions, len(predictions)),
            "priority_alerts": priority_alerts, "false_priority_alerts": false_alerts,
            "missed_priority": misses, "manual_reviews": abstentions,
            "dispatch_reviews": priority_alerts + abstentions,
            "assumed_staff_minutes": 8 * false_alerts + 25 * misses + 4 * wrong_route + 3 * abstentions}


def fit_and_select(splits, histories):
    train_labels = labels_as_of(histories, START_DEV)
    train_rows = [row for row in splits["train"] if row.ticket_id in train_labels]
    model = train_model(train_rows, train_labels)
    development_labels = labels_as_of(histories, START_HOLDOUT)
    dev_rows = splits["development"]
    if not any(row.ticket_id in development_labels for row in dev_rows):
        raise ValueError("development threshold selection requires observed labels")
    candidates = []
    for threshold in THRESHOLDS:
        decisions = {row.ticket_id: model_predict(model, row.features(), threshold) for row in dev_rows}
        metrics = measure(decisions, development_labels)
        candidates.append({"threshold": threshold, "staff_minutes": metrics["assumed_staff_minutes"],
                           "priority_alerts": metrics["priority_alerts"]})
    best = min(candidates, key=lambda row: (row["staff_minutes"], row["priority_alerts"], row["threshold"]))
    training_id = fingerprint([(row.identity(), train_labels[row.ticket_id]) for row in train_rows])
    return model, best["threshold"], candidates, training_id


def compare(rows, labels, model, threshold):
    reports = {}
    for name, predict in (("rule", rule_predict),
                          ("model", lambda features: model_predict(model, features, threshold))):
        decisions = {row.ticket_id: predict(row.features()) for row in rows}
        reports[name] = measure(decisions, labels)
    reports["cases"] = [
        {"ticket_id": row.ticket_id, "label": labels.get(row.ticket_id),
         "rule": rule_predict(row.features()), "model": model_predict(model, row.features(), threshold),
         "margin": model_scores(model, row.features())[1],
         "matched_terms": model_scores(model, row.features())[2]}
        for row in rows
    ]
    return reports


def assess(tickets, labels):
    splits, openings = grouped_openings(tickets)
    histories = label_history(labels, openings)
    model, threshold, candidates, training_id = fit_and_select(splits, histories)
    reports = {split: compare(splits[split], labels_as_of(histories, CUTOFFS[split]), model, threshold)
               for split in ("development", "holdout")}
    rule, candidate = (reports["holdout"][name] for name in ("rule", "model"))
    complete = (candidate["labels_pending"] == 0
                and all(row["support"] > 0 for row in candidate["per_class"].values()))
    release_checks = {
        "matured_labels_for_each_class": complete,
        "better_macro_f1": complete and candidate["macro_f1"] > rule["macro_f1"],
        "lower_assumed_cost": complete and candidate["assumed_staff_minutes"] < rule["assumed_staff_minutes"],
        "within_dispatch_review_capacity": candidate["dispatch_reviews"] * 4 <= candidate["eligible"],
        "no_missed_priority": complete and candidate["missed_priority"] == 0,
    }
    train_labels = labels_as_of(histories, START_DEV)
    return {"groups": {split: len(rows) for split, rows in splits.items()},
            "input_versions": len(tickets), "training_id": training_id, "feature_id": fingerprint(FEATURE_SPEC),
            "training_class_counts": Counter(train_labels[row.ticket_id] for row in splits["train"]
                                             if row.ticket_id in train_labels),
            "model_id": fingerprint(model), "training_vocabulary_size": len(model["idf"]),
            "development_thresholds": candidates, "threshold": threshold,
            "reports": reports, "release_checks": release_checks,
            "decision": "consider_staffed_shadow" if all(release_checks.values()) else "keep_rule_and_review"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tickets", type=Path, default=FIXTURES / "triage-tickets.json")
    parser.add_argument("--labels", type=Path, default=FIXTURES / "triage-labels.json")
    parser.add_argument("--leaky-control", action="store_true",
                        help="try passing a disposition to the inference boundary")
    args = parser.parse_args()
    try:
        if args.leaky_control:
            rule_predict({"text": "new ticket", "label": "priority"})
        report = assess(read_array(args.tickets), read_array(args.labels))
    except (ValueError, OSError) as error:
        parser.error(str(error))
    print(json.dumps(report, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
