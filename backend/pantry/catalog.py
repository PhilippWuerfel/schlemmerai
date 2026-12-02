"""Ingredient suggestions for the picker, from backend/pantry/data/ingredients.json.

The file is produced outside the app (tools/ingredients-ingest) and copied in;
each entry looks like {"blsCode": "G561100", "nameDe": "Tomate roh",
"nameEn": "Tomato raw", "isRaw": true, "blsGroup": "G"}. The
`load_ingredients` management command loads it into `Ingredient`.
"""

import json
import re
from collections.abc import Collection
from pathlib import Path

from django.contrib.postgres.search import TrigramWordSimilarity
from django.db import transaction
from django.db.models import BooleanField, ExpressionWrapper, F, Q, Value
from django.db.models.functions import Length, Lower

from pantry.models import Ingredient, name_field

DATA = Path(__file__).resolve().parent / "data" / "ingredients.json"
MIN_QUERY_LENGTH = 2
# Shorter queries match fuzzily almost anything ("lin" ~ "lieblich").
MIN_FUZZY_LENGTH = 4
SEARCH_LIMIT = 8


def normalize(text: str) -> str:
    """Collapse runs of whitespace; used for queries and stored names alike."""
    return " ".join(text.split())


@transaction.atomic
def load_ingredients() -> int:
    """Replace all suggestions with the file's entries; returns their number."""
    entries = json.loads(DATA.read_text(encoding="utf-8"))
    Ingredient.objects.all().delete()
    Ingredient.objects.bulk_create(
        [
            Ingredient(
                bls_code=entry["blsCode"],
                name_de=entry["nameDe"],
                name_en=entry["nameEn"],
                is_raw=entry["isRaw"],
                group=entry["blsGroup"],
            )
            for entry in entries
        ],
        batch_size=1000,
    )
    return len(entries)


def search(query: str, language: str | None, exclude: Collection[str] = ()) -> list[Ingredient]:
    """Ingredients whose name in the UI language matches `query`, best first.

    Matches contain the query; from MIN_FUZZY_LENGTH characters, trigram word
    similarity also matches typos. Ranking: name starts with the query, then
    a word in it does, then similarity, then raw foods, then shorter names.
    `exclude` holds names lowercased by the database (`services.item_names`)
    to leave out (already in the list); the query itself is left out too,
    because the picker offers it as typed.
    Each result carries `display_name`.
    """
    query = normalize(query)
    if len(query) < MIN_QUERY_LENGTH:
        return []
    field = name_field(language)
    word_start = r"(^|[^[:alnum:]])" + re.escape(query)
    match = Q(**{f"{field}__icontains": query})
    if len(query) >= MIN_FUZZY_LENGTH:
        match |= Q(**{f"{field}__trigram_word_similar": query})
    return list(
        Ingredient.objects.annotate(lower_name=Lower(field))
        .exclude(lower_name__in=exclude)
        .exclude(lower_name=Lower(Value(query)))
        .filter(match)
        .annotate(
            display_name=F(field),
            prefix=ExpressionWrapper(
                Q(**{f"{field}__istartswith": query}), output_field=BooleanField()
            ),
            word_start=ExpressionWrapper(
                Q(**{f"{field}__iregex": word_start}), output_field=BooleanField()
            ),
            similarity=TrigramWordSimilarity(query, field),
        )
        .order_by("-prefix", "-word_start", "-similarity", "-is_raw", Length(field), field)[
            :SEARCH_LIMIT
        ]
    )
