#!/usr/bin/env python3
"""Read-only validator for the MIZAN documentation workspace.

The validator inspects Markdown files, metadata, links, anchors, folder
inventory, and Change History. It never edits documentation and never infers
Project Owner approval.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Iterable
from urllib.parse import unquote

EXPECTED_FOLDERS = (
    "01-business",
    "02-domain",
    "03-product",
    "04-architecture",
    "05-data-architecture",
    "06-technical-design",
    "07-reliability-security",
    "08-testing",
    "09-decisions",
    "10-delivery",
)

STATUS_FIELDS = (
    "Document Status",
    "Approval State",
    "Approval Authority",
    "Last Updated",
)

KNOWN_DOCUMENT_STATUSES = {
    "Planned",
    "In Progress",
    "Draft",
    "Under Review",
    "Approved",
    "Superseded",
    # Compatibility label used by the current documentation set.
    "Draft / Pending Review",
}

KNOWN_APPROVAL_STATES = {"Approved", "Pending Review"}

FIELD_RE = re.compile(
    r"^\|\s*\*\*(?P<field>[^*]+)\*\*\s*\|\s*(?P<value>[^|]*?)\s*\|\s*$",
    re.MULTILINE,
)
DATE_ROW_RE = re.compile(r"^\|\s*`?(?P<date>\d{4}-\d{2}-\d{2})`?\s*\|")
HEADING_RE = re.compile(r"^(?P<hashes>#{1,6})\s+(?P<title>.*?)\s*$", re.MULTILINE)
LINK_CLOSE_RE = re.compile(r"\]\(")
FENCE_RE = re.compile(r"^\s*```")
OWNER_AUTHOR = "project owner"


def _relative(path: Path, root: Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()


def _strip_code(value: str) -> str:
    return value.strip().strip("`").strip()


def _heading_slug(title: str) -> str:
    """Approximate the GitHub-style slug used by local Markdown anchors.

    This is an approximation, not a full GitHub Markdown implementation.
    It handles the formats used in this repository: inline code, links,
    emphasis markers, inline HTML tags, and trailing closing hashes.
    """
    title = re.sub(r"\s+#+\s*$", "", title.strip())
    title = re.sub(r"!\[([^\]]*)\]\([^)]*\)", "", title)
    title = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", title)
    title = re.sub(r"`([^`]*)`", r"\1", title)
    title = re.sub(r"<[^>]+>", "", title)
    title = re.sub(r"[*~]", "", title)
    title = title.strip().lower()
    title = re.sub(r"[^\w\s-]", "", title)
    title = re.sub(r"\s+", "-", title)
    return title


def _iter_headings(text: str) -> Iterable[str]:
    """Yield heading titles that are not inside fenced code blocks."""
    in_fence = False
    for line in text.splitlines():
        if FENCE_RE.match(line):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        match = HEADING_RE.match(line)
        if match:
            yield match.group("title")


def _heading_slugs(text: str) -> set[str]:
    """Return the anchor slugs for a document, with duplicate suffixes.

    A repeated heading slug gets `-1`, `-2`, and so on, as GitHub anchors do.
    """
    slugs: set[str] = set()
    seen: Counter[str] = Counter()
    for title in _iter_headings(text):
        base = _heading_slug(title)
        if not base:
            continue
        if base in seen:
            seen[base] += 1
            candidate = f"{base}-{seen[base] - 1}"
            suffix = seen[base] - 1
            while candidate in slugs:
                suffix += 1
                seen[base] = suffix + 1
                candidate = f"{base}-{suffix}"
            slugs.add(candidate)
        else:
            seen[base] = 1
            slugs.add(base)
    return slugs


def _extract_destination(line: str, start: int) -> tuple[str | None, int]:
    """Return the destination text of a link starting after `](`.

    Balanced parentheses inside the destination, for example
    `file_(draft).md`, are kept as part of the destination.
    """
    depth = 1
    index = start
    while index < len(line):
        char = line[index]
        if char == "(":
            depth += 1
        elif char == ")":
            depth -= 1
            if depth == 0:
                return line[start:index], index + 1
        index += 1
    return None, start


def _iter_links(text: str) -> Iterable[tuple[int, str]]:
    """Yield (line number, raw target) for Markdown links outside fences."""
    in_fence = False
    for line_number, line in enumerate(text.splitlines(), 1):
        if FENCE_RE.match(line):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        # Inline code often shows example syntax; do not treat it as a link.
        cleaned = re.sub(r"`[^`]*`", "", line)
        position = 0
        while True:
            match = LINK_CLOSE_RE.search(cleaned, position)
            if match is None:
                break
            close_index = match.start()
            open_index = cleaned.rfind("[", 0, close_index)
            if open_index < 0:
                position = match.end()
                continue
            if open_index > 0 and cleaned[open_index - 1] == "!":
                position = match.end()
                continue
            raw, end = _extract_destination(cleaned, match.end())
            position = max(end, match.end())
            if raw is None:
                continue
            target = raw.strip()
            if target.startswith("<") and ">" in target:
                target = target[1:target.index(">")].strip()
            elif ' "' in target:
                # Drop an optional Markdown title: (path "title").
                target = target.split(' "', 1)[0].strip()
            yield line_number, target


def _resolve_target(source: Path, target: str) -> tuple[Path | None, str | None]:
    if not target:
        return None, None
    if target.startswith(("http://", "https://", "mailto:", "tel:", "data:")):
        return None, None
    if target.startswith("#"):
        return source, unquote(target[1:])
    if "#" in target:
        path_text, anchor = target.split("#", 1)
        anchor = unquote(anchor)
    else:
        path_text, anchor = target, None
    path_text = unquote(path_text)
    if not path_text:
        return source, anchor
    destination = Path(path_text)
    if not destination.is_absolute():
        destination = source.parent / destination
    return destination.resolve(strict=False), anchor


def _parse_metadata(text: str) -> dict[str, tuple[str, int]]:
    result: dict[str, tuple[str, int]] = {}
    for match in FIELD_RE.finditer(text):
        field = match.group("field").strip()
        if field in STATUS_FIELDS and field not in result:
            line = text.count("\n", 0, match.start()) + 1
            result[field] = (_strip_code(match.group("value")), line)
    return result


def _change_history_heading(text: str) -> re.Match[str] | None:
    for match in HEADING_RE.finditer(text):
        if "change history" in match.group("title").strip().lower():
            return match
    return None


def _change_history_rows(text: str, heading: re.Match[str]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    start_line = text.count("\n", 0, heading.end()) + 1
    for offset, line in enumerate(text[heading.end():].splitlines(), start_line):
        stripped = line.strip()
        if not DATE_ROW_RE.match(stripped):
            continue
        cells = [cell.strip().strip("`").strip() for cell in stripped.strip("|").split("|")]
        if len(cells) < 4:
            continue
        author = cells[2].strip()
        author_key = re.sub(r"[*_`]", "", author).strip().lower()
        author_key = re.sub(r"\s+", " ", author_key)
        rows.append(
            {
                "line": offset,
                "date": cells[0],
                "status": cells[1],
                "author": author,
                "author_key": author_key,
                "summary": " | ".join(cells[3:]),
            }
        )
    return rows


def _issue(
    severity: str,
    code: str,
    message: str,
    path: str,
    line: int | None = None,
) -> dict[str, Any]:
    issue: dict[str, Any] = {
        "severity": severity,
        "code": code,
        "path": path,
        "message": message,
    }
    if line is not None:
        issue["line"] = line
    return issue


def validate(docs_root: Path, index_path: Path | None = None) -> dict[str, Any]:
    """Validate a documentation tree and return a deterministic report."""
    docs_root = docs_root.resolve()
    index_path = (index_path or docs_root / "DOCUMENTATION_INDEX.md").resolve()
    if not docs_root.is_dir():
        raise FileNotFoundError(f"documentation root not found: {docs_root}")
    if not index_path.is_file():
        raise FileNotFoundError(f"documentation index not found: {index_path}")

    files = sorted(docs_root.rglob("*.md"))
    relative_files = [_relative(path, docs_root) for path in files]
    issues: list[dict[str, Any]] = []

    # Folder inventory.
    actual_folders = sorted(
        path.name for path in docs_root.iterdir() if path.is_dir() and not path.name.startswith(".")
    )
    missing_folders = sorted(set(EXPECTED_FOLDERS) - set(actual_folders))
    unexpected_folders = sorted(set(actual_folders) - set(EXPECTED_FOLDERS))
    empty_folders: list[str] = []
    for folder in actual_folders:
        folder_path = docs_root / folder
        if not any(path.is_file() for path in folder_path.rglob("*")):
            empty_folders.append(folder)
    for folder in missing_folders:
        issues.append(_issue("error", "folder.missing", f"Expected folder is missing: {folder}/", folder))
    for folder in unexpected_folders:
        issues.append(_issue("error", "folder.unexpected", f"Unexpected top-level folder: {folder}/", folder))
    for folder in empty_folders:
        issues.append(_issue("warning", "folder.empty", f"Folder contains no files: {folder}/", folder))

    by_folder: dict[str, dict[str, Any]] = {}
    for folder in actual_folders:
        folder_files = [
            _relative(path, docs_root)
            for path in files
            if path.parent == docs_root / folder or (docs_root / folder) in path.parents
        ]
        by_folder[folder] = {
            "file_count": len(folder_files),
            "files": folder_files,
            "empty": folder in empty_folders,
        }

    # Index coverage.
    index_text = index_path.read_text(encoding="utf-8")
    index_links: list[tuple[int, str]] = []
    index_targets: set[Path] = set()
    for line_number, target in _iter_links(index_text):
        destination, _anchor = _resolve_target(index_path, target)
        if destination is None:
            continue
        if destination.suffix.lower() != ".md":
            continue
        index_links.append((line_number, target))
        index_targets.add(destination)
    actual_resolved = {path.resolve() for path in files}
    files_not_in_index = sorted(
        relative
        for relative, path in zip(relative_files, files)
        if path.resolve() != index_path and path.resolve() not in index_targets
    )
    index_missing_targets = sorted(
        {
            target
            for _line, target in index_links
            if _resolve_target(index_path, target)[0] not in actual_resolved
        }
    )
    for relative in files_not_in_index:
        issues.append(
            _issue(
                "error",
                "inventory.file_not_indexed",
                "Markdown file is not linked from DOCUMENTATION_INDEX.md.",
                relative,
            )
        )
    for target in index_missing_targets:
        issues.append(
            _issue(
                "error",
                "inventory.index_target_missing",
                f"Index link target does not exist: {target}",
                _relative(index_path, docs_root),
            )
        )

    # Links and anchors across the documentation tree.
    link_count = 0
    broken_links: list[dict[str, Any]] = []
    broken_anchors: list[dict[str, Any]] = []
    anchor_cache: dict[Path, set[str]] = {}
    for path in files:
        text = path.read_text(encoding="utf-8")
        for line_number, target in _iter_links(text):
            destination, anchor = _resolve_target(path, target)
            if destination is None:
                continue
            link_count += 1
            if not destination.exists():
                broken_links.append(
                    {"path": _relative(path, docs_root), "line": line_number, "target": target}
                )
                continue
            if anchor and destination.suffix.lower() == ".md":
                if destination not in anchor_cache:
                    anchor_cache[destination] = _heading_slugs(destination.read_text(encoding="utf-8"))
                if anchor not in anchor_cache[destination]:
                    broken_anchors.append(
                        {"path": _relative(path, docs_root), "line": line_number, "target": target}
                    )
    for item in broken_links:
        issues.append(
            _issue(
                "error",
                "link.broken",
                f"Relative link target does not exist: {item['target']}",
                item["path"],
                item["line"],
            )
        )
    for item in broken_anchors:
        issues.append(
            _issue(
                "error",
                "link.broken_anchor",
                f"Local anchor does not exist: {item['target']}",
                item["path"],
                item["line"],
            )
        )

    # Metadata and Change History.
    metadata_files: list[dict[str, Any]] = []
    status_counts: Counter[str] = Counter()
    approval_state_counts: Counter[str] = Counter()
    missing_sections: list[str] = []
    historical_approval_rows: list[dict[str, Any]] = []
    non_owner_approval_claims: list[dict[str, Any]] = []
    metadata_history_conflicts: list[dict[str, Any]] = []
    proposed_marker_files: list[dict[str, Any]] = []
    proposed_mention_files: list[dict[str, Any]] = []

    for path in files:
        relative = _relative(path, docs_root)
        text = path.read_text(encoding="utf-8")
        metadata = _parse_metadata(text)
        status_value = metadata.get("Document Status", (None, None))[0]
        approval_value = metadata.get("Approval State", (None, None))[0]
        authority_value = metadata.get("Approval Authority", (None, None))[0]

        if status_value is None:
            issues.append(
                _issue("error", "metadata.missing_document_status", "Missing Document Status.", relative)
            )
        else:
            status_counts[status_value] += 1
            if status_value not in KNOWN_DOCUMENT_STATUSES:
                issues.append(
                    _issue(
                        "error",
                        "metadata.invalid_document_status",
                        f"Unknown Document Status: {status_value}",
                        relative,
                        metadata["Document Status"][1],
                    )
                )
        if approval_value is None:
            issues.append(
                _issue(
                    "warning",
                    "metadata.missing_approval_state",
                    "Missing optional Approval State field.",
                    relative,
                )
            )
        else:
            approval_state_counts[approval_value] += 1
            if approval_value not in KNOWN_APPROVAL_STATES:
                issues.append(
                    _issue(
                        "error",
                        "metadata.invalid_approval_state",
                        f"Unknown Approval State: {approval_value}",
                        relative,
                        metadata["Approval State"][1],
                    )
                )
        if authority_value is None:
            issues.append(
                _issue(
                    "warning",
                    "metadata.missing_approval_authority",
                    "Missing optional Approval Authority field.",
                    relative,
                )
            )
        if "Last Updated" not in metadata:
            issues.append(
                _issue(
                    "warning",
                    "metadata.missing_last_updated",
                    "Missing optional Last Updated field.",
                    relative,
                )
            )

        if status_value == "Approved" and approval_value and approval_value != "Approved":
            issues.append(
                _issue(
                    "error",
                    "metadata.invalid_combination",
                    f"Document Status Approved cannot have Approval State {approval_value}.",
                    relative,
                    metadata.get("Approval State", (None, None))[1],
                )
            )
        if status_value in {"Draft", "Draft / Pending Review", "Under Review", "In Progress", "Planned"} and approval_value == "Approved":
            issues.append(
                _issue(
                    "error",
                    "metadata.invalid_combination",
                    f"Document Status {status_value} cannot have Approval State Approved.",
                    relative,
                    metadata.get("Approval State", (None, None))[1],
                )
            )

        heading = _change_history_heading(text)
        if heading is None:
            missing_sections.append(relative)
            issues.append(
                _issue("error", "change_history.missing_section", "Missing Change History section.", relative)
            )
        else:
            rows = _change_history_rows(text, heading)
            owner_indexes: list[int] = []
            for index, row in enumerate(rows):
                is_approved = row["status"].startswith("Approved")
                if not is_approved:
                    continue
                if row["author_key"] == OWNER_AUTHOR:
                    owner_indexes.append(index)
                    historical_approval_rows.append(
                        {
                            "path": relative,
                            "line": row["line"],
                            "date": row["date"],
                            "status": row["status"],
                            "author": row["author"],
                        }
                    )
                else:
                    non_owner_approval_claims.append(
                        {
                            "path": relative,
                            "line": row["line"],
                            "date": row["date"],
                            "status": row["status"],
                            "author": row["author"],
                        }
                    )
            if owner_indexes and status_value != "Approved":
                last_owner_index = owner_indexes[-1]
                owner_row = rows[last_owner_index]
                later_rows = rows[last_owner_index + 1 :]
                if later_rows:
                    # The approval names an earlier revision. A later row, by
                    # any author, starts a new revision that it does not cover.
                    later = later_rows[0]
                    item = {
                        "kind": "owner_approval_before_later_revision",
                        "path": relative,
                        "line": owner_row["line"],
                        "approval_date": owner_row["date"],
                        "approval_line": owner_row["line"],
                        "later_revision_date": later["date"],
                        "later_revision_line": later["line"],
                        "later_revision_author": later["author"],
                        "metadata_status": status_value,
                    }
                    metadata_history_conflicts.append(item)
                    issues.append(
                        _issue(
                            "warning",
                            "change_history.approval_before_later_revision",
                            f"Project Owner approval row on {owner_row['date']} is followed by a later revision row on {later['date']}, while file metadata is {status_value}. The approval covers an earlier revision only. Preserve and review; the validator does not infer approval of the current revision.",
                            relative,
                            owner_row["line"],
                        )
                    )
                else:
                    item = {
                        "kind": "owner_approval_against_pending_metadata",
                        "path": relative,
                        "line": owner_row["line"],
                        "approval_date": owner_row["date"],
                        "metadata_status": status_value,
                    }
                    metadata_history_conflicts.append(item)
                    issues.append(
                        _issue(
                            "warning",
                            "change_history.approval_metadata_conflict",
                            f"Latest Change History row is a Project Owner approval row on {owner_row['date']}, while file metadata is {status_value}. Preserve and review; the validator does not infer approval of the current revision.",
                            relative,
                            owner_row["line"],
                        )
                    )

        proposed_markers = text.count("[Proposed Decision]")
        proposed_mentions = len(re.findall(r"\bProposed\b", text))
        if proposed_markers:
            proposed_marker_files.append({"path": relative, "count": proposed_markers})
        if proposed_mentions:
            proposed_mention_files.append({"path": relative, "count": proposed_mentions})

        metadata_files.append(
            {
                "path": relative,
                "document_status": status_value,
                "approval_state": approval_value,
                "approval_authority": authority_value,
                "last_updated": metadata.get("Last Updated", (None, None))[0],
            }
        )

    issues.sort(key=lambda item: (item["path"], item.get("line", 0), item["severity"], item["code"]))
    error_count = sum(1 for item in issues if item["severity"] == "error")
    warning_count = sum(1 for item in issues if item["severity"] == "warning")

    return {
        "schema_version": 1,
        "docs_root": str(docs_root),
        "index": _relative(index_path, docs_root),
        "summary": {
            "markdown_files": len(files),
            "expected_folders": len(EXPECTED_FOLDERS),
            "actual_folders": len(actual_folders),
            "errors": error_count,
            "warnings": warning_count,
            "exit_code": 1 if error_count else 0,
        },
        "inventory": {
            "markdown_files": relative_files,
            "by_folder": by_folder,
            "missing_folders": missing_folders,
            "unexpected_folders": unexpected_folders,
            "empty_folders": empty_folders,
            "files_not_in_index": files_not_in_index,
            "index_missing_targets": index_missing_targets,
        },
        "links": {
            "checked": link_count,
            "broken": broken_links,
            "broken_anchors": broken_anchors,
        },
        "metadata": {
            "status_counts": dict(sorted(status_counts.items())),
            "approval_state_counts": dict(sorted(approval_state_counts.items())),
            "files": metadata_files,
            "missing_change_history_sections": missing_sections,
        },
        "folder_approval": {
            "source": "Not inferred by this validator. Consult the Project Owner folder-level approval record and docs/DOCUMENTATION_GOVERNANCE.md.",
            "folders": {folder: "not_evaluated" for folder in EXPECTED_FOLDERS},
        },
        "historical_approval": {
            "note": (
                "Rows are reported as records only. Only rows whose author is exactly "
                "Project Owner count as Project Owner approval rows. Rows whose author "
                "is another role are approval claims only. No row establishes approval "
                "of the current revision."
            ),
            "project_owner_approval_rows": historical_approval_rows,
            "non_owner_approval_claims": non_owner_approval_claims,
            "metadata_history_conflicts": metadata_history_conflicts,
        },
        "proposed_decisions": {
            "note": "Mentions are reported for visibility only. They are not approvals.",
            "files_with_proposed_decision_markers": proposed_marker_files,
            "files_mentioning_proposed": proposed_mention_files,
        },
        "issues": issues,
    }


def _human_report(report: dict[str, Any]) -> str:
    summary = report["summary"]
    inventory = report["inventory"]
    metadata = report["metadata"]
    links = report["links"]
    lines: list[str] = [
        "MIZAN documentation validation",
        f"Docs root: {report['docs_root']}",
        f"Index: {report['index']}",
        f"Markdown files: {summary['markdown_files']}",
        f"Folders: {summary['actual_folders']} actual / {summary['expected_folders']} expected",
        f"Errors: {summary['errors']}",
        f"Warnings: {summary['warnings']}",
        "",
        "Folder inventory",
        f"  Missing: {', '.join(inventory['missing_folders']) or 'none'}",
        f"  Unexpected: {', '.join(inventory['unexpected_folders']) or 'none'}",
        f"  Empty: {', '.join(inventory['empty_folders']) or 'none'}",
        f"  Files not linked from index: {len(inventory['files_not_in_index'])}",
        f"  Index targets missing: {len(inventory['index_missing_targets'])}",
        "",
        "Folder approval (not inferred by validator)",
        "  Consult the Project Owner folder-level approval record; see docs/DOCUMENTATION_GOVERNANCE.md.",
        "",
        "File metadata",
        f"  Document Status: {json.dumps(metadata['status_counts'], sort_keys=True)}",
        f"  Approval State: {json.dumps(metadata['approval_state_counts'], sort_keys=True)}",
        f"  Missing Change History sections: {len(metadata['missing_change_history_sections'])}",
        "",
        "Historical approval records",
        f"  Project Owner approval rows found: {len(report['historical_approval']['project_owner_approval_rows'])}",
        f"  Approval claims by other roles: {len(report['historical_approval']['non_owner_approval_claims'])}",
        f"  Metadata/history review findings: {len(report['historical_approval']['metadata_history_conflicts'])}",
        "",
        "Proposed decisions",
        f"  Files with [Proposed Decision] markers: {len(report['proposed_decisions']['files_with_proposed_decision_markers'])}",
        f"  Files mentioning Proposed: {len(report['proposed_decisions']['files_mentioning_proposed'])}",
        "  Mentions are not approvals.",
        "",
        "Links",
        f"  Checked: {links['checked']}",
        f"  Broken: {len(links['broken'])}",
        f"  Broken anchors: {len(links['broken_anchors'])}",
        "",
        "Issues",
    ]
    if report["issues"]:
        for item in report["issues"]:
            location = item["path"]
            if "line" in item:
                location += f":{item['line']}"
            lines.append(f"  [{item['severity'].upper()}] {item['code']} {location}: {item['message']}")
    else:
        lines.append("  none")
    lines.extend(
        [
            "",
            f"Result: {'FAIL' if summary['errors'] else 'PASS (warnings only)' if summary['warnings'] else 'PASS'}",
        ]
    )
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--docs-root",
        type=Path,
        default=Path(__file__).resolve().parents[2] / "docs",
        help="Documentation root (default: repository docs/).",
    )
    parser.add_argument(
        "--index",
        type=Path,
        default=None,
        help="Index path (default: <docs-root>/DOCUMENTATION_INDEX.md).",
    )
    parser.add_argument(
        "--format",
        choices=("human", "json", "both"),
        default="human",
        help="Report format (default: human).",
    )
    args = parser.parse_args(argv)

    try:
        report = validate(args.docs_root, args.index)
    except (OSError, UnicodeError) as exc:
        print(f"validation setup error: {exc}", file=sys.stderr)
        return 2

    if args.format in {"human", "both"}:
        print(_human_report(report))
    if args.format == "both":
        print("\n--- JSON REPORT ---")
    if args.format in {"json", "both"}:
        print(json.dumps(report, indent=2, sort_keys=True))

    return 1 if report["summary"]["errors"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
