"""The fake recipe model used without an API key: a fixed, schema-valid batch."""

import json

from llm.schemas import BATCH_SIZE, Ingredient, Recipe, RecipeBatch

CHUNK = 40

FAKE_BATCH = RecipeBatch(
    recipes=[
        Recipe(
            title=f"Test recipe {n}",
            minutes=20,
            servings=2,
            ingredients=[
                Ingredient(name="Salt", amount="1 pinch", extra=False),
                Ingredient(name="Pasta", amount="200 g", extra=True),
            ],
            steps=["Bring water to a boil.", "Cook the pasta and salt it."],
        )
        for n in range(1, BATCH_SIZE + 1)
    ]
)


def native_output_json(kind: str, data: dict) -> str:
    """The JSON shape Pydantic AI expects for a union native output."""
    return json.dumps({"result": {"kind": kind, "data": data}}, ensure_ascii=False)


async def stream_chunks(text: str):
    for start in range(0, len(text), CHUNK):
        yield text[start : start + CHUNK]


async def stream_batch(messages, info):
    async for chunk in stream_chunks(native_output_json("RecipeBatch", FAKE_BATCH.model_dump())):
        yield chunk
