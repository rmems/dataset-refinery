"""Offline contracts for revision-pinned dataset artifact metadata."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Annotated, Literal, Self

from pydantic import (
    Field,
    StringConstraints,
    ValidationError,
    field_validator,
    model_validator,
)

from .schemas import StrictRecord

Name = Annotated[str, StringConstraints(strict=True, pattern=r"\S")]
Revision = Annotated[str, StringConstraints(strict=True, pattern=r"^[a-f0-9]{40}\z")]
Digest = Annotated[str, StringConstraints(strict=True, pattern=r"^[a-f0-9]{64}\z")]
ArtifactKey = tuple[str, str, str, str, str, str]


class RowCount(StrictRecord):
    value: Annotated[int, Field(strict=True, ge=0)]
    measured_by: Name


class CatalogArtifact(StrictRecord):
    source: Name
    dataset_id: Name
    revision: Revision
    config: Name
    split: Name
    path: Name
    sha256: Digest
    producer: Name
    artifact_schema: Name
    modality: Name
    row_count: RowCount
    license: Name | None
    upstream_rights: Literal["unknown", "research_only"]
    admission: Literal["metadata_only"]

    @field_validator("path")
    @classmethod
    def relative_artifact_path(cls, value: str) -> str:
        if any(char in value for char in ("\\", ":", "\x00")):
            raise ValueError("artifact path must be a relative POSIX path")
        if any(part in {"", ".", ".."} for part in value.split("/")):
            raise ValueError("artifact path must be a relative POSIX path")
        return value

    @property
    def identity(self) -> ArtifactKey:
        return (
            self.source,
            self.dataset_id,
            self.revision,
            self.config,
            self.split,
            self.path,
        )


class DatasetCatalog(StrictRecord):
    schema_version: Literal["dataset-catalog/v1"]
    artifacts: Annotated[tuple[CatalogArtifact, ...], Field(min_length=1)]

    @model_validator(mode="after")
    def reject_duplicate_identities(self) -> Self:
        seen: set[ArtifactKey] = set()
        for artifact in self.artifacts:
            if artifact.identity in seen:
                raise ValueError("duplicate artifact identity")
            seen.add(artifact.identity)
        return self

    def verify_replay(self, pinned: DatasetCatalog) -> None:
        """Require the same identities and metadata as a trusted catalog."""
        observed = {artifact.identity: artifact for artifact in self.artifacts}
        expected = {artifact.identity: artifact for artifact in pinned.artifacts}
        if observed.keys() != expected.keys():
            raise ValueError("artifact identities differ from pinned catalog")
        for identity, artifact in observed.items():
            baseline = expected[identity]
            if artifact.sha256 != baseline.sha256:
                raise ValueError("artifact SHA-256 differs from pinned catalog")
            if artifact != baseline:
                raise ValueError("artifact metadata differs from pinned catalog")


def _unique_json_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate catalog JSON key")
        result[key] = value
    return result


def load_catalog(path: Path) -> DatasetCatalog:
    metadata = json.loads(path.read_bytes(), object_pairs_hook=_unique_json_object)
    return DatasetCatalog.model_validate(metadata)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--replay",
        action="store_true",
        help="read [observed, trusted] catalogs from stdin",
    )
    args = parser.parse_args()
    try:
        metadata = json.load(sys.stdin.buffer, object_pairs_hook=_unique_json_object)
        if args.replay:
            if not isinstance(metadata, list) or len(metadata) != 2:
                raise ValueError("replay requires [observed, trusted] catalogs")
            observed, trusted = metadata
            catalog = DatasetCatalog.model_validate(observed)
            catalog.verify_replay(DatasetCatalog.model_validate(trusted))
        else:
            catalog = DatasetCatalog.model_validate(metadata)
    except ValidationError as exc:
        parser.exit(1, f"{exc.title}: {exc.error_count()} metadata validation error(s)\n")
    except (OSError, ValueError, RecursionError) as exc:
        parser.exit(1, f"Catalog validation failed: {exc}\n")
    print(f"Validated {len(catalog.artifacts)} metadata record(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
