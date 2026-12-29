import csv
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
CHECKER = ROOT / "tools" / "check_sql_analytics.py"
FIXTURES = ROOT / "tests" / "fixtures" / "sql_analytics"


def _run_checker(document):
    return subprocess.run(
        [sys.executable, str(CHECKER)],
        input=document,
        text=True,
        capture_output=True,
        check=False,
    )


def _count_fixture_rows():
    with (FIXTURES / "telemetry.csv").open(encoding="utf-8", newline="") as source:
        rows = list(csv.DictReader(source))
    unique_keys = {(row["session_id"], row["sample_id"]) for row in rows}
    assert len({tuple(row.values()) for row in rows}) > len(unique_keys)
    missing_count = sum(row["power_w"] == "" for row in rows)
    zero_count = sum(row["power_w"] == "0" for row in rows)
    assert missing_count != zero_count
    return {
        "row_count": len(rows),
        "missing_power_count": missing_count,
        "zero_power_count": zero_count,
        "duplicate_row_count": len(rows) - len(unique_keys),
    }


@pytest.mark.parametrize(
    "overrides",
    [
        {},
        {"row_count": 5},
        {"missing_power_count": 2, "zero_power_count": 3},
        {"duplicate_row_count": 1},
        {"zero_power_count": 2.0},
    ],
)
def test_checks_learner_result_against_hand_counted_fixture(overrides):
    result = _run_checker(json.dumps(_count_fixture_rows() | overrides))
    assert result.returncode == bool(overrides)
    if overrides:
        assert next(iter(overrides)) in result.stderr


def test_repeated_result_field_is_rejected_even_if_last_count_is_correct():
    counts = _count_fixture_rows()
    document = '{"row_count": 0, ' + json.dumps(counts)[1:]
    result = _run_checker(document)
    assert result.returncode == 1
    assert "unique keys" in result.stderr
