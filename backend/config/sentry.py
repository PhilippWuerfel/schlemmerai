"""Server-side error reporting with Sentry.

Reporting is on only when SENTRY_DSN is set. Credentials, share tokens,
and user content (prompts, recipes, form input) must not reach Sentry, so the
SDK collects no user identity, cookies, bodies, query strings, stack-frame
variables, or LLM inputs and outputs, and ``before_send`` removes share tokens
from URLs and transaction names.
"""

import re
from typing import Any

import sentry_sdk

SHARE_PATH = re.compile(r"/r/[^/?#]+")
SHARE_TOKEN = "/r/[token]"

# Request headers worth keeping for diagnosis; everything else is dropped.
KEPT_HEADERS = ["user-agent", "accept-language", "content-type", "hx-request"]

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


def init_sentry(dsn: str, environment: str, **options: Any) -> None:
    if not dsn:
        return
    sentry_sdk.init(
        dsn=dsn,
        environment=environment,
        data_collection=DATA_COLLECTION,
        max_request_body_size="never",
        traces_sample_rate=0,
        before_send=before_send,
        **options,
    )
