import asyncio
import importlib
import json

import pytest
import sentry_sdk
from allauth.account.models import EmailAddress
from sentry_sdk.transport import Transport

import llm.agents as llm_agents
import llm.services as llm_services
from accounts.models import User
from config.sentry import before_send_span, init_sentry
from llm.schemas import ChatRequest, GenerationRequest, RecipeReady

TOKEN = "s3cr3t-share-token"


class CaptureTransport(Transport):
    def __init__(self, options=None):
        super().__init__(options)
        self.events = []
        self.spans = []

    def capture_envelope(self, envelope):
        for item in envelope.items:
            if item.type == "event":
                self.events.append(item.payload.json)
            elif item.type == "span":
                self.spans.extend(item.payload.json.get("items", []))


@pytest.fixture
def sentry_events():
    transport = CaptureTransport()
    init_sentry("https://public@sentry.test/1", "test-env", transport=transport)
    yield transport.events
    sentry_sdk.get_client().close()
    sentry_sdk.get_global_scope().set_client(None)


@pytest.fixture
def sentry_llm_spans():
    transport = CaptureTransport()
    init_sentry(
        "https://public@sentry.test/1",
        "test-env",
        llm_traces_sample_rate=1.0,
        transport=transport,
    )
    yield transport.spans
    sentry_sdk.get_client().close()
    sentry_sdk.get_global_scope().set_client(None)


def _attr(span: dict, key: str):
    raw = (span.get("attributes") or {}).get(key)
    if isinstance(raw, dict) and "value" in raw:
        return raw["value"]
    return raw


