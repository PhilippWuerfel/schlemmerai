"""Fake models used without an API key: schema-valid answers built from the request.

They obey the hard constraints, so the app behaves as with a real model:
pantry-only mode with fewer than MIN_PANTRY items answers "insufficient", as a
fresh pantry (the four starter basics) does.
"""

import json

from llm.schemas import (
    BATCH_SIZE,
    ChatRequest,
    GenerationRequest,
    Ingredient,
    InsufficientPantry,
    Origin,
    Recipe,
    RecipeBatch,
)

CHUNK = 40
MIN_PANTRY = 5


def native_output_json(kind: str, data: dict) -> str:
    """The JSON shape Pydantic AI expects for a union native output."""
    return json.dumps({"result": {"kind": kind, "data": data}}, ensure_ascii=False)


async def stream_chunks(text: str):
    for start in range(0, len(text), CHUNK):
        yield text[start : start + CHUNK]


def fake_recipe(request: GenerationRequest, number: int) -> Recipe:
    usable = [name for name in request.pantry if name not in request.excluded][:2]
    ingredients = [
        Ingredient(name=name, amount="1 handful", pantry_item=name, origin=Origin.PLANT)
        for name in usable
    ]
    if not request.pantry_only:
        ingredients.append(
            Ingredient(name="Fresh herbs", amount="1 bunch", pantry_item=None, origin=Origin.PLANT)
        )
    return Recipe(
        title=f"Fake recipe {number}",
        minutes=min(20, request.max_minutes or 20),
        servings=request.servings,
        ingredients=ingredients,
        steps=["Prepare the ingredients.", "Cook everything together."],
    )


def fake_answer(request: GenerationRequest) -> str:
    if request.pantry_only and len(request.pantry) < MIN_PANTRY:
        insufficient = InsufficientPantry(message="Fake answer: add a few more ingredients.")
        return native_output_json("InsufficientPantry", insufficient.model_dump())
    # Numbered after the titles already shown, so follow-ups get new ones.
    first = len(request.shown_titles) + 1
    batch = RecipeBatch(
        recipes=[fake_recipe(request, first + n) for n in range(BATCH_SIZE)],
    )
    return native_output_json("RecipeBatch", batch.model_dump())


def recipe_streamer(request: GenerationRequest):
    async def stream(messages, info):
        async for chunk in stream_chunks(fake_answer(request)):
            yield chunk

    return stream


def chat_streamer(request: ChatRequest):
    async def stream(messages, info):
        answer = f"A fake answer about **{request.recipe.title}**.\n\n- No model was asked."
        async for chunk in stream_chunks(answer):
            yield chunk

    return stream
