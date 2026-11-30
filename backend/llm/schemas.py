"""Plain Pydantic types of the llm services (no Pydantic AI types here).

The output models double as the JSON schema the recipe model must follow, so
their docstrings and field descriptions are part of the prompt.
"""

from pydantic import BaseModel, Field

BATCH_SIZE = 3


class Ingredient(BaseModel):
    name: str
    amount: str = Field(description="Quantity with unit, e.g. '200 g' or '1 pinch'.")
    extra: bool = Field(description="True if the ingredient is not in the user's pantry.")


class Recipe(BaseModel):
    title: str
    minutes: int = Field(description="Total active and passive cooking time.")
    servings: int
    ingredients: list[Ingredient]
    steps: list[str]


class RecipeBatch(BaseModel):
    """Exactly three distinct recipes for the request."""

    recipes: list[Recipe]


class InsufficientPantry(BaseModel):
    """Only in pantry-only mode: the pantry cannot yield three recipes."""

    message: str = Field(description="One or two sentences on what is missing.")


class GenerationRequest(BaseModel):
    wish: str
    language: str
    pantry: list[str]
    pantry_only: bool
    excluded: list[str]
    diet: str
    servings: int
    max_minutes: int | None


class RecipeReady(BaseModel):
    """Recipe number `index` (0-based) is complete and validated."""

    index: int
    recipe: Recipe


class Insufficient(BaseModel):
    message: str


class Done(BaseModel):
    input_tokens: int
    output_tokens: int
