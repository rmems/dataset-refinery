"""Exercise the read-only CLI against a tiny synthetic Vault."""

import json
import sys
from pathlib import Path

import pytest

from spikenaut_etl.cli import main
from spikenaut_etl.pipeline import write_jsonl

SENSORS = {
    "vddcr_gfx_v": 0.8,
    "vram_temp_c": 43.0,
    "gpu_temp_c": 35.0,
    "power_w": 31.5,
    "gpu_clock_mhz": 1200.0,
    "mem_clock_mhz": 7000.0,
    "clock_mhz": 1200.0,
    "fan_speed_pct": 21.0,
    "mem_util_pct": 3.0,
    "qubic_tick_trace": 0.3,
    "qubic_tick_rate": 1.2,
    "qubic_epoch_progress": 0.6,
}


@pytest.fixture
def vault(tmp_path: Path) -> Path:
    root = tmp_path / "Vault"
    data = root / "full_data"
    data.mkdir(parents=True)
    (data / "node_sync_harvest.jsonl").write_bytes(
        b'{"timestamp":null,"blockchain":"qubic","block_height":123}\n'
    )
    return root


def _write_gpu(vault, positions):
    gpu = vault / "full_data" / "neuromorphic_data.jsonl"
    with gpu.open("w", encoding="utf-8") as source:
        for index in positions:
            print(json.dumps(dict(SENSORS, row_index=index)), file=source)


def _snapshot(root):
    return {p: p.read_bytes() for p in root.rglob("*") if p.is_file()}


@pytest.mark.parametrize("fan", ["original", "missing", "constant"])
def test_audit_accepts_cleaner_output(vault, capsys, fan):
    fixture = Path(__file__).parent / "fixtures" / "neuromorphic_data.jsonl"
    rows = [json.loads(line) for line in fixture.read_bytes().splitlines()]
    if fan == "missing":
        del rows[1]["telemetry"]["fan_speed_pct"]
    elif fan == "constant":
        for row in rows:
            row["telemetry"]["fan_speed_pct"] = 21.0
    raw = vault.parent / "raw"
    write_jsonl(rows, raw / fixture.name)
    args = [
        "clean",
        "--input",
        str(raw),
        "--only",
        "neuromorphic_data",
        "--output",
        str(vault),
        "--reports",
        str(vault.parent / "reports"),
    ]
    assert main(args) == 0
    capsys.readouterr()
    before = _snapshot(vault)
    published = before[vault / "full_data" / fixture.name]
    if fan == "missing":
        assert json.loads(published.splitlines()[1])["fan_speed_pct"] is None
    elif fan == "constant":
        assert b'"fan_speed_pct"' not in published
    assert main(["audit-positions", "--input", str(vault)]) == 0
    assert json.loads(capsys.readouterr().out)["rows"] == len(rows)
    assert _snapshot(vault) == before


def test_large_chunk_with_short_input(vault, capsys):
    _write_gpu(vault, [30, 31])
    args = ["audit-positions", "--input", str(vault), "--chunk-size", str(sys.maxsize)]
    assert main(args) == 0
    assert json.loads(capsys.readouterr().out)["rows"] == 2


@pytest.mark.parametrize(
    ("positions", "defects"),
    [
        ([30, 31, 32, 33], {}),
        ([30, 31, 35, 36], {"gaps": 1, "skipped_positions": 3, "first_gap": [31, 35]}),
        ([30, 31, 31, 32], {"duplicates": 1, "first_duplicate": [31, 31]}),
        ([30, 31, 29, 30], {"decreases": 1, "first_decrease": [31, 29]}),
        (
            [0, 2, 2, 1, 5],
            {
                "gaps": 2,
                "skipped_positions": 4,
                "first_gap": [0, 2],
                "duplicates": 1,
                "first_duplicate": [2, 2],
                "decreases": 1,
                "first_decrease": [2, 1],
            },
        ),
    ],
)
def test_positions_are_chunk_independent_and_read_only(vault, capsys, positions, defects):
    _write_gpu(vault, positions)
    before = _snapshot(vault)
    expected = {
        "rows": len(positions),
        "start_index": positions[0],
        "gaps": 0,
        "skipped_positions": 0,
        "duplicates": 0,
        "decreases": 0,
        "first_gap": None,
        "first_duplicate": None,
        "first_decrease": None,
        **defects,
    }
    outputs = set()
    for size in (1, 2, 3, 16):
        for _ in range(2):
            args = ["audit-positions", "--input", str(vault), "--chunk-size", str(size)]
            assert main(args) == int(bool(defects))
            result = capsys.readouterr()
            assert not result.err
            assert json.loads(result.out) == expected
            outputs.add(result.out)
            assert _snapshot(vault) == before
    assert len(outputs) == 1


@pytest.mark.parametrize("position", [None, False, "31", 31.0, 31.5, -1])
def test_invalid_position_is_never_replaced_or_skipped(vault, capsys, position):
    _write_gpu(vault, [30, position, 32])
    assert main(["audit-positions", "--input", str(vault)]) == 1
    result = capsys.readouterr()
    assert not result.out
    assert "neuromorphic_data.jsonl:2:" in result.err


@pytest.mark.parametrize(
    "rows",
    [
        [{"row_index": 30, "power_w": "31"}],
        [{"row_index": 30, "power_w": 31, "timestamp": None}],
        [{"row_index": 30}],
        [{"power_w": 31, "gpu_temp_c": 35}],
        [{"row_index": 30, "power_w": 31}, {"row_index": 31, "gpu_temp_c": 35}],
    ],
)
def test_invalid_gpu_shape_or_sensor_fails(vault, capsys, rows):
    write_jsonl(rows, vault / "full_data" / "neuromorphic_data.jsonl")
    assert main(["audit-positions", "--input", str(vault)]) == 1
    assert "invalid Clean GPU" in capsys.readouterr().err


@pytest.mark.parametrize("size, error", [("0", "chunk size"), ("1", "no Clean GPU rows")])
def test_empty_input_and_invalid_chunk_size_fail(vault, capsys, size, error):
    _write_gpu(vault, [])
    assert main(["audit-positions", "--input", str(vault), "--chunk-size", size]) == 1
    result = capsys.readouterr()
    assert not result.out
    assert error in result.err
