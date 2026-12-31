"""Unit tests for API serialization, pagination, settings, and error mapping."""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from mizan.interfaces.api.app import create_app
from mizan.interfaces.api.errors import map_application_error
from mizan.interfaces.api.pagination import paginate
from mizan.interfaces.api.serialize import decimal_to_text, json_safe
from mizan.interfaces.api.settings import ApiConfigurationError, ApiSettings


class _StagedError(RuntimeError):
    def __init__(self, message: str, *, stage: str) -> None:
        super().__init__(message)
        self.stage = stage


def _client(**env: str) -> TestClient:
    return TestClient(create_app(settings=ApiSettings.from_env(env), session_factory=None))


@pytest.mark.unit
def test_decimal_serialization_preserves_scale_and_never_uses_float() -> None:
    assert decimal_to_text(Decimal("1.10")) == "1.10"
    assert decimal_to_text(Decimal("0.1")) == "0.1"
    payload = json_safe({"amount": Decimal("999999999999.12345678")})
    assert payload["amount"] == "999999999999.12345678"
    with pytest.raises(TypeError, match="floating-point"):
        json_safe({"amount": 0.1})


@pytest.mark.unit
def test_json_safe_keeps_provenance_and_timestamps() -> None:
    recorded_at = datetime(2026, 1, 5, 10, 0, tzinfo=UTC)
    payload = json_safe(
        {
            "disposition_provenance": "caller_declared",
            "recorded_at": recorded_at,
            "id": uuid4(),
        }
    )
    assert payload["disposition_provenance"] == "caller_declared"
    assert payload["recorded_at"] == recorded_at.isoformat()


@pytest.mark.unit
def test_pagination_returns_stable_metadata() -> None:
    page, meta = paginate(("a", "b", "c", "d"), limit=2, offset=1)
    assert page == ("b", "c")
    assert meta.model_dump() == {"limit": 2, "offset": 1, "total": 4, "returned": 2}


@pytest.mark.unit
def test_error_mapping_uses_application_stages() -> None:
    assert map_application_error(_StagedError("bad", stage="request_validation"))[0] == 400
    assert map_application_error(_StagedError("missing", stage="not_found"))[0] == 404
    assert map_application_error(_StagedError("db", stage="database_initialization"))[0] == 503
    assert map_application_error(_StagedError("conflict", stage="run_state"))[0] == 409
    assert map_application_error(_StagedError("comparison not found: x", stage="read"))[0] == 404
    assert (
        map_application_error(
            _StagedError(
                "evidence packet is not usable: matching run uses a validated matching rule",
                stage="persistence",
            )
        )[0]
        == 409
    )
    persistence_failure = _StagedError("could not write packet", stage="persistence")
    assert map_application_error(persistence_failure)[0] == 503


@pytest.mark.unit
def test_api_settings_reject_wildcard_cors_and_default_to_loopback() -> None:
    settings = ApiSettings.from_env({})
    assert settings.bind_host == "127.0.0.1"
    assert settings.cors_origins == ()
    with pytest.raises(ApiConfigurationError, match="wildcard"):
        ApiSettings.from_env({"MIZAN_API_CORS_ORIGINS": "*"})


@pytest.mark.unit
def test_liveness_correlation_id_and_invalid_request_shape() -> None:
    client = _client()
    live = client.get("/health/live")
    assert live.status_code == 200
    assert live.json() == {"status": "live"}
    assert live.headers["X-Request-ID"]

    invalid = client.post("/ingestion/runs", json={})
    assert invalid.status_code == 400
    assert invalid.json()["error"]["code"] == "invalid_request"
    body = invalid.json()["error"]
    assert body["code"] == "invalid_request"
    assert body["correlation_id"]
    assert "traceback" not in invalid.text.lower()


@pytest.mark.unit
def test_request_size_limit_and_cors_defaults() -> None:
    client = _client(MIZAN_API_MAX_REQUEST_BYTES="16")
    oversized = client.post(
        "/ingestion/runs",
        content=b'{"source_directory":"too-large-body"}',
        headers={"Content-Type": "application/json"},
    )
    assert oversized.status_code == 413
    assert oversized.json()["error"]["code"] == "request_too_large"

    cors = client.options(
        "/health/live",
        headers={
            "Origin": "http://example.test",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert cors.headers.get("access-control-allow-origin") is None


@pytest.mark.unit
def test_configured_cors_allows_only_listed_origin() -> None:
    client = _client(MIZAN_API_CORS_ORIGINS="http://ui.local")
    allowed = client.get("/health/live", headers={"Origin": "http://ui.local"})
    assert allowed.headers.get("access-control-allow-origin") == "http://ui.local"
    exposed = allowed.headers.get("access-control-expose-headers", "")
    assert "X-Request-ID" in exposed
    denied = client.get("/health/live", headers={"Origin": "http://other.local"})
    assert denied.headers.get("access-control-allow-origin") is None


@pytest.mark.unit
def test_missing_database_returns_safe_unavailable_error() -> None:
    client = _client()
    ready = client.get("/health/ready")
    assert ready.status_code == 503
    assert ready.json()["status"] == "not_ready"
    assert "password" not in ready.text.lower()
    assert "postgresql://" not in ready.text.lower()

    missing = client.get(f"/ingestion/runs/{uuid4()}")
    assert missing.status_code == 503
    assert missing.json()["error"]["code"] == "database_unavailable"
    assert missing.json()["error"]["correlation_id"]

    operational = client.get("/system/operational-status")
    assert operational.status_code == 503
    assert operational.json()["error"]["code"] == "database_unavailable"
    assert operational.json()["error"]["correlation_id"]
    assert "password" not in operational.text.lower()
    assert "postgresql://" not in operational.text.lower()


@pytest.mark.unit
def test_openapi_documents_the_local_adapter() -> None:
    client = _client()
    spec = client.get("/openapi.json")
    assert spec.status_code == 200
    paths = spec.json()["paths"]
    assert "/health/live" in paths
    assert "/ingestion/runs" in paths
    assert "/matching-runs" in paths
    assert "/matching-runs/{matching_run_id}/evidence-packets" in paths
    assert "/matching-runs/{matching_run_id}/comparison-context" in paths
    assert "/system/operational-status" in paths
    assert "/comparisons" in paths
    docs = client.get("/docs")
    assert docs.status_code == 200
