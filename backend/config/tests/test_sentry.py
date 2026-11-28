import asyncio
import json

import pytest
import sentry_sdk
from sentry_sdk.transport import Transport

from config.sentry import init_sentry

TOKEN = "s3cr3t-share-token"


class CaptureTransport(Transport):
    def __init__(self, options=None):
        super().__init__(options)
        self.events = []

    def capture_envelope(self, envelope):
        for item in envelope.items:
            if item.type == "event":
                self.events.append(item.payload.json)


@pytest.fixture
def sentry_events():
    transport = CaptureTransport()
    init_sentry("https://public@sentry.test/1", "test-env", transport=transport)
    yield transport.events
    sentry_sdk.get_client().close()
    sentry_sdk.get_global_scope().set_client(None)


def asgi_post(path: str, query: str, body: bytes, headers: list[tuple[bytes, bytes]]) -> int:
    """Send one request through the production ASGI application."""
    from config.asgi import application

    scope = {
        "type": "http",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "method": "POST",
        "scheme": "http",
        "path": path,
        "raw_path": path.encode(),
        "query_string": query.encode(),
        "headers": [(b"host", b"localhost"), *headers],
        "client": ("127.0.0.1", 50000),
        "server": ("localhost", 80),
    }
    messages = [{"type": "http.request", "body": body, "more_body": False}]
    status = {}

    async def receive():
        if messages:
            return messages.pop(0)
        await asyncio.Event().wait()  # the client stays connected

    async def send(message):
        if message["type"] == "http.response.start":
            status["code"] = message["status"]

    asyncio.run(application(scope, receive, send))
    return status["code"]


@pytest.mark.urls("config.tests.urls")
@pytest.mark.django_db(transaction=True)
def test_server_error_is_reported_with_environment_and_redacted(sentry_events):
    status = asgi_post(
        f"/r/{TOKEN}/boom/",
        "q=wish-text",
        b"wish=user+content",
        [
            (b"content-type", b"application/x-www-form-urlencoded"),
            (b"cookie", b"sessionid=cookie-value"),
            (b"authorization", b"Bearer credential"),
        ],
    )
    sentry_sdk.flush()

    assert status == 500
    assert len(sentry_events) == 1
    event = sentry_events[0]
    assert event["environment"] == "test-env"
    assert event["request"]["url"].endswith("/r/[token]/boom/")
    payload = json.dumps(event)
    for secret in (
        TOKEN,
        "cookie-value",
        "wish-text",
        "user content",
        "user+content",
        "credential",
    ):
        assert secret not in payload


def test_without_dsn_sentry_is_not_initialized(monkeypatch):
    calls = []
    monkeypatch.setattr(sentry_sdk, "init", lambda *args, **kwargs: calls.append(kwargs))
    init_sentry("", "test-env")
    assert calls == []
    assert not sentry_sdk.get_client().is_active()
