"""Compare lexical rankers and extract dated, authority-checked manual answers."""
import argparse
from collections import Counter
from datetime import date
import json
import math
from pathlib import Path

from triage import FIXTURES, fingerprint, ratio, read_array, words

PASSAGE_FIELDS = {"id", "topic", "authority", "valid_from", "valid_until", "text", "claim"}
REQUEST_FIELDS = {"id", "text", "as_of"}
STOP_WORDS = {"a", "an", "and", "are", "does", "for", "how", "i", "is", "it",
              "the", "to", "we", "what", "which", "with"}
QUESTION_WORDS = STOP_WORDS | {"apply", "approved", "can", "current", "do", "has", "have",
                               "instructions", "long", "now", "procedure", "say", "should",
                               "today", "when", "where", "will", "would", "you"}
RANK_DEPTH = 3


def require_date(value):
    if not isinstance(value, str) or len(value) != 10:
        raise ValueError("expected calendar date YYYY-MM-DD")
    parsed = date.fromisoformat(value)
    if parsed.isoformat() != value:
        raise ValueError("expected calendar date YYYY-MM-DD")
    return parsed


def validate_manual(manual):
    ids = set()
    for row in manual:
        strings = ("id", "topic", "text", "claim")
        if (set(row) != PASSAGE_FIELDS or type(row["authority"]) is not int
                or row["authority"] < 1
                or any(not isinstance(row[key], str) or not row[key].strip() for key in strings)):
            raise ValueError("invalid manual passage schema")
        start = require_date(row["valid_from"])
        end = None if row["valid_until"] is None else require_date(row["valid_until"])
        if row["id"] in ids or (end is not None and end <= start):
            raise ValueError(f"duplicate passage ID or invalid validity range: {row['id']}")
        if row["claim"] not in row["text"] or not words(row["topic"]):
            raise ValueError(f"missing extract or topic span: {row['id']}")
        ids.add(row["id"])


def eligible(row, as_of):
    return row["valid_from"] <= as_of and (row["valid_until"] is None or as_of < row["valid_until"])


def rank(passages, text, weighted):
    query = set(words(text)) - STOP_WORDS
    tokens = {row["id"]: set(words(row["text"] + " " + row["topic"])) - STOP_WORDS
              for row in passages}
    frequency = Counter(token for document in tokens.values() for token in document)
    matches = []
    for passage in passages:
        overlap = sorted(query & tokens[passage["id"]])
        if overlap:
            score = sum(math.log((1 + len(passages)) / (1 + frequency[token])) + 1
                        for token in overlap) if weighted else len(overlap)
            matches.append((score, passage["id"]))
    return [passage_id for _, passage_id in sorted(matches, key=lambda pair: (-pair[0], pair[1]))]


def answer(manual, request, weighted=False):
    if set(request) != REQUEST_FIELDS or not isinstance(request["text"], str):
        raise ValueError("answer request requires only ID, query text and as-of date")
    require_date(request["as_of"])
    current = [row for row in manual if eligible(row, request["as_of"])]
    ranked = rank(current, request["text"], weighted)[:RANK_DEPTH]
    base = {"ranked_ids": ranked, "status": "ABSTAIN", "claim": None, "citation": None}
    query_tokens = set(words(request["text"]))
    topics = {row["topic"] for row in manual if set(words(row["topic"])) <= query_tokens}
    if len(topics) != 1:
        return {**base, "reason": "unknown_topic" if not topics else "ambiguous_topic"}
    topic = topics.pop()
    topic_rows = [row for row in current if row["topic"] == topic]
    if not topic_rows:
        return {**base, "reason": "no_current_passage"}
    authority = max(row["authority"] for row in topic_rows)
    authoritative = [row for row in topic_rows if row["authority"] == authority]
    if len({row["claim"] for row in authoritative}) > 1:
        return {**base, "reason": "conflicting_authority",
                "conflict_ids": sorted(row["id"] for row in authoritative)}
    matches = {row["id"]: row for row in authoritative}
    first = next((matches[passage_id] for passage_id in ranked if passage_id in matches), None)
    if first is None:
        return {**base, "reason": "no_authoritative_passage_in_top_three"}
    # Exact-topic lookup requests need no further description. For a more
    # specific question, test its content against the selected passage.
    focus = query_tokens - set(words(topic)) - QUESTION_WORDS
    support = focus & set(words(first["text"]))
    uncovered = focus - support
    if uncovered and (len(uncovered) > 1 or len(support) < 2):
        return {**base, "reason": "query_outside_passage_scope"}
    start = first["text"].index(first["claim"])
    return {**base, "status": "ANSWER", "claim": first["claim"],
            "citation": {"id": first["id"], "start": start, "end": start + len(first["claim"]),
                         "authority": first["authority"], "valid_from": first["valid_from"],
                         "valid_until": first["valid_until"]},
            "reason": "current_authoritative_extract"}


