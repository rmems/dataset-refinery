import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests" / "fixtures" / "run_ledger"
CHECKER = ROOT / "tools" / "check_run_ledger_exercise.py"


@pytest.fixture
def independently_expected_results():
    scenario = json.loads((FIXTURES / "scenario.v1.json").read_bytes())
    readings = [reading for rows in scenario["inputs"].values() for reading in rows]
    counts = {
        "input": len(readings),
        "accepted": sum(reading is not None for reading in readings),
        "rejected": sum(reading is None for reading in readings),
    }
    # Hand-written ledger outcomes for the four exercise attempts.
    outcomes = {
        "initial": ("committed", counts, "initial", 1),
        "unchanged": ("reused", None, "initial", 1),
        "new-version": ("committed", counts, "new-version", 2),
        "incomplete": ("incomplete", counts, "new-version", 2),
    }
    assert scenario["version"] == "run-ledger-exercise/v1"
    assert outcomes.keys() == {attempt["id"] for attempt in scenario["attempts"]}
    fields = ("outcome", "counts", "active_batch", "committed_batch_count")
    return {
        attempt: dict(zip(fields, values, strict=True))
        for attempt, values in outcomes.items()
    }


@pytest.mark.parametrize(
    ("attempt", "override"),
    [
        ("initial", {}),
        ("unchanged", {"committed_batch_count": 2}),
        ("new-version", {"outcome": "reused"}),
        ("initial", {"counts": {"input": 3, "accepted": 1, "rejected": 2}}),
        ("incomplete", {"active_batch": "incomplete"}),
    ],
)
def test_checker_compares_results_with_independent_expectations(
    attempt, override, independently_expected_results
):
    observed = independently_expected_results
    observed[attempt].update(override)
    result = subprocess.run(
        [sys.executable, str(CHECKER)],
        input=json.dumps(observed),
        text=True,
        capture_output=True,
        check=False,
    )
    assert result.returncode == (1 if override else 0)
    if override:
        assert attempt in result.stderr
