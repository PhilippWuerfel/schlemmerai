"""The recipe agent and its model (the configured one, or the fake one)."""

from django.conf import settings
from pydantic_ai import Agent, ModelRetry, NativeOutput, RunContext
from pydantic_ai.models import Model
from pydantic_ai.models.function import FunctionModel

from llm import fake, styles
from llm.schemas import BATCH_SIZE, InsufficientPantry, RecipeBatch

# Stable for every request, so it can be cached; per-request data goes into
# the user prompt (llm.services.recipe_prompt).
RECIPE_INSTRUCTIONS = """\
You are a home-cooking assistant. Suggest exactly three distinct, complete
recipes that fit the user's request.

Rules, in order of priority:
1. Hard constraints: never use an excluded ingredient, respect the diet and the
   time budget. In pantry-only mode use only pantry ingredients, also in the
   steps; "cooking oil" does not imply "sesame oil". If three distinct recipes
   are impossible in pantry-only mode, answer with InsufficientPantry instead.
2. The user's wish.
3. The cooking style below.

Mark every ingredient that is not in the pantry as extra. Write in the user's
language.
"""

INSTRUCTIONS = f"{RECIPE_INSTRUCTIONS}\n{styles.DEFAULT.prompt_block()}"

recipe_agent = Agent(
    output_type=NativeOutput([RecipeBatch, InsufficientPantry]),
    instructions=INSTRUCTIONS,
    model_settings={"max_tokens": 8000},
    # One request per batch: an invalid answer fails instead of being retried.
    retries=0,
)


@recipe_agent.output_validator
def require_full_batch(
    ctx: RunContext, output: RecipeBatch | InsufficientPantry
) -> RecipeBatch | InsufficientPantry:
    # Checked here, not in the schema: a length constraint would hold back
    # every partial output until the last recipe has started.
    if ctx.partial_output or isinstance(output, InsufficientPantry):
        return output
    titles = {recipe.title.casefold() for recipe in output.recipes}
    if len(output.recipes) != BATCH_SIZE or len(titles) != BATCH_SIZE:
        raise ModelRetry(f"Return exactly {BATCH_SIZE} recipes with distinct titles.")
    return output


def recipe_model() -> Model | str:
    if not settings.ANTHROPIC_API_KEY:
        return FunctionModel(stream_function=fake.stream_batch)
    return settings.AI_RECIPE_MODEL
