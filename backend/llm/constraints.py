"""Hard constraints checked in code on every generated recipe.

The prompt asks the model to respect them; this check catches the answers
that do not. Exclusions are matched word by word (with simple plural forms),
so a German compound such as "Korianderblätter" for "Koriander" is not caught;
the prompt remains the first line of defence there.
"""

import re

from llm.schemas import GenerationRequest, Origin, Recipe

FORBIDDEN_ORIGINS = {
    "omnivore": set(),
    "pescetarian": {Origin.MEAT},
    "vegetarian": {Origin.MEAT, Origin.FISH},
    "vegan": {Origin.MEAT, Origin.FISH, Origin.DAIRY, Origin.EGG, Origin.HONEY},
}

PLURAL_ENDINGS = ("s", "es", "n", "en", "e")


class ConstraintViolation(Exception):
    """The model's answer broke a hard constraint; nothing of it may be kept."""


def words(text: str) -> list[str]:
    return re.findall(r"\w+", text.casefold())


def same_word(a: str, b: str) -> bool:
    short, long = sorted((a, b), key=len)
    return short == long or any(long == short + ending for ending in PLURAL_ENDINGS)


def mentions(text: str, term: str) -> bool:
    """Every word of `term` appears in `text`, ignoring case and plural forms."""
    text_words = words(text)
    term_words = words(term)
    return bool(term_words) and all(
        any(same_word(term_word, word) for word in text_words) for term_word in term_words
    )


def violations(recipe: Recipe, request: GenerationRequest) -> list[str]:
    found = []
    if recipe.servings != request.servings:
        found.append(f"serves {recipe.servings}, not {request.servings}")
    if request.max_minutes is not None and recipe.minutes > request.max_minutes:
        found.append(f"takes {recipe.minutes} minutes, over {request.max_minutes}")
    if recipe.title.casefold() in {title.casefold() for title in request.shown_titles}:
        found.append("repeats a title already shown")

    pantry = {name.casefold() for name in request.pantry}
    forbidden = FORBIDDEN_ORIGINS[request.diet]
    for ingredient in recipe.ingredients:
        if ingredient.pantry_item is not None and ingredient.pantry_item.casefold() not in pantry:
            found.append(f"{ingredient.name}: pantry entry {ingredient.pantry_item!r} not found")
        if request.pantry_only and ingredient.pantry_item is None:
            found.append(f"{ingredient.name}: not in the pantry")
        if ingredient.origin in forbidden:
            found.append(f"{ingredient.name}: {ingredient.origin} does not fit {request.diet}")

    texts = [ingredient.name for ingredient in recipe.ingredients] + recipe.steps
    for term in request.excluded:
        if any(mentions(text, term) for text in texts):
            found.append(f"uses excluded {term!r}")
    return found


def check(recipe: Recipe, request: GenerationRequest) -> None:
    found = violations(recipe, request)
    if found:
        raise ConstraintViolation(f"{recipe.title}: {'; '.join(found)}")
