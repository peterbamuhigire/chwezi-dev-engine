"""Compare 48-hour resolution by site for the synthetic repair queue."""

import argparse
import csv
from collections import defaultdict
from dataclasses import dataclass
from datetime import timedelta
from fractions import Fraction
from html import escape
from pathlib import Path

from ingest import utc

FIXTURES = Path(__file__).parent / "fixtures"
PERIODS = (("2026-04-01", "2026-04-03"), ("2026-04-03", "2026-04-06"))
AS_OF = "2026-04-08T00:00:00Z"
HORIZON = timedelta(hours=48)


@dataclass
class Counts:
    resolved: int = 0
    unresolved: int = 0
    missing: int = 0

    @property
    def observed(self) -> int:
        return self.resolved + self.unresolved

    @property
    def eligible(self) -> int:
        return self.observed + self.missing

    @property
    def rate(self) -> Fraction | None:
        return Fraction(self.resolved, self.observed) if self.observed else None

    def plus(self, other: "Counts") -> "Counts":
        return Counts(
            self.resolved + other.resolved,
            self.unresolved + other.unresolved,
            self.missing + other.missing,
        )


def _read(path: Path, fields: set[str]) -> dict:
    records = {}
    with path.open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        if not reader.fieldnames or len(reader.fieldnames) != len(fields) or set(reader.fieldnames) != fields:
            raise ValueError(f"{path.name}: invalid header")
        for row in reader:
            if None in row or any(value is None for value in row.values()):
                raise ValueError(f"{path.name}:{reader.line_num}: wrong field count")
            key = row["site"], row["ticket_id"]
            if not all(part.strip() for part in key) or key in records:
                raise ValueError(f"{path.name}:{reader.line_num}: blank or duplicate ticket key")
            records[key] = row
    return records


def summarize(
    tickets: Path,
    labels: Path,
    as_of: str = AS_OF,
    periods: tuple = PERIODS,
) -> tuple[dict[str, tuple[Counts, Counts]], tuple[Counts, Counts]]:
    cutoff = utc(as_of)
    earlier, later = [(utc(start + "T00:00:00Z"), utc(end + "T00:00:00Z")) for start, end in periods]
    if not earlier[0] < earlier[1] <= later[0] < later[1]:
        raise ValueError("opening periods must be ordered, nonempty and nonoverlapping")
    population = _read(tickets, {"site", "ticket_id", "opened_at"})
    outcomes = _read(labels, {"site", "ticket_id", "observed_at", "resolved_at"})
    if outcomes.keys() - population.keys():
        raise ValueError("outcome without a ticket")

    groups = defaultdict(lambda: (Counts(), Counts()))
    for key, ticket in population.items():
        opened = utc(ticket["opened_at"])
        due = opened + HORIZON
        if due > cutoff:
            continue
        if earlier[0] <= opened < earlier[1]:
            period = 0
        elif later[0] <= opened < later[1]:
            period = 1
        else:
            continue
        count = groups[key[0]][period]
        outcome = outcomes.get(key)
        if not outcome or (observed_at := utc(outcome["observed_at"])) > cutoff:
            count.missing += 1
            continue
        resolved = utc(outcome["resolved_at"]) if outcome["resolved_at"] else None
        if resolved and not opened <= resolved <= observed_at:
            raise ValueError(f"invalid resolution chronology for {key}")
        if resolved and resolved <= due:
            count.resolved += 1
        elif observed_at >= due:
            count.unresolved += 1
        else:
            count.missing += 1

    totals = (Counts(), Counts())
    for first, second in groups.values():
        totals = totals[0].plus(first), totals[1].plus(second)
    return dict(sorted(groups.items())), totals


def is_reversal(groups: dict[str, tuple[Counts, Counts]], totals: tuple[Counts, Counts]) -> bool:
    pairs = [(before.rate, after.rate) for before, after in groups.values()]
    before, after = totals
    first, last = before.rate, after.rate
    if len(pairs) < 2 or first is None or last is None or first == last:
        return False
    direction = 1 if last > first else -1
    return all(start is not None and end is not None and direction * (end - start) < 0 for start, end in pairs)


def _percentage(count: Counts) -> str:
    if count.rate is None:
        return "Unavailable"
    return f"{float(count.rate) * 100:.2f}".rstrip("0").rstrip(".") + "%"


def _chart_row(name: str, pair: tuple[Counts, Counts]) -> str:
    labels = []
    for period, count in zip(("Earlier", "Later"), pair, strict=True):
        width = float(count.rate or 0) * 100
        percentage = _percentage(count)
        labels.append(
            f'<li title="{count.resolved}/{count.observed} known outcomes: {percentage}">'
            f'<span>{period}</span><strong>{percentage}</strong>'
            f'<span class="track"><span class="bar" style="width:{width:.6f}%"></span></span></li>'
        )
    return f"<div><h3>{escape(name)}</h3><ul>{''.join(labels)}</ul></div>"


def _table(heading: str, rows: list[tuple[str, Counts]]) -> str:
    detail = "".join(
        f'<tr><th scope="row">{escape(site)}</th><td>{count.resolved}/{count.observed}</td>'
        f"<td>{count.missing}</td><td>{count.eligible}</td></tr>" for site, count in rows
    )
    return (
        f'<table><caption>{escape(heading)}</caption><thead><tr>'
        '<th scope="col">Site</th><th scope="col">Resolved / known</th>'
        '<th scope="col">Missing</th><th scope="col">Eligible</th>'
        f"</tr></thead><tbody>{detail}</tbody></table>"
    )


