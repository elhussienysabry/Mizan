"""Process logging for MIZAN operational diagnostics.

The configuration writes to stderr, keeps stage and identifier context, and
redacts configured secrets before a record is emitted.
"""

from __future__ import annotations

import logging
import os
from typing import Final

from mizan.shared.utilities.redaction import redact_text

_CONFIGURED = False
_DEFAULT_FORMAT: Final[str] = "%(asctime)s %(levelname)s [%(name)s] %(message)s"


class SecretRedactingFilter(logging.Filter):
    """Replace secrets in a log record before it is written."""

    def filter(self, record: logging.LogRecord) -> bool:
        record.msg = redact_text(record.getMessage())
        record.args = ()
        return True


def configure_logging(level: str | None = None) -> None:
    """Configure process logging once. Safe to call more than once."""
    global _CONFIGURED
    if _CONFIGURED:
        return

    resolved = (level or os.environ.get("MIZAN_LOG_LEVEL") or "INFO").upper()
    numeric_level = getattr(logging, resolved, logging.INFO)
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter(_DEFAULT_FORMAT))
    handler.addFilter(SecretRedactingFilter())

    root = logging.getLogger()
    if not any(isinstance(existing, logging.StreamHandler) for existing in root.handlers):
        root.addHandler(handler)
    else:
        for existing in root.handlers:
            existing.addFilter(SecretRedactingFilter())
    root.setLevel(numeric_level)
    logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)
    _CONFIGURED = True


__all__ = ["SecretRedactingFilter", "configure_logging"]
