"""Property-based tests for the ingredient lists (docs/specs/pantry.md).

Each test states a rule from the spec and lets Hypothesis search for an
input that breaks it.
"""

import pytest
from hypothesis import example, given, settings
from hypothesis import strategies as st

from accounts.tests.factories import UserFactory
from pantry import services
from pantry.catalog import normalize
from pantry.models import PantryItem

pytestmark = pytest.mark.django_db

# Names as the picker form hands them to the services: any text without NUL
# (Django's CharField rejects it), whitespace collapsed, 1 to 200 characters.
names = (
    st.text(st.characters(exclude_characters="\x00"), min_size=1, max_size=200)
    .map(normalize)
    .filter(bool)
)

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
