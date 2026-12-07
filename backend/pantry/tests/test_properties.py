"""Property-based tests for the ingredient lists (docs/specs/pantry.md).

Each test states a rule from the spec and lets Hypothesis search for an
input that breaks it.
"""

import sys

import pytest
from django.db import connection
from django.test import Client
from django.urls import reverse
from hypothesis import example, given, settings
from hypothesis import strategies as st
from hypothesis.stateful import (
    Bundle,
    RuleBasedStateMachine,
    invariant,
    multiple,
    precondition,
    rule,
    run_state_machine_as_test,
)

from accounts.tests.factories import UserFactory
from pantry import services
from pantry.catalog import normalize
from pantry.models import ExcludedIngredient, PantryItem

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
# Python lowercases "İ" to "i̇" (i + combining dot), the database to "i".
@example(name="İ", variant=str.lower)
@given(name=names, variant=st.sampled_from([str.lower, str.upper, str.swapcase]))
def test_a_name_appears_once_ignoring_case(name, variant):
    # The oracle: names are the same when equal once lowercased (the spec), by
    # the database, whose unique constraint decides. A few characters do not
    # survive a case round trip ("ß".upper() is "SS", "µ".upper() is Greek
    # "Μ", which lowercases to "μ"); those names differ.
    same = db_lower(variant(name)) == db_lower(name)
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


MODELS = {"pantry": PantryItem, "excluded": ExcludedIngredient}
users = st.sampled_from([0, 1])
kinds = st.sampled_from(list(MODELS))


def db_lower(name):
    """The name lowercased by the database: the unique constraint's judge."""
    with connection.cursor() as cursor:
        cursor.execute("SELECT lower(%s)", [name])
        return cursor.fetchone()[0]


def case_variants(name):
    """The name with each character as is, lowercased, or uppercased."""
    return (
        st.tuples(*(st.sampled_from([c, c.lower(), c.upper()]) for c in name))
        .map(lambda chars: normalize("".join(chars)))
        .filter(lambda variant: 0 < len(variant) <= 200)  # "ß" -> "SS" lengthens
    )


class ListsMachine(RuleBasedStateMachine):
    """Two users add and remove through the views; a model says what each list holds.

    The model maps each list, (user, kind), to {item id: name}.
    """

    items = Bundle("items")  # (owner, kind, id); kept after removal, to remove again

    def __init__(self):
        super().__init__()
        # Fresh users per run: all runs share the test's database transaction.
        self.users = [UserFactory(), UserFactory()]
        self.clients = []
        for user in self.users:
            client = Client()
            client.force_login(user)
            self.clients.append(client)
        self.lists = {(user, kind): {} for user in range(2) for kind in MODELS}
        self.used = []

    def add(self, user, kind, name):
        response = self.clients[user].post(
            reverse(f"{kind}_add"), {"name": name}, HTTP_HX_REQUEST="true"
        )
        held = self.lists[user, kind]
        if db_lower(name) in {db_lower(n) for n in held.values()}:
            assert response.status_code == 204  # already in the list: no change
            return multiple()
        assert response.status_code == 200
        item = MODELS[kind].objects.get(user=self.users[user], name=name)
        held[item.id] = name
        self.used.append(name)
        return (user, kind, item.id)

    @rule(target=items, user=users, kind=kinds, name=st.one_of(names, tricky_names))
    def add_fresh(self, user, kind, name):
        return self.add(user, kind, name)

    @precondition(lambda self: self.used)
    @rule(target=items, user=users, kind=kinds, data=st.data())
    def add_case_variant(self, user, kind, data):
        name = data.draw(st.sampled_from(self.used).flatmap(case_variants), label="name")
        return self.add(user, kind, name)

    @rule(actor=users, kind=kinds, item=items)
    def remove(self, actor, kind, item):
        owner, item_kind, item_id = item
        response = self.clients[actor].post(
            reverse(f"{kind}_remove", args=[item_id]), HTTP_HX_REQUEST="true"
        )
        assert response.status_code == 200
        # Only the signed-in user's own list of that kind changes, and only once.
        if (actor, kind) == (owner, item_kind):
            self.lists[owner, kind].pop(item_id, None)

    @invariant()
    def each_list_holds_what_the_model_says(self):
        for (user, kind), held in self.lists.items():
            stored = MODELS[kind].objects.filter(user=self.users[user]).values_list("name")
            assert sorted(name for (name,) in stored) == sorted(held.values()), (user, kind)


def test_adding_and_removing_leaves_each_list_as_the_model_says():
    run_state_machine_as_test(
        ListsMachine,
        # Each example is a whole sequence of requests: a quarter of the
        # profile's examples; the profile sets the steps (backend/conftest.py).
        settings=settings(deadline=None, max_examples=settings.default.max_examples // 4),
    )
