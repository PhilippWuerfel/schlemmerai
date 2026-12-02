"""Property-based tests for the ingredient lists (docs/specs/pantry.md).

Each test states a rule from the spec and lets Hypothesis search for an
input that breaks it.
"""

import sys

import pytest
from django.test import Client
from django.urls import reverse
from hypothesis import example, given, settings
from hypothesis import strategies as st

from accounts.tests.factories import UserFactory
from pantry import services
from pantry.catalog import normalize
from pantry.models import PantryItem

pytestmark = pytest.mark.django_db

# Characters a browser can send: valid UTF-8 (no lone surrogates), without
# NUL (Django's CharField rejects it).
sendable = st.characters(codec="utf-8", exclude_characters="\x00")

# Names as the picker form hands them to the services: sendable text,
# whitespace collapsed, 1 to 200 characters.
names = st.text(sendable, min_size=1, max_size=200).map(normalize).filter(bool)

# The test database makes single examples slower than Hypothesis' default
# 200 ms deadline at times; speed is not what these tests check.
db_settings = settings(deadline=None)


@db_settings
@example(name="Maß", variant=str.upper)  # the spec's own counterexample
@given(name=names, variant=st.sampled_from([str.lower, str.upper, str.swapcase]))
def test_a_name_appears_once_ignoring_case(name, variant):
    # The oracle: names are the same when equal once lowercased (the spec). A
    # few characters do not survive a case round trip ("ß".upper() is "SS",
    # "µ".upper() is Greek "Μ", which lowercases to "μ"); those names differ.
    same = variant(name).lower() == name.lower()
    # A fresh user per example: the test's database transaction spans all
    # examples, so a shared user would carry items from one to the next.
    user = UserFactory()
    assert services.add_item(PantryItem, user, name)

    assert services.add_item(PantryItem, user, variant(name)) == (not same)
    assert services.list_items(PantryItem, user).count() == (1 if same else 2)


# Characters whose case mapping changes their length or does not round-trip
# ("ß".upper() is "SS"): where implementations of "ignoring case" tend to
# differ. Computed from Python's tables, not picked by hand; uniform text
# almost never contains them.
CASE_IRREGULAR = sorted(
    c
    for c in map(chr, range(1, sys.maxunicode + 1))
    if len(c.lower()) != 1
    or len(c.upper()) != 1
    or c.upper().lower() != c.lower()
    or c.lower().upper() != c.upper()
)
tricky_names = (
    st.text(
        st.one_of(st.sampled_from(CASE_IRREGULAR), sendable),
        min_size=1,
        max_size=200,
    )
    .map(normalize)
    .filter(bool)
)


@st.composite
def stored_and_typed(draw):
    """A name in the list and a text typed into the picker afterwards."""
    stored = draw(st.one_of(names, tricky_names))
    case_variant = "".join(draw(st.sampled_from([c, c.lower(), c.upper()])) for c in stored)
    # The form takes up to 200 characters, and case mapping can lengthen a
    # name ("ß" -> "SS"); an unrelated name is always valid.
    candidates = [normalize(case_variant), draw(names)]
    return stored, draw(st.sampled_from([t for t in candidates if len(t) <= 200]))


@db_settings
# Python and Postgres lowercase these differently; random search rarely
# finds them. "İ" is "i̇" (i + combining dot) in Python, "i" in Postgres;
# Python lowercases a word-final "Σ" to "ς", Postgres to "σ".
@example(pair=("İ", "i̇"), kind="pantry")
@example(pair=("İ", "i"), kind="pantry")
@example(pair=("ΑΣ", "ασ"), kind="pantry")
@given(pair=stored_and_typed(), kind=st.sampled_from(["pantry", "excluded"]))
def test_the_picker_says_already_in_the_list_exactly_when_adding_changes_nothing(pair, kind):
    # Two parts answer "is this name already in the list?": the search view
    # (in Python) and the database constraint, through the add view. The
    # property needs no definition of "same": the answers must agree.
    stored, typed = pair
    client = Client()  # not the pytest fixture: one client per example
    client.force_login(UserFactory())
    assert client.post(reverse(f"{kind}_add"), {"name": stored}).status_code == 200

    search = client.get(reverse(f"{kind}_search"), {"name": typed}, HTTP_HX_REQUEST="true")
    says_duplicate = search.context["duplicate"] is not None
    add = client.post(reverse(f"{kind}_add"), {"name": typed}, HTTP_HX_REQUEST="true")

    assert says_duplicate == (add.status_code == 204)
