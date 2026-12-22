"""Smoke test for package discovery and import.

It checks the skeleton only. No business behavior exists yet.
"""

import pytest

import mizan


@pytest.mark.unit
def test_package_imports_and_reports_version() -> None:
    assert mizan.__version__ == "0.1.0"
