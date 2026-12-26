"""Check an offline run-ledger exercise result against hand-written expectations."""

import json
import sys
from pathlib import Path

EXPECTED = (
    Path(__file__).resolve().parents[1]
    / "tests"
    / "fixtures"
    / "run_ledger"
    / "expected.v1.json"
)


def main() -> int:
    expected = json.loads(EXPECTED.read_text(encoding="utf-8"))
    try:
        actual = json.load(sys.stdin)
    except ValueError:
        print("Expected one JSON object on stdin.", file=sys.stderr)
        return 1

    if not isinstance(actual, dict) or actual.keys() != expected.keys():
        print("Expected one result for each fixture attempt.", file=sys.stderr)
        return 1

    for attempt, outcome in expected.items():
        if json.dumps(actual[attempt], sort_keys=True) != json.dumps(
            outcome, sort_keys=True
        ):
            print(f"Result differs for attempt {attempt}.", file=sys.stderr)
            return 1

    print("All toy run-ledger outcomes match.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
