"""LLM services. Other apps use only these and the types in llm.schemas."""

from collections.abc import AsyncIterator

from llm.agents import recipe_agent, recipe_model
from llm.schemas import (
    Done,
    GenerationRequest,
    Insufficient,
    InsufficientPantry,
    RecipeBatch,
    RecipeReady,
)


def recipe_prompt(request: GenerationRequest) -> str:
    time_budget = f"{request.max_minutes} minutes" if request.max_minutes else "any"
    return "\n".join(
        [
            f"Language: {request.language}",
            f"Diet: {request.diet}",
            f"Excluded ingredients: {', '.join(request.excluded) or 'none'}",
            f"Time budget: {time_budget}",
            f"Servings: {request.servings}",
            f"Pantry-only mode: {'on' if request.pantry_only else 'off'}",
            f"Pantry: {', '.join(request.pantry) or 'empty'}",
            "",
            f"Wish: {request.wish}",
        ]
    )


async def stream_generation(
    request: GenerationRequest,
) -> AsyncIterator[RecipeReady | Insufficient | Done]:
    """Yield each recipe once complete, then the end of the batch.

    A recipe is complete when the next one has started; the last one when the
    validated output arrives.
    """
    sent = 0
    async with recipe_agent.run_stream(recipe_prompt(request), model=recipe_model()) as run:
        async for partial in run.stream_output(debounce_by=None):
            if isinstance(partial, RecipeBatch):
                for recipe in partial.recipes[sent:-1]:
                    yield RecipeReady(index=sent, recipe=recipe)
                    sent += 1
        output = await run.get_output()
        usage = run.usage
    if isinstance(output, InsufficientPantry):
        yield Insufficient(message=output.message)
    else:
        for recipe in output.recipes[sent:]:
            yield RecipeReady(index=sent, recipe=recipe)
            sent += 1
    yield Done(input_tokens=usage.input_tokens, output_tokens=usage.output_tokens)