def asgi_request(
    method: str,
    path: str,
    query: str = "",
    body: bytes = b"",
    headers: list[tuple[bytes, bytes]] | None = None,
) -> int:
    """Send one request through the production ASGI application."""
    from config.asgi import application

    scope = {
        "type": "http",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "method": method,
        "scheme": "http",
        "path": path,
        "raw_path": path.encode(),
        "query_string": query.encode(),
        "headers": [(b"host", b"localhost"), *(headers or [])],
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
    status = asgi_request(
        "POST",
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


@pytest.mark.django_db(transaction=True)
def test_llm_generation_and_chat_emit_redacted_spans(sentry_llm_spans, settings, monkeypatch):
    settings.ANTHROPIC_API_KEY = ""
    # In production, settings.py calls init_sentry() before llm.agents is imported so
    # PydanticAIIntegration attaches its hooks on Agent.__init__. Rebuild the two agents
    # here without reloading llm.services (which would change exception class identity).
    orig_recipe, orig_chat = llm_agents.recipe_agent, llm_agents.chat_agent
    importlib.reload(llm_agents)
    monkeypatch.setattr(llm_services, "recipe_agent", llm_agents.recipe_agent)
    monkeypatch.setattr(llm_services, "chat_agent", llm_agents.chat_agent)
    monkeypatch.setattr(llm_agents, "recipe_agent", orig_recipe)
    monkeypatch.setattr(llm_agents, "chat_agent", orig_chat)

    user = User.objects.create_user("trace-user@example.com", "pw")
    EmailAddress.objects.create(user=user, email=user.email, primary=True, verified=True)

    request = GenerationRequest(
        wish="secret-wish-pasta",
        language="en",
        pantry=["SecretPantryTomato", "Pasta", "Olive oil", "Garlic", "Salt"],
        pantry_only=False,
        excluded=["SecretExcludedHerb"],
        diet="omnivore",
        servings=2,
        max_minutes=30,
    )

    async def run_both():
        recipes = []
        async for event in llm_services.stream_generation(user, request):
            if isinstance(event, RecipeReady):
                recipes.append(event.recipe)
        chat = ChatRequest(
            recipe=recipes[0],
            question="secret-chat-question",
            language="en",
            diet="omnivore",
            excluded=["SecretExcludedHerb"],
        )
        answer_parts = []
        async for piece in llm_services.stream_answer(user, chat):
            if isinstance(piece, str):
                answer_parts.append(piece)
        return recipes[0], "".join(answer_parts)

    recipe, answer = asyncio.run(run_both())
    sentry_sdk.flush()

    assert "anthropic" not in sentry_sdk.get_client().integrations
    ops = {_attr(span, "sentry.op") for span in sentry_llm_spans}
    assert {"llm.generation", "llm.chat", "gen_ai.chat", "gen_ai.invoke_agent"} <= ops

    gen_span = next(s for s in sentry_llm_spans if _attr(s, "sentry.op") == "llm.generation")
    assert _attr(gen_span, "llm.kind") == "generation"
    assert _attr(gen_span, "llm.pantry_only") is False
    assert _attr(gen_span, "llm.language") == "en"
    assert _attr(gen_span, "llm.outcome") == "recipes"

    chat_span = next(s for s in sentry_llm_spans if _attr(s, "sentry.op") == "llm.chat")
    assert _attr(chat_span, "llm.kind") == "chat"
    assert _attr(chat_span, "llm.language") == "en"
    assert _attr(chat_span, "llm.outcome") == "answer"
    assert gen_span["trace_id"] != chat_span["trace_id"]

    ai_spans = [s for s in sentry_llm_spans if _attr(s, "sentry.op") == "gen_ai.chat"]
    assert len(ai_spans) == 2
    for ai_span in ai_spans:
        assert _attr(ai_span, "gen_ai.usage.input_tokens") is not None
        assert _attr(ai_span, "gen_ai.usage.output_tokens") is not None

    payload = json.dumps(sentry_llm_spans)
    for forbidden in (
        "secret-wish-pasta",
        "SecretPantryTomato",
        "SecretExcludedHerb",
        "secret-chat-question",
        recipe.title,
        answer[:40],
        "process.command_args",
    ):
        assert forbidden not in payload


@pytest.mark.django_db(transaction=True)
def test_http_requests_are_not_traced_when_llm_tracing_is_enabled(sentry_llm_spans):
    status = asgi_request("GET", "/about/")
    sentry_sdk.flush()
    assert status == 200
    assert sentry_llm_spans == []


@pytest.mark.django_db(transaction=True)
def test_zero_llm_sample_rate_sends_no_spans(settings):
    settings.ANTHROPIC_API_KEY = ""
    transport = CaptureTransport()
    init_sentry(
        "https://public@sentry.test/1",
        "test-env",
        llm_traces_sample_rate=0.0,
        transport=transport,
    )
    try:
        user = User.objects.create_user("no-trace@example.com", "pw")
        EmailAddress.objects.create(user=user, email=user.email, primary=True, verified=True)
        request = GenerationRequest(
            wish="quick pasta",
            language="en",
            pantry=["Pasta", "Olive oil", "Garlic", "Salt", "Water"],
            pantry_only=False,
            excluded=[],
            diet="omnivore",
            servings=2,
            max_minutes=30,
        )

        async def run():
            async for _ in llm_services.stream_generation(user, request):
                pass

        asyncio.run(run())
        sentry_sdk.flush()
    finally:
        sentry_sdk.get_client().close()
        sentry_sdk.get_global_scope().set_client(None)

    assert transport.spans == []


def test_before_send_span_scrubs_share_tokens_and_command_args():
    span = {
        "name": f"GET /r/{TOKEN}/?secret=1",
        "attributes": {
            "process.command_args": {
                "value": ["manage.py", "try_generation", "my wish"],
                "type": "array",
            },
            "url.query": {"value": "secret=1", "type": "string"},
            "url.full": {"value": f"https://schlemmerai.de/r/{TOKEN}/?secret=1", "type": "string"},
            "llm.kind": {"value": "generation", "type": "string"},
        },
    }
    cleaned = before_send_span(span, {})
    assert cleaned["name"] == "GET /r/[token]/"
    assert "process.command_args" not in cleaned["attributes"]
    assert "url.query" not in cleaned["attributes"]
    assert cleaned["attributes"]["url.full"]["value"] == "https://schlemmerai.de/r/[token]/"
    assert cleaned["attributes"]["llm.kind"]["value"] == "generation"
