"""Plain Pydantic types of the llm services (no Pydantic AI types here).

The output models double as the JSON schema the recipe model must follow, so
their docstrings and field descriptions are part of the prompt.
"""

from enum import StrEnum
from typing import Annotated, Literal

from pydantic import BaseModel, Field

BATCH_SIZE = 3
MAX_WISH_LENGTH = 500
MAX_QUESTION_LENGTH = 1000


class Origin(StrEnum):
    PLANT = "plant"
    MEAT = "meat"
    FISH = "fish"
    DAIRY = "dairy"
    EGG = "egg"
    HONEY = "honey"


class Ingredient(BaseModel):
    name: str
    amount: str = Field(description="Quantity with unit, e.g. '200 g' or '1 pinch'.")
    pantry_item: str | None = Field(
        description=(
            "The exact pantry entry this ingredient is, copied verbatim, or null if "
            "it is not in the pantry. Only the same ingredient counts: a generic "
            "'Vegetable oil' entry is not 'Sesame oil'."
        )
    )
    origin: Origin = Field(
        description=(
            "Where it comes from. meat includes gelatine, lard, and meat stock; "
            "fish includes seafood and fish sauce."
        )
    )

    @property
    def extra(self) -> bool:
        """Not in the user's pantry."""
        return self.pantry_item is None


class Recipe(BaseModel):
    title: str
    minutes: int = Field(description="Total active and passive cooking time.")
    servings: int
    ingredients: list[Ingredient] = Field(
        description="Everything the steps use, including water, oil, and seasoning."
    )
    steps: list[str]


class RecipeBatch(BaseModel):
    """Exactly three distinct recipes for the request."""

    recipes: list[Recipe]


class InsufficientPantry(BaseModel):
    """Only in pantry-only mode: the pantry cannot yield three recipes."""

    message: str = Field(description="One or two sentences on what is missing.")


class GenerationRequest(BaseModel):
    """One batch: the first wish plus every follow-up, under the same options."""

    wish: str = Field(max_length=MAX_WISH_LENGTH)
    follow_ups: list[Annotated[str, Field(max_length=MAX_WISH_LENGTH)]] = Field(
        default=[], max_length=10
    )
    shown_titles: list[str] = Field(default=[], description="Titles not to repeat.")
    language: str
    pantry: list[str]
    pantry_only: bool
    excluded: list[str]
    diet: str
    servings: int
    max_minutes: int | None


class RecipeReady(BaseModel):
    """Recipe number `index` (0-based) is complete and passed the checks."""

    index: int
    recipe: Recipe


class Insufficient(BaseModel):
    message: str


class Done(BaseModel):
    input_tokens: int
    output_tokens: int


class ChatTurn(BaseModel):
    role: Literal["user", "assistant"]
    text: str


class ChatRequest(BaseModel):
    """A question about one recipe, with the conversation so far (oldest first)."""

    recipe: Recipe
    question: str = Field(max_length=MAX_QUESTION_LENGTH)
    history: list[ChatTurn] = []
    language: str
    diet: str
    excluded: list[str]
