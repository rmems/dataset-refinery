import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
CHECKER = ROOT / "tools" / "check_sql_analytics.py"
EXPECTED = ROOT / "tests" / "fixtures" / "sql_analytics" / "expected.json"


@pytest.mark.parametrize(
    "overrides",
    [
        {},
        {"row_count": 5},
        {"missing_power_count": 0, "zero_power_count": 6},
        {"duplicate_row_count": 1},
        {"zero_power_count": 4.0},
    ],
)
def test_checks_learner_result_against_hand_counted_fixture(overrides):
    counts = json.loads(EXPECTED.read_text(encoding="utf-8"))
    result = subprocess.run(
        [sys.executable, str(CHECKER)],
        input=json.dumps(counts | overrides),
        text=True,
        capture_output=True,
        check=False,
    )
    assert result.returncode == bool(overrides)
    if overrides:
        assert next(iter(overrides)) in result.stderr
