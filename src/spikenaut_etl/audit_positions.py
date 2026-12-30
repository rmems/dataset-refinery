"""Read-only continuity check for published Clean GPU positions in file order."""

from collections.abc import Iterator
from dataclasses import dataclass
from itertools import islice
from pathlib import Path

from pydantic import ConfigDict, TypeAdapter, ValidationError

from .schemas import CLEAN_COLUMNS

# The legacy cleaner can retain a varying sensor with individual null readings.
# Keep this tolerance local to the audit.
_GPU_ROW = TypeAdapter(
    dict[str, int | float | None], config=ConfigDict(strict=True, allow_inf_nan=False)
)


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
    columns: frozenset[str] | None = None
    with path.open("rb") as source:
        lines = enumerate(source, start=1)
        # Grow each chunk from actual lines, without reserving chunk_size slots.
        while chunk := tuple(islice(lines, chunk_size)):
            for line_number, line in chunk:
                if not line.strip():
                    continue
                try:
                    row = _GPU_ROW.validate_json(line)
                except ValidationError as exc:
                    raise ValueError(
                        f"{path.name}:{line_number}: invalid Clean GPU row"
                    ) from exc
                # Constant sensors are dropped for the whole file by the cleaner.
                if columns is None:
                    columns = frozenset(row)
                if (
                    "row_index" not in columns
                    or len(columns) < 2
                    or not columns <= CLEAN_COLUMNS["neuromorphic_data"]
                    or row.keys() != columns
                ):
                    raise ValueError(
                        f"{path.name}:{line_number}: invalid Clean GPU columns"
                    )
                index = row["row_index"]
                if type(index) is not int or index < 0:
                    raise ValueError(f"{path.name}:{line_number}: invalid row_index")
                yield index


def audit_positions(vault: Path, *, chunk_size: int) -> PositionAudit:
    """Count adjacent transitions, keeping only the first example of each defect.

    Only forward jumps add skipped positions. A decrease starts the next
    comparison at the lower index, so skips can include previously seen positions.
    """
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
