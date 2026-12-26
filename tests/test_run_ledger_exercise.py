import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests" / "fixtures" / "run_ledger"
CHECKER = ROOT / "tools" / "check_run_ledger_exercise.py"


def test_expected_counts_reconcile_against_fixture_input():
    scenario = json.loads((FIXTURES / "scenario.v1.json").read_bytes())
    expected = json.loads((FIXTURES / "expected.v1.json").read_bytes())
    assert scenario["version"] == "run-ledger-exercise/v1"
    assert expected.keys() == {attempt["id"] for attempt in scenario["attempts"]}
    total = sum(len(rows) for rows in scenario["inputs"].values())
    for row in expected.values():
        counts = row["counts"]
        if counts is not None:
            assert counts["input"] == total == counts["accepted"] + counts["rejected"]


@pytest.mark.parametrize(
    ("attempt", "override"),
    [
        ("initial", {}),
        ("unchanged", {"committed_batch_count": 2}),
        ("new-version", {"outcome": "reused"}),
        ("initial", {"counts": {"input": 3, "accepted": 2, "rejected": 0}}),
        ("incomplete", {"active_batch": "incomplete"}),
    ],
)
def test_checker_compares_results_with_independent_expectations(attempt, override):
    observed = json.loads((FIXTURES / "expected.v1.json").read_bytes())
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
