"""Compare a workshop planner with original independent development fixtures."""

import argparse
from collections import Counter
import json
import os
from pathlib import Path
import subprocess
import sys

from cases import development
from reference import CHECKS, Rejected, require


EXPECTED = Counter(graph=67, paths=15, jobs=13, stream=13, strings=4, numeric=9, composite=14)
TIMEOUT_SECONDS = 25


def encode(value):
    return json.dumps(value, allow_nan=False, separators=(",", ":"))


def reject_constant(value):
    raise ValueError(f"invalid JSON numeric token {value!r}")


def verify(case, reply):
    CHECKS[case.family](case.data, reply, case.expected)


def self_check(cases):
    require(Counter(case.family for case in cases) == EXPECTED, "fixture inventory changed")
    require(len({case.name for case in cases}) == len(cases), "duplicate fixture ID")
    require(len({encode(case.request()) for case in cases}) == len(cases), "duplicate request")
    by_name = {case.name: case for case in cases}
    verify(by_name["d.graph.self"], {"status": "cycle", "cycle": [0, 0]})
    verify(by_name["d.jobs.earliest-finish"], {"status": "ok", "selected": [1], "value": 3})
    try:
        verify(by_name["d.jobs.earliest-finish"], {"status": "ok", "selected": [0], "value": 2})
    except Rejected:
        pass
    else:
        raise Rejected("validator accepted the earliest-finish counterexample")
    try:
        verify(by_name["d.strings.overlap"], {
            "status": "ok", "matches": [[[True, 1, 4], [3, 3, 6]], [[0, 0, 3], [2, 2, 5]], []],
        })
    except Rejected:
        pass
    else:
        raise Rejected("validator accepted a boolean as a text position")
    print(f"Self-check passed for {len(cases)} independent fixtures across {len(EXPECTED)} families.")


def run(script, cases):
    payload = "".join(encode(case.request()) + "\n" for case in cases)
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    try:
        completed = subprocess.run(
            [sys.executable, "-B", str(script)], input=payload, capture_output=True,
            encoding="utf-8", env=env, timeout=TIMEOUT_SECONDS, check=False,
        )
    except (OSError, subprocess.TimeoutExpired, UnicodeError) as error:
        print(f"Workshop subprocess failed: {error}", file=sys.stderr)
        return 1
    if completed.returncode:
        print(f"Workshop exited {completed.returncode}.\n{completed.stderr[:2000]}", file=sys.stderr)
        return 1
    replies = completed.stdout.removesuffix("\n").split("\n")
    if len(replies) != len(cases):
        print(f"Expected {len(cases)} JSON replies, received {len(replies)}.", file=sys.stderr)
        return 1

    passed = Counter()
    for case, reply in zip(cases, replies):
        try:
            verify(case, json.loads(reply, parse_constant=reject_constant))
        except (Rejected, ValueError, KeyError, TypeError, IndexError) as error:
            print(f"FAIL {case.name}: {type(error).__name__}: {error}", file=sys.stderr)
            print(encode(case.request()), file=sys.stderr)
            print(f"reply: {reply[:2000]}", file=sys.stderr)
        else:
            passed[case.family] += 1
    for family, total in sorted(Counter(case.family for case in cases).items()):
        print(f"{family}: {passed[family]}/{total}")
    total_passed = sum(passed.values())
    print(f"Total: {total_passed}/{len(cases)}")
    return int(total_passed != len(cases))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("planner", type=Path, nargs="?")
    parser.add_argument("--self-check", action="store_true", help="check the fixture bank and validators")
    parser.add_argument("--case", help="run one fixture, using its ID from the failure report")
    args = parser.parse_args()

    cases = list(development())
    if args.self_check:
        self_check(cases)
        return 0
    if args.planner is None or not args.planner.is_file():
        parser.error("supply a workshop planner Python file or use --self-check")
    if args.case is not None:
        cases = [case for case in cases if case.name == args.case]
        if not cases:
            parser.error(f"unknown fixture {args.case!r}")
    return run(args.planner.resolve(), cases)


if __name__ == "__main__":
    raise SystemExit(main())
