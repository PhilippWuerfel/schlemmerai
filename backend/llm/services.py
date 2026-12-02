"""LLM services. Other apps use only these and the types in llm.schemas.

Every call needs a verified email and counts against the user's daily limit
(docs/decisions/account-access.md) before the provider is asked.
"""

from collections.abc import AsyncIterator
from datetime import datetime, time

import sentry_sdk
from asgiref.sync import sync_to_async
from django.conf import settings
from django.db import transaction
from django.utils import timezone
from pydantic_ai.messages import ModelMessage, ModelRequest, ModelResponse, TextPart

from accounts.models import User
from accounts.services import has_verified_email
from llm import constraints
from llm.agents import (
    LANGUAGES,
    chat_agent,
    chat_instructions,
    chat_model,
    recipe_agent,
    recipe_model,
)
from llm.models import LlmCall
from llm.schemas import (
    ChatRequest,
    Done,
    GenerationRequest,
    Insufficient,
    InsufficientPantry,
    RecipeBatch,
    RecipeReady,
)

# The chat sends at most this many earlier turns (user and assistant).
CHAT_HISTORY_TURNS = 10


class LlmUnavailable(Exception):
    """The user may not call the LLM now; `reason` is "unverified" or "limit"."""

    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason


def calls_today(user: User) -> int:
    start = timezone.make_aware(datetime.combine(timezone.localdate(), time.min))
    return LlmCall.objects.filter(user=user, created_at__gte=start).count()


def calls_left(user: User) -> int:
    return max(settings.AI_DAILY_LIMIT - calls_today(user), 0)


@transaction.atomic
def reserve_call(user: User, kind: str) -> LlmCall:
    """Check the gate and the daily limit, then count the call."""
    if not has_verified_email(user):
        raise LlmUnavailable("unverified")
    # Locks the user row, so parallel requests cannot both take the last call.
    User.objects.select_for_update().get(pk=user.pk)
    if calls_today(user) >= settings.AI_DAILY_LIMIT:
        raise LlmUnavailable("limit")
    return LlmCall.objects.create(user=user, kind=kind)


def record_usage(call: LlmCall, done: Done) -> None:
    call.input_tokens = done.input_tokens
    call.output_tokens = done.output_tokens
    call.save(update_fields=["input_tokens", "output_tokens"])


def recipe_prompt(request: GenerationRequest) -> str:
    """The per-request context blocks; hard constraints come first."""
    time_budget = f"{request.max_minutes} minutes" if request.max_minutes else "any"
    lines = [
        f"Language: {LANGUAGES.get(request.language, request.language)}",
        f"Diet: {request.diet}",
        f"Excluded ingredients: {', '.join(request.excluded) or 'none'}",
        f"Time budget: {time_budget}",
        f"Servings: {request.servings}",
        f"Pantry-only mode: {'on' if request.pantry_only else 'off'}",
        f"Pantry: {', '.join(request.pantry) or 'empty'}",
        "",
        f"Wish: {request.wish}",
    ]
    lines += [f"Follow-up: {follow_up}" for follow_up in request.follow_ups]
    if request.shown_titles:
        lines.append(f"Already shown, do not repeat: {'; '.join(request.shown_titles)}")
    return "\n".join(lines)


async def stream_generation(
    user: User, request: GenerationRequest
) -> AsyncIterator[RecipeReady | Insufficient | Done]:
    """Yield each recipe once complete and checked, then the end of the batch.

    A recipe is complete when the next one has started; the last one when the
    validated output arrives. A broken hard constraint raises
    `constraints.ConstraintViolation`; recipes yielded before stay shown only
    as long as the caller keeps them.
    """
    call = await sync_to_async(reserve_call)(user, LlmCall.Kind.GENERATION)
    sent = 0
    with sentry_sdk.isolation_scope():
        sentry_sdk.new_trace()
        with sentry_sdk.start_span(
            name="llm.generation",
            attributes={
                "sentry.op": "llm.generation",
                "llm.kind": LlmCall.Kind.GENERATION,
                "llm.pantry_only": request.pantry_only,
                "llm.language": request.language,
            },
            parent_span=None,
        ) as span:
            outcome = "error"
            try:
                async with recipe_agent.run_stream(
                    recipe_prompt(request), model=recipe_model(request)
                ) as run:
                    async for partial in run.stream_output(debounce_by=None):
                        if isinstance(partial, RecipeBatch):
                            for recipe in partial.recipes[sent:-1]:
                                constraints.check(recipe, request)
                                yield RecipeReady(index=sent, recipe=recipe)
                                sent += 1
                    output = await run.get_output()
                    done = Done(
                        input_tokens=run.usage.input_tokens,
                        output_tokens=run.usage.output_tokens,
                    )
                await sync_to_async(record_usage)(call, done)
                if isinstance(output, InsufficientPantry):
                    if not request.pantry_only:
                        raise constraints.ConstraintViolation(
                            "insufficient pantry outside pantry-only mode"
                        )
                    outcome = "insufficient_pantry"
                    yield Insufficient(message=output.message)
                else:
                    for recipe in output.recipes[sent:]:
                        constraints.check(recipe, request)
                        yield RecipeReady(index=sent, recipe=recipe)
                        sent += 1
                    outcome = "recipes"
                yield done
            except constraints.ConstraintViolation:
                outcome = "constraint_violation"
                raise
            finally:
                span.set_attribute("llm.outcome", outcome)


def chat_history(request: ChatRequest) -> list[ModelMessage]:
    turns = request.history[-CHAT_HISTORY_TURNS:]
    return [
        ModelRequest.user_text_prompt(turn.text)
        if turn.role == "user"
        else ModelResponse(parts=[TextPart(turn.text)])
        for turn in turns
    ]


async def stream_answer(user: User, request: ChatRequest) -> AsyncIterator[str | Done]:
    """Yield the answer as Markdown text pieces, then the token usage."""
    call = await sync_to_async(reserve_call)(user, LlmCall.Kind.CHAT)
    with sentry_sdk.isolation_scope():
        sentry_sdk.new_trace()
        with sentry_sdk.start_span(
            name="llm.chat",
            attributes={
                "sentry.op": "llm.chat",
                "llm.kind": LlmCall.Kind.CHAT,
                "llm.language": request.language,
            },
            parent_span=None,
        ) as span:
            outcome = "error"
            try:
                async with chat_agent.run_stream(
                    request.question,
                    message_history=chat_history(request),
                    instructions=chat_instructions(request),
                    model=chat_model(request),
                ) as run:
                    async for piece in run.stream_text(delta=True, debounce_by=None):
                        yield piece
                    done = Done(
                        input_tokens=run.usage.input_tokens,
                        output_tokens=run.usage.output_tokens,
                    )
                await sync_to_async(record_usage)(call, done)
                outcome = "answer"
                yield done
            finally:
                span.set_attribute("llm.outcome", outcome)