def evaluate(manual, queries, weighted=False):
    passages = {row["id"]: row for row in manual}
    cases = []
    seen = set()
    for query in queries:
        if set(query) != REQUEST_FIELDS | {"expected_ids", "expected_claim"}:
            raise ValueError("query must carry a separate retrieval and answer oracle")
        query_id = query["id"]
        if not isinstance(query_id, str) or not query_id.strip() or query_id in seen:
            raise ValueError("query ID must be nonempty and unique")
        seen.add(query_id)
        expected_ids, expected_claim = query["expected_ids"], query["expected_claim"]
        if (not isinstance(expected_ids, list)
                or any(not isinstance(passage_id, str) or passage_id not in passages
                       for passage_id in expected_ids)
                or (expected_claim is not None and not isinstance(expected_claim, str))):
            raise ValueError(f"invalid retrieval or answer oracle: {query_id}")
        request = {key: query[key] for key in REQUEST_FIELDS}
        result = answer(manual, request, weighted)
        relevant = set(expected_ids)
        rank_of_match = next((index for index, item in enumerate(result["ranked_ids"], 1)
                              if item in relevant), None)
        citation_valid = None
        if result["status"] == "ANSWER":
            citation = result["citation"]
            passage = passages[citation["id"]]
            citation_valid = (citation["id"] in relevant and eligible(passage, query["as_of"])
                              and passage["text"][citation["start"]:citation["end"]] == result["claim"])
        cases.append({"id": query_id, **result, "first_relevant_rank": rank_of_match,
                      "recall_at_3": ratio(len(set(result["ranked_ids"]) & relevant), len(relevant))
                      if relevant else None,
                      "correct_claim": result["claim"] == expected_claim,
                      "valid_support": citation_valid,
                      "correct_abstention": result["status"] == "ABSTAIN" if expected_claim is None else None})
    retrieved = [case for case in cases if case["recall_at_3"] is not None]
    abstentions_due = [case for case in cases if case["correct_abstention"] is not None]
    return {"queries": len(cases), "retrieval_queries": len(retrieved),
            "recall_at_3": ratio(sum(case["recall_at_3"] for case in retrieved), len(retrieved)),
            "mrr_at_3": ratio(sum(1 / case["first_relevant_rank"] for case in retrieved
                                  if case["first_relevant_rank"] is not None), len(retrieved)),
            "answers_returned": sum(case["status"] == "ANSWER" for case in cases),
            "correct_answers": sum(case["valid_support"] is True and case["correct_claim"]
                                   for case in cases),
            "invalid_answers": sum(case["status"] == "ANSWER"
                                   and not (case["valid_support"] and case["correct_claim"])
                                   for case in cases),
            "valid_supports": sum(case["valid_support"] is True for case in cases),
            "abstentions_due": len(abstentions_due),
            "correct_abstentions": sum(case["correct_abstention"] for case in abstentions_due),
            "cases": cases}


def compare(manual, queries):
    validate_manual(manual)
    overlap = evaluate(manual, queries)
    idf = evaluate(manual, queries, weighted=True)
    select_idf = (idf["invalid_answers"] <= overlap["invalid_answers"]
                  and idf["correct_answers"] >= overlap["correct_answers"]
                  and idf["correct_abstentions"] >= overlap["correct_abstentions"]
                  and (idf["recall_at_3"], idf["mrr_at_3"]) > (overlap["recall_at_3"], overlap["mrr_at_3"]))
    return {"manual_id": fingerprint(manual), "queries_id": fingerprint(queries),
            "overlap": overlap, "idf": idf,
            "decision": "idf" if select_idf else "overlap"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manual", type=Path, default=FIXTURES / "manual-passages.json")
    parser.add_argument("--queries", type=Path, default=FIXTURES / "manual-queries.json")
    args = parser.parse_args()
    try:
        report = compare(read_array(args.manual), read_array(args.queries))
    except (ValueError, OSError) as error:
        parser.error(str(error))
    print(json.dumps(report, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
