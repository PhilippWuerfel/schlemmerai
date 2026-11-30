from datetime import timedelta

import pytest
from pydantic_ai.exceptions import UnexpectedModelBehavior
from pydantic_ai.models.function import FunctionModel

from accounts.tests.factories import UserFactory
from llm import fake, styles
from llm.agents import INSTRUCTIONS, chat_instructions, recipe_agent
from llm.constraints import ConstraintViolation, violations
from llm.models import LlmCall
from llm.schemas import (
    ChatRequest,
    ChatTurn,
    Done,
    Insufficient,
    Origin,
    RecipeBatch,
    RecipeReady,
)
from llm.services import (
    CHAT_HISTORY_TURNS,
    LlmUnavailable,
    calls_left,
    chat_history,
    recipe_prompt,
    stream_answer,
    stream_generation,
)
from llm.tests.conftest import collect, run_async

# The services count calls in another thread, which must see committed data.
pytestmark = pytest.mark.django_db(transaction=True)


def generate(user, request, model=None, log=None):
    async def run():
        if model is None:
            return await collect(stream_generation(user, request), log)
        with recipe_agent.override(model=model):
            return await collect(stream_generation(user, request), log)

    return run_async(run)


def streaming(text, log=None):
    """A model that streams `text` in chunks and logs when it has finished."""

    async def stream(messages, info):
        async for chunk in fake.stream_chunks(text):
            yield chunk
        if log is not None:
            log.append("stream finished")

    return FunctionModel(stream_function=stream)


def batch_json(request, **changes):
    batch = RecipeBatch(recipes=[fake.fake_recipe(request, n) for n in (1, 2, 3)])
    for index, fields in changes.items():
        batch.recipes[int(index[1:])] = batch.recipes[int(index[1:])].model_copy(update=fields)
    return fake.native_output_json("RecipeBatch", batch.model_dump())


def test_fake_model_streams_a_full_batch_and_counts_the_call(user, request_):
    events = generate(user, request_)

    assert [type(event) for event in events] == [RecipeReady] * 3 + [Done]
    assert [event.index for event in events[:3]] == [0, 1, 2]
    call = LlmCall.objects.get(user=user)
    assert call.kind == LlmCall.Kind.GENERATION
    assert call.output_tokens == events[-1].output_tokens


@pytest.mark.parametrize("pantry_only", [False, True])
def test_fake_recipes_keep_the_hard_constraints(request_, pantry_only):
    request = request_.model_copy(update={"pantry_only": pantry_only, "max_minutes": 15})
    for number in (1, 2, 3):
        assert violations(fake.fake_recipe(request, number), request) == []


def test_recipes_arrive_before_the_stream_ends(user, request_):
    log = []
    generate(user, request_, streaming(batch_json(request_), log), log)

    order = [entry if isinstance(entry, str) else type(entry).__name__ for entry in log]
    assert order == ["RecipeReady", "RecipeReady", "stream finished", "RecipeReady", "Done"]


def test_a_small_pantry_in_pantry_only_mode_yields_guidance(user, request_):
    request = request_.model_copy(update={"pantry_only": True, "pantry": ["Salt", "Water"]})

    events = generate(user, request)

    assert [type(event) for event in events] == [Insufficient, Done]
    assert LlmCall.objects.filter(user=user).count() == 1


def test_guidance_outside_pantry_only_mode_is_rejected_but_counted(user, request_):
    text = fake.native_output_json("InsufficientPantry", {"message": "Too little."})

    with pytest.raises(ConstraintViolation):
        generate(user, request_, streaming(text))
    assert LlmCall.objects.filter(user=user).count() == 1


def test_a_broken_constraint_stops_the_batch(user, request_):
    meat = fake.fake_recipe(request_, 2).ingredients[0].model_copy(update={"origin": Origin.MEAT})
    text = batch_json(request_, r1={"ingredients": [meat]})
    log = []

    with pytest.raises(ConstraintViolation, match="Fake recipe 2"):
        generate(user, request_, streaming(text), log)
    assert [type(event) for event in log] == [RecipeReady]


