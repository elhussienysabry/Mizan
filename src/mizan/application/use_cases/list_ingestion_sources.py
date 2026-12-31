"""List permitted ingestion source directories under the configured root.

The listing never follows links outside the root and never returns absolute
filesystem paths. It does not ingest files.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

MAX_SOURCE_DIRECTORIES = 200
MAX_PREVIEW_FILES = 20
MAX_WALK_DEPTH = 4


class IngestionSourceQueryError(RuntimeError):
    """Raised when permitted ingestion sources cannot be listed safely."""

    def __init__(self, message: str, *, stage: str) -> None:
        super().__init__(message)
        self.stage = stage


@dataclass(frozen=True)
class IngestionSourceDirectory:
    """One selectable directory under the configured ingestion root."""

    relative_path: str
    file_count: int
    file_names: tuple[str, ...]


def _safe_relative(root: Path, candidate: Path) -> str | None:
    try:
        resolved = candidate.resolve()
        relative = resolved.relative_to(root)
    except (OSError, ValueError):
        return None
    if not resolved.is_dir():
        return None
    text = relative.as_posix()
    return "." if text == "." else text


def list_ingestion_source_directories(root: Path) -> tuple[IngestionSourceDirectory, ...]:
    """Return directories under root that contain at least one visible file."""
    try:
        resolved_root = root.expanduser().resolve()
    except OSError as exc:
        raise IngestionSourceQueryError(
            "the configured ingestion root could not be read",
            stage="query",
        ) from exc
    if not resolved_root.is_dir():
        raise IngestionSourceQueryError(
            "the configured ingestion root is not a directory",
            stage="configuration",
        )

    found: list[IngestionSourceDirectory] = []
    stack: list[tuple[Path, int]] = [(resolved_root, 0)]
    while stack and len(found) < MAX_SOURCE_DIRECTORIES:
        current, depth = stack.pop()
        relative = _safe_relative(resolved_root, current)
        if relative is None:
            continue
        try:
            entries = list(current.iterdir())
        except OSError:
            continue
        files: list[str] = []
        for entry in entries:
            name = entry.name
            if name.startswith("."):
                continue
            try:
                if entry.is_symlink():
                    continue
                if entry.is_file():
                    files.append(name)
                elif entry.is_dir() and depth < MAX_WALK_DEPTH:
                    stack.append((entry, depth + 1))
            except OSError:
                continue
        if files:
            files.sort()
            found.append(
                IngestionSourceDirectory(
                    relative_path=relative,
                    file_count=len(files),
                    file_names=tuple(files[:MAX_PREVIEW_FILES]),
                )
            )
    found.sort(key=lambda item: (item.relative_path != ".", item.relative_path))
    return tuple(found)
