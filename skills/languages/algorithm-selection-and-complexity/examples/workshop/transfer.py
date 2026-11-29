"""Standalone transfer trial using the public JSON Lines contract."""

from collections import Counter, deque
import heapq
import json
import re
import sys


class InvalidRequest(ValueError):
    pass


def return_route(data):
    depot = data["depot"]
    budget = data["time_budget"]
    required = set(data["visits"]) - {depot}
    bit = {vertex: 1 << index for index, vertex in enumerate(sorted(required))}
    full = (1 << len(required)) - 1
    edges = [[] for _ in range(data["n"])]
    reverse = [[] for _ in edges]
    for index, (source, target, minutes) in enumerate(data["edges"]):
        if minutes < 0:
            raise InvalidRequest("Negative minutes")
        edges[source].append((target, minutes, index))
        reverse[target].append((source, minutes))
    if not required:
        return {"status": "ok", "edge_ids": [], "minutes": 0}

    # A reverse distance is the exact cheapest unconstrained return, and a
    # lower bound on the remaining time after requiring more visits.
    return_distance = {depot: 0}
    queue = [(0, depot)]
    while queue:
        distance, vertex = heapq.heappop(queue)
        if distance != return_distance[vertex]:
            continue
        for previous, minutes in reverse[vertex]:
            candidate = distance + minutes
            if candidate <= budget and candidate < return_distance.get(previous, budget + 1):
                return_distance[previous] = candidate
                heapq.heappush(queue, (candidate, previous))
    if not required.issubset(return_distance):
        return {"status": "unreachable"}

    start = (depot, 0)
    goal = (depot, full)
    best = {start: 0}
    predecessor = {}
    pending = [(0, 0, start)]
    while pending:
        _, cost, state = heapq.heappop(pending)
        if cost != best[state]:
            continue
        if state == goal:
            walk = []
            while state != start:
                state, edge_id = predecessor[state]
                walk.append(edge_id)
            return {"status": "ok", "edge_ids": walk[::-1], "minutes": cost}
        vertex, visited = state
        for target, minutes, edge_id in edges[vertex]:
            remaining = return_distance.get(target)
            if remaining is None:
                continue
            candidate = cost + minutes
            estimate = candidate + remaining
            successor = (target, visited | bit.get(target, 0))
            if estimate <= budget and candidate < best.get(successor, budget + 1):
                best[successor] = candidate
                predecessor[successor] = (state, edge_id)
                heapq.heappush(pending, (estimate, candidate, successor))
    return {"status": "unreachable"}


class OnlineInventory:
    def __init__(self, window, k):
        if window <= 0 or k < 0:
            raise InvalidRequest("Invalid window or limit")
        self.window = window
        self.k = k
        self.watermark = -1
        self.last_query = -1
        self.seen = {}
        self.active = deque()
        self.counts = Counter()

    def advance(self, minute):
        self.watermark = minute
        while self.active and self.active[0][0] <= minute - self.window:
            _, sku = self.active.popleft()
            self.counts[sku] -= 1
            if self.counts[sku] == 0:
                del self.counts[sku]

    def apply(self, request):
        action = request["action"]
        minute = request["minute"]
        if minute < 0 or minute < self.watermark:
            raise InvalidRequest("Minute regresses")
        if action == "query":
            self.advance(minute)
            self.last_query = minute
            answer = heapq.nsmallest(self.k, self.counts.items(), key=lambda item: (-item[1], item[0]))
            return {"status": "ok", "answer": answer}
        if minute == self.last_query:
            raise InvalidRequest("A query has closed this minute")
        event_id, sku = request["event_id"], request["sku"]
        existing = self.seen.get(event_id)
        if existing is not None and existing != (minute, sku):
            raise InvalidRequest("Event identity conflicts with an earlier event")
        self.advance(minute)
        if existing is None:
            self.seen[event_id] = (minute, sku)
            self.active.append((minute, sku))
            self.counts[sku] += 1
        return {"status": "ok"}


