"""Human-readable CLI presentation for MIZAN operator commands."""

from __future__ import annotations

import os
import sys
from decimal import Decimal
from typing import Any

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text


def _console_width() -> int:
    raw = os.environ.get("MIZAN_CLI_WIDTH") or os.environ.get("COLUMNS") or "120"
    try:
        return max(80, min(200, int(raw)))
    except ValueError:
        return 120


_FORCED_WIDTH = os.environ.get("MIZAN_CLI_WIDTH")
CONSOLE = Console(
    highlight=False,
    soft_wrap=False,
    width=_console_width() if _FORCED_WIDTH or not sys.stdout.isatty() else None,
    force_terminal=False if _FORCED_WIDTH else None,
)

BOARD = "#19281f"
INK = "#f4f0e4"
ACCENT = "#f0d477"
SUCCESS = "#a8d9b4"
WARNING = "#f0d477"
DANGER = "#f3b792"
INFO = "#9dc3dd"


def heading(title: str, subtitle: str | None = None) -> None:
    """Print a section heading."""
    body = Text(title, style=f"bold {ACCENT}")
    if subtitle:
        body.append(f"\n{subtitle}", style=INK)
    CONSOLE.print(Panel(body, border_style=ACCENT, padding=(0, 1)))


def kv_table(rows: list[tuple[str, object]]) -> None:
    """Print a two-column fact table."""
    table = Table(show_header=False, box=None, pad_edge=False)
    table.add_column("label", style=f"bold {INFO}", no_wrap=True)
    table.add_column("value", style=INK, overflow="fold")
    for label, value in rows:
        table.add_row(label, "" if value is None else str(value))
    CONSOLE.print(table)


def data_table(headers: list[str], rows: list[list[object]]) -> None:
    """Print a result table."""
    table = Table(show_header=True, header_style=f"bold {ACCENT}", border_style=INFO)
    uuid_headers = {
        "packet",
        "outcome",
        "run",
        "condition",
        "exception",
        "comparison",
    }
    nowrap_headers = uuid_headers | {
        "references",
        "markers",
        "measure",
        "value",
    }
    for header in headers:
        key = header.lower()
        table.add_column(
            header,
            overflow="fold",
            no_wrap=key in nowrap_headers,
            min_width=36 if key in uuid_headers else None,
        )
    for row in rows:
        table.add_row(*["" if item is None else str(item) for item in row])
    CONSOLE.print(table)


def success(message: str) -> None:
    """Print a completion line."""
    CONSOLE.print(f"[bold {SUCCESS}]✓ {message}[/]")


def hint(message: str) -> None:
    """Print a next-step hint."""
    CONSOLE.print(f"[{INFO}]Next: {message}[/]")


def format_decimal(value: Decimal | None, *, missing: str = "missing") -> str:
    """Format an exact Decimal without converting it to float."""
    if value is None:
        return missing
    return format(value, "f")


def status_label(status: str) -> str:
    """Return a readable stored status."""
    mapping = {
        "RUNNING": "Open",
        "open": "Open",
        "COMPLETED": "COMPLETED",
        "PARTIALLY_COMPLETED": "PARTIALLY_COMPLETED",
        "FAILED": "FAILED",
        "finalized": "finalized",
    }
    return mapping.get(status, status)


def enum_text(value: Any) -> str:
    """Return an enum value or plain string."""
    return str(getattr(value, "value", value))
