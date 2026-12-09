import json
from io import StringIO

import pytest
from django.core.management import call_command

from pantry import catalog
from pantry.models import INGREDIENT_GROUPS, Ingredient

pytestmark = pytest.mark.django_db


@pytest.fixture
def entries():
    """A small catalog in place of the committed data."""
    rows = [
        ("H1", "Linse rot", "Lentil red", True, "H"),
        ("H2", "Linsenmehl", "Lentil flour", False, "H"),
        ("F1", "Kalinka-Beere", "Kalinka berry", True, "F"),
        ("Y1", "Eintopf mit Linsen", "Stew with lentils", True, "Y"),
        ("G1", "Knoblauch roh", "Garlic raw", True, "G"),
    ]
    Ingredient.objects.bulk_create(
        Ingredient(bls_code=c, name_de=de, name_en=en, is_raw=raw, group=g)
        for c, de, en, raw, g in rows
    )


def names(results):
    return [ingredient.display_name for ingredient in results]


def test_the_command_replaces_all_entries_with_the_committed_file(entries):
    data = json.loads(catalog.DATA.read_text(encoding="utf-8"))
    assert all(entry["blsGroup"] in INGREDIENT_GROUPS for entry in data)
    out = StringIO()
    call_command("load_ingredients", stdout=out)
    assert out.getvalue().strip() == f"Loaded {len(data)} ingredients."
    assert Ingredient.objects.count() == len(data)
    assert not Ingredient.objects.filter(bls_code="H1").exists()
    assert Ingredient.objects.filter(name_de="Salz").exists()


def test_search_ranks_prefix_then_word_start_then_infix(entries):
    assert names(catalog.search("lin", "de")) == [
        "Linse rot",
        "Linsenmehl",
        "Eintopf mit Linsen",
        "Kalinka-Beere",
    ]


def test_search_uses_the_ui_language(entries):
    results = catalog.search("lentil", "en")
    assert names(results) == ["Lentil red", "Lentil flour", "Stew with lentils"]
    assert results[0].group_label == INGREDIENT_GROUPS["H"]
    assert catalog.search("lentil", "de") == []


def test_search_tolerates_typos_from_four_characters(entries):
    assert names(catalog.search("knoblach", "de")) == ["Knoblauch roh"]


def test_search_needs_two_characters(entries):
    assert catalog.search(" l ", "de") == []


def test_search_leaves_out_excluded_names_and_the_query_itself(entries):
    results = names(catalog.search("LIN", "de", exclude={"linse rot"}))
    assert "Linse rot" not in results and "Linsenmehl" in results
    assert "Linsenmehl" not in names(catalog.search("linsenmehl", "de"))


def test_search_offers_at_most_eight_suggestions():
    Ingredient.objects.bulk_create(
        Ingredient(
            bls_code=f"B{i}", name_de=f"Bohne {i}", name_en=f"Bean {i}", is_raw=True, group="H"
        )
        for i in range(10)
    )
    assert len(catalog.search("bohne", "de")) == 8


def test_search_puts_raw_foods_then_shorter_names_first_when_otherwise_equal():
    rows = [
        ("R1", "Reis gegart", False),
        ("R2", "Reis basmati", True),
        ("R3", "Reis zart", True),
    ]
    Ingredient.objects.bulk_create(
        Ingredient(bls_code=c, name_de=de, name_en=de, is_raw=raw, group="C") for c, de, raw in rows
    )
    # Without the raw order, the shorter cooked "Reis gegart" would come before "Reis basmati";
    # without the length order, "Reis basmati" would come before "Reis zart" alphabetically.
    assert names(catalog.search("reis", "de")) == ["Reis zart", "Reis basmati", "Reis gegart"]


def test_search_treats_the_query_as_text_not_a_pattern(entries):
    assert catalog.search(".*", "de") == []
    assert catalog.search("%", "de") == []
    assert "Linse rot" in names(catalog.search("(lin", "de"))
