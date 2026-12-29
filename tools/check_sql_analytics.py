"""Compare learner-produced JSON counts with the hand-counted toy fixture."""

import json
import sys
from pathlib import Path

EXPECTED = (
    Path(__file__).resolve().parents[1]
    / "tests"
    / "fixtures"
    / "sql_analytics"
    / "expected.json"
)


def _unique_fields(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON field.")
        result[key] = value
    return result


def main() -> int:
    expected = json.loads(EXPECTED.read_text(encoding="utf-8"))
    try:
        actual = json.load(sys.stdin, object_pairs_hook=_unique_fields)
    except ValueError:
        print("Expected one JSON object with unique keys on stdin.", file=sys.stderr)
        return 1

    if not isinstance(actual, dict) or actual.keys() != expected.keys():
        print(f"Expected exactly these fields: {', '.join(expected)}.", file=sys.stderr)
        return 1

    for field, count in expected.items():
        if type(actual[field]) is not int or actual[field] != count:
            print(
                f"{field}: expected integer {count}, got {actual[field]!r}.",
                file=sys.stderr,
            )
            return 1

    print("All toy telemetry counts match.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
