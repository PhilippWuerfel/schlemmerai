"""Server-side error reporting and LLM-only tracing with Sentry.

Reporting is on only when SENTRY_DSN is set. Credentials, share tokens,
and user content (prompts, recipes, form input) must not reach Sentry, so the
SDK collects no user identity, cookies, bodies, query strings, stack-frame
variables, or LLM inputs and outputs, and ``before_send`` / ``before_send_span``
remove share tokens and sensitive attributes.

Tracing is off by default (``SENTRY_LLM_TRACES_SAMPLE_RATE=0``). When enabled,
only LLM operations (``llm.generation`` and ``llm.chat``) are sampled; regular
HTTP requests stay untraced.
"""

import re
from collections.abc import Callable
from typing import Any

import sentry_sdk
from sentry_sdk.integrations import DidNotEnable

SHARE_PATH = re.compile(r"/r/[^/?#]+")
SHARE_TOKEN = "/r/[token]"

LLM_TRACE_OPS = frozenset({"llm.generation", "llm.chat"})

# Request headers worth keeping for diagnosis; everything else is dropped.
KEPT_HEADERS = ["user-agent", "accept-language", "content-type", "hx-request"]

# Span attributes that may carry CLI arguments (e.g. dev wishes/emails) or raw queries.
DROPPED_SPAN_ATTRS = ("process.command_args", "url.query")
URL_SPAN_ATTRS = ("url.full", "http.url", "http.target")

DATA_COLLECTION = {
    "user_info": False,
    "cookies": {"mode": "off"},
    "http_headers": {"request": {"mode": "allowlist", "terms": KEPT_HEADERS}},
    "http_bodies": [],
    "url_query_params": {"mode": "off"},
    "gen_ai": {"inputs": False, "outputs": False},
    "database_query_data": False,
    "stack_frame_variables": False,
}


def scrub_url(value: Any) -> Any:
    if not isinstance(value, str):
        return value
    return SHARE_PATH.sub(SHARE_TOKEN, re.split(r"[?#]", value, maxsplit=1)[0])


def before_send(event: dict, hint: dict) -> dict:
    request = event.get("request")
    if request:
        for key in ("cookies", "data", "query_string", "env"):
            request.pop(key, None)
        request["url"] = scrub_url(request.get("url"))
    if "transaction" in event:
        event["transaction"] = scrub_url(event["transaction"])
    for crumb in (event.get("breadcrumbs") or {}).get("values", []):
        data = crumb.get("data") or {}
        if "url" in data:
            data["url"] = scrub_url(data["url"])
    return event


def before_send_span(span: dict, hint: dict) -> dict:
    if "name" in span:
        span["name"] = scrub_url(span["name"])
    attrs = span.get("attributes")
    if isinstance(attrs, dict):
        for key in DROPPED_SPAN_ATTRS:
            attrs.pop(key, None)
        for key in URL_SPAN_ATTRS:
            if key in attrs:
                val = attrs[key]
                if isinstance(val, dict) and "value" in val:
                    val["value"] = scrub_url(val["value"])
                else:
                    attrs[key] = scrub_url(val)
    return span


def _llm_traces_sampler(rate: float) -> Callable[[dict[str, Any]], float]:
    def traces_sampler(sampling_context: dict[str, Any]) -> float:
        op = (sampling_context.get("transaction_context") or {}).get("op", "")
        return rate if op in LLM_TRACE_OPS else 0.0

    return traces_sampler


def _disabled_integrations() -> list[Any]:
    # PydanticAIIntegration emits provider-agnostic gen_ai spans with token counts;
    # disabling AnthropicIntegration avoids duplicate gen_ai.chat spans.
    try:
        from sentry_sdk.integrations.anthropic import AnthropicIntegration
    except ImportError, DidNotEnable:
        return []
    return [AnthropicIntegration()]


def init_sentry(
    dsn: str,
    environment: str,
    llm_traces_sample_rate: float = 0.0,
    **options: Any,
) -> None:
    if not dsn:
        return
    tracing: dict[str, Any] = (
        {
            "traces_sampler": _llm_traces_sampler(llm_traces_sample_rate),
            "before_send_span": before_send_span,
        }
        if llm_traces_sample_rate > 0
        else {"traces_sample_rate": 0}
    )
    sentry_sdk.init(
        dsn=dsn,
        environment=environment,
        data_collection=DATA_COLLECTION,
        max_request_body_size="never",
        before_send=before_send,
        disabled_integrations=_disabled_integrations(),
        **tracing,
        **options,
    )
