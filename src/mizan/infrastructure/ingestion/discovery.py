"""Discovery of supplied source files.

Discovery is read-only and deterministic. Supplied files with an unrecognized
name are still reported as discovered files; they are never silently skipped.
"""

from __future__ import annotations

from pathlib import Path

from mizan.infrastructure.ingestion import codes
from mizan.infrastructure.ingestion.models import (
    DiscoveredFile,
    DiscoveryResult,
    IngestionIssue,
    ProcessingStage,
)
from mizan.infrastructure.ingestion.schemas import REQUIRED_SOURCE_FILES, SCHEMA_BY_FILE


def discover_source_files(source_directory: str | Path) -> DiscoveryResult:
    """Discover files in one source directory without modifying the directory."""
    root = Path(source_directory)
    issues: list[IngestionIssue] = []
    files: list[DiscoveredFile] = []
    missing_expected: tuple[str, ...] = ()

    if not root.exists():
        issues.append(
            IngestionIssue(
                code=codes.CODE_SOURCE_DIRECTORY_NOT_FOUND,
                message=f"source directory does not exist: {root}",
                stage=ProcessingStage.INPUT_HANDLING,
            )
        )
        return DiscoveryResult(
            source_directory=root,
            files=(),
            missing_expected_files=missing_expected,
            issues=tuple(issues),
        )

    if not root.is_dir():
        issues.append(
            IngestionIssue(
                code=codes.CODE_SOURCE_NOT_DIRECTORY,
                message=f"source path is not a directory: {root}",
                stage=ProcessingStage.INPUT_HANDLING,
            )
        )
        return DiscoveryResult(
            source_directory=root,
            files=(),
            missing_expected_files=missing_expected,
            issues=tuple(issues),
        )

    try:
        entries = sorted(root.iterdir(), key=lambda entry: entry.name)
    except OSError as exc:
        issues.append(
            IngestionIssue(
                code=codes.CODE_SOURCE_DIRECTORY_UNREADABLE,
                message=f"source directory cannot be listed: {exc}",
                stage=ProcessingStage.INPUT_HANDLING,
            )
        )
        return DiscoveryResult(
            source_directory=root,
            files=(),
            missing_expected_files=missing_expected,
            issues=tuple(issues),
        )

    for entry in entries:
        if entry.is_dir():
            continue
        files.append(
            DiscoveredFile(
                path=entry,
                file_name=entry.name,
                schema=SCHEMA_BY_FILE.get(entry.name),
            )
        )

    present_names = {entry.file_name for entry in files}
    missing = tuple(name for name in REQUIRED_SOURCE_FILES if name not in present_names)
    missing_expected = missing
    for file_name in missing:
        issues.append(
            IngestionIssue(
                code=codes.CODE_MISSING_EXPECTED_FILE,
                message=f"expected source file was not supplied: {file_name}",
                stage=ProcessingStage.INPUT_HANDLING,
                file_name=file_name,
            )
        )

    return DiscoveryResult(
        source_directory=root,
        files=tuple(files),
        missing_expected_files=missing_expected,
        issues=tuple(issues),
    )


__all__ = ["discover_source_files"]