def clarify(data):
    brief = data["brief"].casefold()
    facts = {str(key).casefold(): value for key, value in data["known"].items()}
    topic = brief + " " + " ".join(facts)

    def refers(*terms):
        return any(re.search(r"\b" + re.escape(term) + r"\w*", topic) for term in terms)

    def missing(*keys):
        return not any(key in facts and facts[key] is not None for key in keys)

    questions = []
    if refers("sku", "inventory", "stream", "event", "sensor", "reconnect"):
        if missing("ordering", "event_order", "late_policy", "watermark", "nondecreasing"):
            questions.append("Can events arrive out of order or after a result has been issued?")
        if missing("deduplication", "duplicate_policy", "event_id", "id_policy", "retry_identity", "duplicates"):
            questions.append("Which deliveries identify the same event, and how long must retries be recognised?")
        if not questions and missing("window", "window_rule"):
            questions.append("Which time window and boundary should each result cover?")
    elif refers("string", "label", "unicode", "match", "text", "normalization", "grapheme", "offset"):
        if missing("normalization", "normalisation", "case", "case_fold", "matching"):
            questions.append("Which spelling, case and Unicode variations should match?")
        if missing("offsets", "offset_unit", "offset", "original_indices"):
            questions.append("Which position units and original text ranges must callers receive?")
    elif refers("route", "walk", "crew", "depot", "path", "travel", "edge"):
        if missing("return", "return_to_depot", "destination", "target", "end", "round_trip"):
            questions.append("Where must the walk end?")
        if missing("objective", "minimize", "score", "weights", "negative_weights"):
            questions.append("Which cost is minimized, and can any edge contribute a negative cost?")
        if not questions and missing("time_budget", "budget", "max_hops", "hop_limit"):
            questions.append("What time or hop limit must every admissible walk satisfy?")
        if missing("visits", "mandatory", "mandatory_visits", "required_visits", "required_stops"):
            questions.append("Which intermediate visits must every admissible walk include?")
    elif refers("job", "schedule", "interval", "profit", "task", "capacity"):
        if missing("objective", "maximize", "priority", "profit", "value"):
            questions.append("Should the result maximize job count, total value, or another objective?")
        if missing("constraints", "capacity", "overlap", "prerequisites", "travel_budget"):
            questions.append("Which overlaps, prerequisites or shared resource limits can make a selection invalid?")
    elif refers("sum", "float", "rounding", "numeric", "precision"):
        questions.append("Which reference result and error tolerance must the calculation satisfy?")
    if not questions:
        questions.append("Which observable output and failure behavior must the result guarantee at the largest supported input?")
    return {"status": "clarify", "questions": questions}


class Session:
    def __init__(self):
        self.stream = None

    def reply(self, request):
        family, data = request["family"], request["input"]
        if family == "route_return":
            return return_route(data)
        if family == "clarify":
            return clarify(data)
        if family != "stream_online":
            raise InvalidRequest("Unknown family")
        action = data["action"]
        if action == "open":
            self.stream = OnlineInventory(data["window"], data["k"])
            return {"status": "ok"}
        if self.stream is None:
            raise InvalidRequest("No active stream")
        if action == "close":
            self.stream = None
            return {"status": "ok"}
        if action not in ("query", "event"):
            raise InvalidRequest("Unknown stream action")
        return self.stream.apply(data)


def main():
    # This offline protocol accepts integers wider than the default decimal parser limit.
    sys.set_int_max_str_digits(0)
    sys.stdin.reconfigure(encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    session = Session()
    for line in sys.stdin:
        try:
            reply = session.reply(json.loads(line))
        except (ValueError, KeyError, IndexError, TypeError):
            reply = {"status": "invalid"}
        print(json.dumps(reply), flush=True)


if __name__ == "__main__":
    main()
