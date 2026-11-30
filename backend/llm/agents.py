"""The recipe and chat agents and their models (configured, or fake)."""

from django.conf import settings
from pydantic_ai import Agent, ModelRetry, NativeOutput, RunContext
from pydantic_ai.models import Model
from pydantic_ai.models.function import FunctionModel

from llm import fake, styles
from llm.schemas import BATCH_SIZE, ChatRequest, GenerationRequest, InsufficientPantry, RecipeBatch

LANGUAGES = {"de": "German", "en": "English"}

# Stable for every request, so it can be cached; per-request data goes into
# the user prompt (llm.services.recipe_prompt).
RECIPE_INSTRUCTIONS = """\
You are a home-cooking assistant. Suggest exactly three distinct, complete
recipes that fit the user's request.

Rules, in order of priority:
1. Hard constraints: never use an excluded ingredient, respect the diet, the
   time budget, and the number of servings. In pantry-only mode use only
   pantry ingredients, also in the steps. If three distinct recipes are
   impossible in pantry-only mode, answer with InsufficientPantry instead;
   never answer with it otherwise.
2. The user's wish and follow-ups; a follow-up adds to the wish.
3. The cooking style below.

Never repeat a title the user has already seen. List every ingredient the
steps use. Write in the user's language.
"""

INSTRUCTIONS = f"{RECIPE_INSTRUCTIONS}\n{styles.DEFAULT.prompt_block()}"

CHAT_INSTRUCTIONS = """\
You answer questions about one recipe, shown below, for a home cook. Answer in
short, practical prose (Markdown without links or images). You cannot change
the recipe: when the user wants it changed, explain what to change and tell
them they can edit the recipe themselves. Respect their diet and excluded
ingredients in every suggestion. Write in the user's language.
"""

recipe_agent = Agent(
    output_type=NativeOutput([RecipeBatch, InsufficientPantry]),
    instructions=INSTRUCTIONS,
    model_settings={"max_tokens": 8000},
    # One request per batch: an invalid answer fails instead of being retried.
    retries=0,
)

chat_agent = Agent(output_type=str, model_settings={"max_tokens": 1024}, retries=0)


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


def chat_instructions(request: ChatRequest) -> str:
    """Stable for one conversation, so it can be cached across its turns."""
    return "\n".join(
        [
            CHAT_INSTRUCTIONS,
            f"Language: {LANGUAGES.get(request.language, request.language)}",
            f"Diet: {request.diet}",
            f"Excluded ingredients: {', '.join(request.excluded) or 'none'}",
            "",
            "Recipe:",
            request.recipe.model_dump_json(indent=1),
        ]
    )


def recipe_model(request: GenerationRequest) -> Model | str:
    if not settings.ANTHROPIC_API_KEY:
        return FunctionModel(stream_function=fake.recipe_streamer(request))
    return settings.AI_RECIPE_MODEL


def chat_model(request: ChatRequest) -> Model | str:
    if not settings.ANTHROPIC_API_KEY:
        return FunctionModel(stream_function=fake.chat_streamer(request))
    return settings.AI_CHAT_MODEL
