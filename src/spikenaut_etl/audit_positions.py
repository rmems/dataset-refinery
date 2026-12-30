"""Read-only continuity check for published Clean GPU positions in file order."""

from collections.abc import Iterator
from dataclasses import dataclass
from itertools import batched
from pathlib import Path

from pydantic import ValidationError

from .schemas import CleanGpuTelemetry


@dataclass
class PositionAudit:
    rows: int = 0
    start_index: int | None = None
    gaps: int = 0
    skipped_positions: int = 0
    duplicates: int = 0
    decreases: int = 0
    first_gap: tuple[int, int] | None = None
    first_duplicate: tuple[int, int] | None = None
    first_decrease: tuple[int, int] | None = None


def _positions(path: Path, chunk_size: int) -> Iterator[int]:
    with path.open("rb") as source:
        for chunk in batched(enumerate(source, start=1), chunk_size, strict=False):
            for line_number, line in chunk:
                if not line.strip():
                    continue
                try:
                    row = CleanGpuTelemetry.model_validate_json(line, strict=True)
                except ValidationError as exc:
                    raise ValueError(
                        f"{path.name}:{line_number}: invalid Clean GPU row"
                    ) from exc
                if row.row_index < 0:
                    raise ValueError(f"{path.name}:{line_number}: negative row_index")
                yield row.row_index


def audit_positions(vault: Path, *, chunk_size: int) -> PositionAudit:
    """Count adjacent transitions, keeping only the first example of each defect."""
    if chunk_size < 1:
        raise ValueError("chunk size must be positive")
    path = vault / "full_data" / "neuromorphic_data.jsonl"
    report = PositionAudit()
    previous = None
    for current in _positions(path, chunk_size):
        if previous is None:
            report.start_index = current
        elif current == previous:
            report.duplicates += 1
            report.first_duplicate = report.first_duplicate or (previous, current)
        elif current < previous:
            report.decreases += 1
            report.first_decrease = report.first_decrease or (previous, current)
        elif current > previous + 1:
            report.gaps += 1
            report.skipped_positions += current - previous - 1
            report.first_gap = report.first_gap or (previous, current)
        previous = current
        report.rows += 1
    if not report.rows:
        raise ValueError(f"{path.name}: no Clean GPU rows")
    return report