@pytest.mark.parametrize("titles", [["A", "B"], ["A", "B", "a"]])
def test_a_batch_without_three_distinct_recipes_fails(user, request_, titles):
    recipe = fake.fake_recipe(request_, 1).model_dump()
    batch = {"recipes": [recipe | {"title": title} for title in titles]}

    with pytest.raises(UnexpectedModelBehavior):
        generate(user, request_, streaming(fake.native_output_json("RecipeBatch", batch)))
    assert LlmCall.objects.filter(user=user).count() == 1


def test_unverified_users_cannot_generate(request_):
    unverified = UserFactory(verified=False)

    with pytest.raises(LlmUnavailable, match="unverified"):
        generate(unverified, request_)
    assert not LlmCall.objects.exists()


def test_the_daily_limit_stops_further_calls(user, request_, settings):
    settings.AI_DAILY_LIMIT = 2
    yesterday = LlmCall.objects.create(user=user, kind=LlmCall.Kind.CHAT)
    LlmCall.objects.filter(pk=yesterday.pk).update(created_at=yesterday.created_at - timedelta(1))

    generate(user, request_)
    generate(user, request_)
    with pytest.raises(LlmUnavailable, match="limit"):
        generate(user, request_)
    assert calls_left(user) == 0
    assert calls_left(UserFactory()) == 2


def test_the_prompt_carries_wish_follow_ups_options_and_shown_titles(request_):
    prompt = recipe_prompt(
        request_.model_copy(
            update={
                "max_minutes": None,
                "pantry_only": True,
                "follow_ups": ["no pasta", "make it spicy"],
                "shown_titles": ["Fake recipe 1", "Fake recipe 2"],
            }
        )
    )

    assert "Excluded ingredients: Coriander" in prompt
    assert "Time budget: any" in prompt
    assert "Servings: 2" in prompt
    assert "Pantry-only mode: on" in prompt
    assert "Language: English" in prompt
    assert "Wish: Something with tomatoes\nFollow-up: no pasta\nFollow-up: make it spicy" in prompt
    assert prompt.endswith("do not repeat: Fake recipe 1; Fake recipe 2")


def test_follow_up_batches_get_new_fake_titles(user, request_):
    request = request_.model_copy(update={"shown_titles": ["Fake recipe 1", "Fake recipe 2"]})

    events = generate(user, request)

    assert [event.recipe.title for event in events[:3]] == [
        "Fake recipe 3",
        "Fake recipe 4",
        "Fake recipe 5",
    ]


def test_the_style_module_is_part_of_the_instructions():
    assert styles.DEFAULT.prompt_block() in INSTRUCTIONS
    assert "Vegetables [plant]: ~300 g/day" in INSTRUCTIONS


def chat_request(request, **fields):
    return ChatRequest(
        recipe=fake.fake_recipe(request, 1),
        question="Can I use rice instead?",
        language="en",
        diet="vegetarian",
        excluded=["Coriander"],
        **fields,
    )


def test_chat_streams_an_answer_and_counts_the_call(user, request_):
    events = run_async(lambda: collect(stream_answer(user, chat_request(request_))))

    assert "".join(events[:-1]).startswith("A fake answer about **Fake recipe 1**.")
    assert isinstance(events[-1], Done)
    assert LlmCall.objects.get(user=user).kind == LlmCall.Kind.CHAT


def test_chat_sends_only_the_latest_turns(request_):
    turns = [ChatTurn(role=("user", "assistant")[n % 2], text=str(n)) for n in range(15)]

    history = chat_history(chat_request(request_, history=turns))

    assert len(history) == CHAT_HISTORY_TURNS
    assert history[-1].parts[0].content == "14"


def test_chat_instructions_carry_the_recipe_and_constraints(request_):
    instructions = chat_instructions(chat_request(request_))

    assert "Fake recipe 1" in instructions
    assert "Excluded ingredients: Coriander" in instructions
    assert "You cannot change" in instructions