def render(groups: dict, totals: tuple[Counts, Counts], as_of: str, periods: tuple = PERIODS) -> str:
    if is_reversal(groups, totals):
        finding = (
            "Site rates improved while the combined rate fell."
            if totals[1].rate < totals[0].rate
            else "Site rates fell while the combined rate improved."
        )
    else:
        finding = "Compare site rates before assigning the next shift."
    pending = []
    for period, index in (("Later openings", 1), ("Earlier openings", 0)):
        sites = [f"{escape(site)} ({pair[index].missing})" for site, pair in groups.items() if pair[index].missing]
        if sites:
            pending.append(f"{period}: {', '.join(sites)}.")
    if pending:
        next_step = "Confirm missing outcomes with the site leads. " + " ".join(pending)
    elif any(period.eligible for period in totals):
        next_step = "All eligible openings have known outcomes. Review the unresolved queue before assigning the next shift."
    else:
        next_step = "No eligible openings in either period. Check the queue again at the next cutoff."
    data = [("All sites", totals), *groups.items()]
    chart = "".join(_chart_row(site, pair) for site, pair in data)
    tables = "".join(
        _table(f"{label} openings ({start} to {end}, end excluded)", [(site, pair[i]) for site, pair in data])
        for i, (label, (start, end)) in enumerate(zip(("Earlier", "Later"), periods, strict=True))
    )
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>48-hour repair resolution</title>
<style>
:root {{ --ground: #eef3f4; --surface: #fff; --ink: #1d273b; --muted: #505865;
  --brand: #245f6b; --line: #697887; --track: #f0f3f5; }}
* {{ box-sizing: border-box; }}
body {{ margin: 0; color: var(--ink); background: var(--ground);
  font: 1rem/1.5 -apple-system, "Segoe UI", "Helvetica Neue", "Noto Sans", sans-serif; }}
main {{ max-width: 52rem; margin: auto; padding: clamp(12px, 4vw, 32px); }}
h1, h2 {{ font-family: Charter, "Iowan Old Style", Georgia, Cambria, "Noto Serif", serif; line-height: 1.15; }}
h1 {{ font-size: clamp(2rem, 6vw, 3.25rem); margin: 8px 0 16px; }}
h2 {{ font-size: 1.5rem; margin: 0 0 12px; }}
h3, p {{ margin: 0 0 8px; }}
h3 {{ font-size: 1rem; }}
.context {{ color: var(--muted); overflow-wrap: anywhere; }}
.action {{ border-inline-start: 4px solid var(--brand); padding-inline-start: 12px; margin: 16px 0 24px; overflow-wrap: anywhere; }}
.panel {{ background: var(--surface); margin-bottom: 16px; padding: clamp(12px, 3vw, 24px); border-radius: 20px; }}
ul {{ list-style: none; margin: 0 0 16px; padding: 0; }}
li {{ display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 2fr); column-gap: 8px; align-items: baseline; }}
li strong {{ text-align: right; overflow-wrap: anywhere; }}
.track {{ grid-column: 1 / -1; display: block; height: 12px; margin: 4px 0 8px;
  background: var(--track); border: 1px solid var(--line); }}
.bar {{ display: block; height: 100%; background: var(--brand); }}
table {{ width: 100%; table-layout: fixed; border-collapse: collapse; margin-bottom: 16px; }}
caption {{ text-align: left; font-weight: bold; margin: 0 0 8px; }}
th, td {{ padding: 8px 4px; border-bottom: 1px solid var(--line); text-align: right; overflow-wrap: anywhere; }}
th:first-child {{ width: 20%; text-align: left; }}
th:nth-child(2) {{ width: 30%; }}
th, td, strong {{ font-variant-numeric: tabular-nums; }}
</style></head>
<body><main>
<header><p class="context">Synthetic repair queue | Outcomes known by {escape(as_of)} (UTC)</p>
<h1>48-hour repair resolution</h1>
<p><strong>{finding}</strong></p><p class="action">{next_step}</p></header>
<section class="panel" aria-labelledby="chart-title">
<h2 id="chart-title">Share resolved by opening period</h2>
<p>Each track spans 0% to 100%. Counts follow below.</p>
<div aria-hidden="true">{chart}</div></section>
<section class="panel" aria-labelledby="counts-title">
<h2 id="counts-title">Resolution counts and missing outcomes</h2>
<p>Each ticket had 48 hours to resolve before the cutoff. The rate uses tickets with an observed
48-hour outcome. Missing outcomes appear in the eligible total. A count of 0/0 means the
rate is unavailable.</p>{tables}
<p>Site mix and missing outcomes can move the combined rate. These descriptive results cannot
establish the cause or justify an automatic priority rule.</p></section>
</main></body></html>
"""


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tickets", type=Path, default=FIXTURES / "resolution-tickets-v1.csv")
    parser.add_argument("--labels", type=Path, default=FIXTURES / "resolution-labels-v1.csv")
    parser.add_argument("--as-of", default=AS_OF)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    groups, totals = summarize(args.tickets, args.labels, args.as_of)
    args.output.write_text(render(groups, totals, args.as_of), encoding="utf-8", newline="\n")
