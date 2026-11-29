"""Materialise the synthetic repair queue as known at a named UTC cutoff."""

import argparse
import hashlib
import json
import re
from collections.abc import Iterable
from dataclasses import asdict, dataclass
from datetime import datetime
from functools import lru_cache
from pathlib import Path


def utc(value: object) -> datetime:
    if not isinstance(value, str) or not re.fullmatch(
        r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?(?:Z|\+00:00)", value
    ):
        raise ValueError("expected UTC date-time")
    return datetime.fromisoformat(value)


def _stamp(value: datetime) -> str:
    return value.isoformat(timespec="microseconds").replace("+00:00", "Z")


def _unique_object(pairs: list[tuple]) -> dict:
    row = {}
    for key, value in pairs:
        if key in row:
            raise ValueError("duplicate JSON field")
        row[key] = value
    return row


@dataclass(frozen=True)
class Ticket:
    site: str
    ticket_id: str
    revision: int
    opened_at: str
    effective_at: str
    text: str
    status: str


def parse(raw: bytes) -> tuple[Ticket, str]:
    row = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_object)
    if not isinstance(row, dict):
        raise ValueError("expected JSON object")
    schema = row.get("schema_version")
    if type(schema) is not int or schema not in (1, 2):
        raise ValueError("unsupported schema_version")
    text_field = "text" if schema == 1 else "description"
    if row.keys() != {
        "schema_version", "site", "ticket_id", "revision", "opened_at",
        "effective_at", "observed_at", text_field, "status",
    }:
        raise ValueError("fields differ from schema")
    for field in ("site", "ticket_id", text_field):
        if not isinstance(row[field], str) or not row[field].strip():
            raise ValueError(f"expected nonempty {field}")
    if type(row["revision"]) is not int or row["revision"] < 1:
        raise ValueError("expected positive integer revision")
    if row["status"] not in ("open", "closed"):
        raise ValueError("invalid status")
    opened, effective, observed = (
        utc(row[field]) for field in ("opened_at", "effective_at", "observed_at")
    )
    if opened > min(effective, observed):
        raise ValueError("revision predates ticket opening")
    ticket = Ticket(
        row["site"], row["ticket_id"], row["revision"],
        _stamp(opened), _stamp(effective), row[text_field], row["status"],
    )
    return ticket, _stamp(observed)


def materialize(paths: Iterable[Path], as_of: str) -> dict:
    cutoff = _stamp(utc(as_of))
    # Cache validation of identical bytes for this replay only. Record every
    # source position below independently of parse-cache hits.
    parse_once = lru_cache(maxsize=1024)(parse)
    sources = set()
    revisions: dict[tuple, dict[Ticket, list[dict]]] = {}
    quarantine = []
    counts = dict(input=0, invalid=0, unavailable=0, duplicate=0, conflict=0, accepted=0)
    for path in paths:
        data = path.read_bytes()
        source = (path.name, hashlib.sha256(data).hexdigest())
        if source in sources:
            continue
        sources.add(source)
        for number, raw in enumerate(data.splitlines(), 1):
            counts["input"] += 1
            origin = dict(source=source[0], batch_sha256=source[1], line=number)
            try:
                ticket, observed = parse_once(raw)
            except (UnicodeError, json.JSONDecodeError):
                counts["invalid"] += 1
                quarantine.append(dict(origin, reason="invalid UTF-8 or JSON"))
                continue
            except ValueError as error:
                counts["invalid"] += 1
                quarantine.append(dict(origin, reason=str(error)))
                continue
            if max(ticket.effective_at, observed) > cutoff:
                counts["unavailable"] += 1
                continue
            key = (ticket.site, ticket.ticket_id, ticket.revision)
            variants = revisions.setdefault(key, {})
            variants.setdefault(ticket, []).append(dict(origin, observed_at=observed))

    latest = {}
    for key, variants in sorted(revisions.items()):
        if len(variants) != 1:
            for origins in variants.values():
                counts["conflict"] += len(origins)
                quarantine.extend(dict(origin, reason="conflicting revision") for origin in origins)
            latest[key[:2]] = None
            continue
        ticket, origins = next(iter(variants.items()))
        counts["accepted"] += 1
        counts["duplicate"] += len(origins) - 1
        latest[key[:2]] = dict(
            asdict(ticket),
            observed_at=min(origin["observed_at"] for origin in origins),
            origins=sorted(origins, key=_source_position),
        )
    return dict(
        as_of=cutoff,
        sources=[dict(source=name, batch_sha256=digest) for name, digest in sorted(sources)],
        counts=counts,
        quarantine=sorted(quarantine, key=_source_position),
        blocked_tickets=[dict(site=site, ticket_id=key) for (site, key), row in latest.items() if row is None],
        tickets=[row for row in latest.values() if row is not None],
    )


def _source_position(origin: dict) -> tuple:
    return origin["source"], origin["batch_sha256"], origin["line"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--as-of", required=True, help="UTC date-time through which records were known")
    parser.add_argument("paths", nargs="+", type=Path)
    args = parser.parse_args()
    print(json.dumps(materialize(args.paths, args.as_of), indent=2, ensure_ascii=True))
