"""Shared pytest configuration for the MIZAN test suite."""

from __future__ import annotations

import pytest


def pytest_configure(config: pytest.Config) -> None:
    """Register one Hypothesis profile when Hypothesis is installed."""
    try:
        from hypothesis import HealthCheck, settings
    except ImportError:  # Hypothesis is a development dependency.
        return

    settings.register_profile(
        "mizan",
        max_examples=100,
        deadline=None,
        suppress_health_check=[HealthCheck.too_slow],
    )
    settings.load_profile("mizan")
