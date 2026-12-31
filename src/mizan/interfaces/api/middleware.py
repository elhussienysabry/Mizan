"""API middleware for correlation IDs, request size, and safe request logging."""

from __future__ import annotations

import logging
import time
import uuid

from starlette.datastructures import MutableHeaders
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from mizan.interfaces.api.errors import error_body

logger = logging.getLogger(__name__)


class CorrelationAndLimitMiddleware:
    """Attach a correlation ID, enforce request size, and log safe request metadata."""

    def __init__(self, app: ASGIApp, *, max_request_bytes: int) -> None:
        self.app = app
        self._max_request_bytes = max_request_bytes

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        request = Request(scope, receive=receive)
        headers = {
            key.decode("latin-1"): value.decode("latin-1") for key, value in scope["headers"]
        }
        correlation_id = headers.get("x-request-id", "").strip() or str(uuid.uuid4())
        request.state.correlation_id = correlation_id

        body = bytearray()
        while True:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            if message["type"] != "http.request":
                continue
            body.extend(message.get("body", b""))
            if len(body) > self._max_request_bytes:
                await self._reject(scope, receive, send, correlation_id)
                return
            if not message.get("more_body", False):
                break

        replayed = False

        async def replay_receive() -> Message:
            nonlocal replayed
            if not replayed:
                replayed = True
                return {"type": "http.request", "body": bytes(body), "more_body": False}
            return await receive()

        started = time.perf_counter()
        status_code = 500

        async def send_with_headers(message: Message) -> None:
            nonlocal status_code
            if message["type"] == "http.response.start":
                status_code = int(message["status"])
                mutable = MutableHeaders(scope=message)
                mutable["X-Request-ID"] = correlation_id
            await send(message)

        await self.app(scope, replay_receive, send_with_headers)
        duration_ms = (time.perf_counter() - started) * 1000
        logger.info(
            "api_request method=%s path=%s status=%s duration_ms=%.2f correlation_id=%s",
            request.method,
            request.url.path,
            status_code,
            duration_ms,
            correlation_id,
        )

    async def _reject(
        self, scope: Scope, receive: Receive, send: Send, correlation_id: str
    ) -> None:
        response = JSONResponse(
            status_code=413,
            content=error_body(
                code="request_too_large",
                message="The request body exceeds the configured size limit.",
                correlation_id=correlation_id,
            ),
        )
        response.headers["X-Request-ID"] = correlation_id
        await response(scope, receive, send)
