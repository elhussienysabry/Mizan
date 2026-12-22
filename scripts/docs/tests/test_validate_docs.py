"""Focused tests for the read-only MIZAN documentation validator."""

from __future__ import annotations

import contextlib
import hashlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import validate_docs  # noqa: E402


def document(
    status: str = "Draft",
    approval_state: str | None = "Pending Review",
    history_status: str | None = None,
    history_author: str = "Documentation / Coding Agent",
    body: str = "",
    history_rows: str | None = None,
) -> str:
    """Build a small governed document for a temporary fixture."""
    if history_status is None:
        history_status = "Approved" if status == "Approved" else "Draft / Pending Review"
        if status == "Approved":
            history_author = "Project Owner"
    if history_rows is None:
        history_rows = f"| `2026-12-22` | `{history_status}` | {history_author} | Fixture row. |\n"
    authority = "Project Owner (Approved)" if status == "Approved" else "Project Owner (Pending Review)"
    approval_row = (
        f"| **Approval State** | `{approval_state}` |\n" if approval_state is not None else ""
    )
    return (
        "# Fixture document\n\n"
        "## 1. Purpose\n\nFixture purpose.\n\n"
        "## 3. Status\n\n"
        "| Attribute | Value |\n"
        "| :--- | :--- |\n"
        f"| **Document Status** | `{status}` |\n"
        f"{approval_row}"
        f"| **Approval Authority** | {authority} |\n"
        "| **Last Updated** | `2026-12-22` |\n\n"
        f"{body}\n\n"
        "## 8. Change History\n\n"
        "| Date | Status | Author | Summary |\n"
        "| :--- | :--- | :--- | :--- |\n"
        f"{history_rows}"
    )


def make_tree(root: Path) -> Path:
    """Create a minimal valid ten-folder documentation tree."""
    docs = root / "docs"
    docs.mkdir(parents=True)
    for folder in validate_docs.EXPECTED_FOLDERS:
        (docs / folder).mkdir()
        (docs / folder / "doc.md").write_text(document(), encoding="utf-8")
    links = "\n".join(f"- [{folder}]({folder}/doc.md)" for folder in validate_docs.EXPECTED_FOLDERS)
    index_body = "## 5. Navigation\n\n" + links
    (docs / "DOCUMENTATION_INDEX.md").write_text(document(body=index_body), encoding="utf-8")
    return docs


def issue_codes(report: dict) -> set[str]:
    return {item["code"] for item in report["issues"]}


class ValidatorTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.docs = make_tree(self.root)

    def tearDown(self) -> None:
        self.temp.cleanup()

    def validate(self) -> dict:
        return validate_docs.validate(self.docs)

    def replace(self, relative: str, content: str) -> None:
        (self.docs / relative).write_text(content, encoding="utf-8")

    def test_valid_approved_and_draft_documents(self) -> None:
        self.replace("01-business/doc.md", document(status="Approved", approval_state="Approved"))
        self.replace("02-domain/doc.md", document(status="Draft", approval_state="Pending Review"))
        report = self.validate()
        self.assertEqual(report["summary"]["errors"], 0)
        self.assertEqual(report["summary"]["warnings"], 0)
        statuses = {item["path"]: item["document_status"] for item in report["metadata"]["files"]}
        self.assertEqual(statuses["01-business/doc.md"], "Approved")
        self.assertEqual(statuses["02-domain/doc.md"], "Draft")

    def test_folder_approval_is_not_inferred_from_metadata(self) -> None:
        index = self.docs / "DOCUMENTATION_INDEX.md"
        text = index.read_text(encoding="utf-8")
        text = text.replace(
            "## 5. Navigation",
            "## 5. Navigation\n\n| Folder | Project Owner folder approval |\n| :--- | :--- |\n| `01-business/` | Approved |\n",
        )
        index.write_text(text, encoding="utf-8")
        self.replace("01-business/doc.md", document(status="Draft / Pending Review"))
        report = self.validate()
        self.assertEqual(report["summary"]["errors"], 0)
        self.assertEqual(report["folder_approval"]["folders"]["01-business"], "not_evaluated")
        self.assertEqual(
            next(item for item in report["metadata"]["files"] if item["path"] == "01-business/doc.md")[
                "document_status"
            ],
            "Draft / Pending Review",
        )

    def test_missing_approval_state_is_reported(self) -> None:
        self.replace("01-business/doc.md", document(approval_state=None))
        report = self.validate()
        self.assertEqual(report["summary"]["errors"], 0)
        self.assertIn("metadata.missing_approval_state", issue_codes(report))
        self.assertEqual(report["summary"]["warnings"], 1)

    def test_broken_relative_link_is_reported(self) -> None:
        self.replace(
            "01-business/doc.md",
            document(body="[missing](../02-domain/missing.md)"),
        )
        report = self.validate()
        self.assertEqual(report["summary"]["errors"], 1)
        self.assertIn("link.broken", issue_codes(report))
        broken = report["links"]["broken"][0]
        self.assertEqual(broken["path"], "01-business/doc.md")
        self.assertIn("line", broken)

    def test_missing_indexed_file_is_reported(self) -> None:
        (self.docs / "02-domain" / "extra.md").write_text(document(), encoding="utf-8")
        report = self.validate()
        self.assertIn("inventory.file_not_indexed", issue_codes(report))
        self.assertIn("02-domain/extra.md", report["inventory"]["files_not_in_index"])

    def test_index_entry_to_missing_file_is_reported(self) -> None:
        index = self.docs / "DOCUMENTATION_INDEX.md"
        text = index.read_text(encoding="utf-8")
        text = text.replace("## 8. Change History", "- [missing](02-domain/missing.md)\n\n## 8. Change History")
        index.write_text(text, encoding="utf-8")
        report = self.validate()
        self.assertIn("inventory.index_target_missing", issue_codes(report))
        self.assertIn("link.broken", issue_codes(report))

    def test_invalid_status_combination_is_reported(self) -> None:
        self.replace(
            "01-business/doc.md",
            document(status="Approved", approval_state="Pending Review", history_status="Draft / Pending Review"),
        )
        report = self.validate()
        self.assertIn("metadata.invalid_combination", issue_codes(report))
        self.assertEqual(report["summary"]["errors"], 1)

    def test_missing_change_history_is_reported(self) -> None:
        content = document()
        content = content.split("## 8. Change History")[0]
        self.replace("01-business/doc.md", content)
        report = self.validate()
        self.assertIn("change_history.missing_section", issue_codes(report))

    def test_agent_approved_row_is_not_project_owner_approval(self) -> None:
        self.replace(
            "01-business/doc.md",
            document(
                status="Draft / Pending Review",
                approval_state="Pending Review",
                history_status="Approved",
                history_author="Documentation / Coding Agent",
            ),
        )
        report = self.validate()
        self.assertEqual(report["summary"]["errors"], 0)
        self.assertEqual(report["summary"]["warnings"], 0)
        self.assertNotIn("change_history.approval_metadata_conflict", issue_codes(report))
        historical = report["historical_approval"]
        self.assertEqual(historical["project_owner_approval_rows"], [])
        self.assertEqual(historical["metadata_history_conflicts"], [])
        self.assertEqual(len(historical["non_owner_approval_claims"]), 1)
        self.assertEqual(
            historical["non_owner_approval_claims"][0]["author"], "Documentation / Coding Agent"
        )

    def test_owner_approval_row_with_pending_metadata_is_a_review_finding(self) -> None:
        self.replace(
            "01-business/doc.md",
            document(
                status="Draft / Pending Review",
                approval_state="Pending Review",
                history_status="Approved",
                history_author="Project Owner",
            ),
        )
        report = self.validate()
        self.assertEqual(report["summary"]["errors"], 0)
        self.assertIn("change_history.approval_metadata_conflict", issue_codes(report))
        findings = report["historical_approval"]["metadata_history_conflicts"]
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0]["kind"], "owner_approval_against_pending_metadata")
        self.assertEqual(len(report["historical_approval"]["project_owner_approval_rows"]), 1)

    def test_owner_approval_does_not_cover_a_later_revision(self) -> None:
        rows = (
            "| `2026-12-20` | `Draft / Pending Review` | Documentation / Coding Agent | Initial draft. |\n"
            "| `2026-12-21` | `Approved` | Project Owner | Approved the revision of `2026-12-21`. |\n"
            "| `2026-12-22` | `Draft / Pending Review` | Documentation / Coding Agent | Later revision. |\n"
        )
        self.replace(
            "01-business/doc.md",
            document(status="Draft / Pending Review", history_rows=rows),
        )
        report = self.validate()
        self.assertEqual(report["summary"]["errors"], 0)
        self.assertNotIn("change_history.approval_metadata_conflict", issue_codes(report))
        self.assertIn("change_history.approval_before_later_revision", issue_codes(report))
        findings = report["historical_approval"]["metadata_history_conflicts"]
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0]["kind"], "owner_approval_before_later_revision")
        self.assertEqual(findings[0]["later_revision_date"], "2026-12-22")
        # The approval row is still reported as a record, not as current approval.
        self.assertEqual(len(report["historical_approval"]["project_owner_approval_rows"]), 1)

    def test_local_anchors_include_duplicate_headings(self) -> None:
        slugs = validate_docs._heading_slugs(
            "# Title\n"
            "## 5.1 Approval and Status\n"
            "## 5.1 Approval and Status\n"
            "## `Code` and **bold** heading!\n"
            "## Link to [Register](./doc.md)\n"
            "### Trailing hashes ###\n"
            "```\n## Not a heading\n```\n"
        )
        self.assertIn("title", slugs)
        self.assertIn("51-approval-and-status", slugs)
        self.assertIn("51-approval-and-status-1", slugs)
        self.assertIn("code-and-bold-heading", slugs)
        self.assertIn("link-to-register", slugs)
        self.assertIn("trailing-hashes", slugs)
        self.assertNotIn("not-a-heading", slugs)

    def test_local_anchor_links_are_validated(self) -> None:
        self.replace(
            "01-business/doc.md",
            document(
                body=(
                    "## Repeated\n\n## Repeated\n\n"
                    "- [second copy](#repeated-1)\n"
                    "- [missing](#no-such-heading)\n"
                    "- [same section](#repeated)\n"
                )
            ),
        )
        report = self.validate()
        broken = report["links"]["broken_anchors"]
        self.assertEqual(len(broken), 1)
        self.assertEqual(broken[0]["target"], "#no-such-heading")

    def test_link_target_with_parentheses_is_resolved(self) -> None:
        (self.docs / "01-business" / "plan_(draft).md").write_text(document(), encoding="utf-8")
        self.replace(
            "01-business/doc.md",
            document(
                body=(
                    "- [plan](plan_(draft).md)\n"
                    "- [plan with title](plan_(draft).md \"Plan\")\n"
                    "- ![image](missing-image.png)\n"
                )
            ),
        )
        index = self.docs / "DOCUMENTATION_INDEX.md"
        text = index.read_text(encoding="utf-8")
        text = text.replace(
            "## 5. Navigation",
            "## 5. Navigation\n\n- [plan](01-business/plan_(draft).md)\n",
        )
        index.write_text(text, encoding="utf-8")
        report = self.validate()
        self.assertEqual(report["links"]["broken"], [])
        self.assertEqual(report["links"]["broken_anchors"], [])
        self.assertNotIn("link.broken", issue_codes(report))

    def test_json_output_is_deterministic(self) -> None:
        first = validate_docs.validate(self.docs)
        second = validate_docs.validate(self.docs)
        self.assertEqual(
            json.dumps(first, indent=2, sort_keys=True),
            json.dumps(second, indent=2, sort_keys=True),
        )

    def test_validation_does_not_modify_source_files(self) -> None:
        before = {
            path: hashlib.sha256(path.read_bytes()).hexdigest()
            for path in sorted(self.docs.rglob("*.md"))
        }
        mtimes = {path: path.stat().st_mtime_ns for path in before}
        validate_docs.validate(self.docs)
        after = {
            path: hashlib.sha256(path.read_bytes()).hexdigest()
            for path in sorted(self.docs.rglob("*.md"))
        }
        self.assertEqual(before, after)
        self.assertEqual(mtimes, {path: path.stat().st_mtime_ns for path in before})

    def test_cli_exit_codes(self) -> None:
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = validate_docs.main(["--docs-root", str(self.docs), "--format", "json"])
        self.assertEqual(code, 0)
        self.assertIn('"schema_version": 1', output.getvalue())

        self.replace(
            "01-business/doc.md",
            document(status="Approved", approval_state="Pending Review", history_status="Draft / Pending Review"),
        )
        with contextlib.redirect_stdout(io.StringIO()):
            code = validate_docs.main(["--docs-root", str(self.docs), "--format", "json"])
        self.assertEqual(code, 1)

        with contextlib.redirect_stderr(io.StringIO()):
            code = validate_docs.main(["--docs-root", str(self.root / "missing"), "--format", "json"])
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
