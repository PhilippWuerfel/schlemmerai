import asyncio
from concurrent.futures import ThreadPoolExecutor

import pytest
from pydantic_ai.exceptions import UnexpectedModelBehavior
from pydantic_ai.models.function import FunctionModel

from llm import fake, styles
from llm.agents import INSTRUCTIONS, recipe_agent
from llm.schemas import Done, GenerationRequest, Insufficient, RecipeReady
from llm.services import recipe_prompt, stream_generation

REQUEST = GenerationRequest(
    wish="Something with tomatoes",
    language="en",
    pantry=["Salt", "Tomatoes"],
    pantry_only=False,
    excluded=["Coriander"],
    diet="vegetarian",
    servings=2,
    max_minutes=30,
)


def run_async(function):
    """Run in a fresh thread: Playwright keeps an event loop running in the
    test thread once an E2E test has started, so asyncio.run fails there."""
    with ThreadPoolExecutor(max_workers=1) as pool:
        return pool.submit(asyncio.run, function()).result()


def collect(request=REQUEST):
    async def run():
        return [event async for event in stream_generation(request)]

    return run_async(run)


def streaming(text, log):
    """A model that streams `text` in chunks and logs when it has finished."""

    async def stream(messages, info):
        async for chunk in fake.stream_chunks(text):
            yield chunk
        log.append("stream finished")

    return FunctionModel(stream_function=stream)


def test_fake_model_streams_a_full_batch():
    events = collect()

    assert [type(event) for event in events] == [RecipeReady] * 3 + [Done]
    assert [event.index for event in events[:3]] == [0, 1, 2]
    assert events[0].recipe == fake.FAKE_BATCH.recipes[0]


def test_recipes_arrive_before_the_stream_ends():
    log = []
    text = fake.native_output_json("RecipeBatch", fake.FAKE_BATCH.model_dump())

    async def run():
        with recipe_agent.override(model=streaming(text, log)):
            async for event in stream_generation(REQUEST):
                if isinstance(event, RecipeReady):
                    log.append(event.index)

    run_async(run)

    assert log == [0, 1, "stream finished", 2]


def test_insufficient_pantry_yields_no_recipes():
    text = fake.native_output_json("InsufficientPantry", {"message": "Not enough in the pantry."})

    async def run():
        with recipe_agent.override(model=streaming(text, [])):
            return [event async for event in stream_generation(REQUEST)]

    events = run_async(run)

    assert [type(event) for event in events] == [Insufficient, Done]
    assert events[0].message == "Not enough in the pantry."


@pytest.mark.parametrize("titles", [["A", "B"], ["A", "B", "a"]])
def test_a_batch_without_three_distinct_recipes_fails(titles):
    recipe = fake.FAKE_BATCH.recipes[0].model_dump()
    batch = {"recipes": [recipe | {"title": title} for title in titles]}
    text = fake.native_output_json("RecipeBatch", batch)

    async def run():
        with recipe_agent.override(model=streaming(text, [])):
            return [event async for event in stream_generation(REQUEST)]

    with pytest.raises(UnexpectedModelBehavior):
        run_async(run)


def test_prompt_carries_the_request():
    prompt = recipe_prompt(REQUEST.model_copy(update={"max_minutes": None, "pantry_only": True}))

    assert "Excluded ingredients: Coriander" in prompt
    assert "Time budget: any" in prompt
    assert "Pantry-only mode: on" in prompt
    assert "Pantry: Salt, Tomatoes" in prompt
    assert prompt.endswith("Wish: Something with tomatoes")


def test_the_style_module_is_part_of_the_instructions():
    assert styles.DEFAULT.prompt_block() in INSTRUCTIONS
