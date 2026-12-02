import pytest

from accounts.tests.factories import UserFactory
from pantry import services
from pantry.models import ExcludedIngredient, PantryItem

pytestmark = pytest.mark.django_db


def names(model, user):
    return list(services.list_items(model, user).values_list("name", flat=True))


@pytest.mark.parametrize("model", [PantryItem, ExcludedIngredient])
def test_lists_are_owner_scoped_and_ignore_case(model):
    user, other = UserFactory(), UserFactory()
    assert services.add_item(model, user, "Käse")
    assert not services.add_item(model, user, "käse")
    services.add_item(model, user, "Linse rot")
    services.add_item(model, other, "Käse")

    assert names(model, user) == ["Käse", "Linse rot"]
    assert services.item_names(model, user) == {"käse", "linse rot"}

    cheese = services.list_items(model, user).get(name="Käse")
    services.remove_item(model, user, cheese.id)
    services.remove_item(model, user, cheese.id)  # already gone: no-op
    services.remove_item(model, user, services.list_items(model, other).get().id)  # not theirs
    assert names(model, user) == ["Linse rot"]
    assert names(model, other) == ["Käse"]


@pytest.mark.parametrize("model", [PantryItem, ExcludedIngredient])
def test_lists_are_alphabetical_ignoring_case(model):
    user = UserFactory()
    for name in ["zwiebel", "Butter", "Äpfel", "apfelsaft"]:
        services.add_item(model, user, name)
    assert names(model, user) == ["Äpfel", "apfelsaft", "Butter", "zwiebel"]


def test_pantry_and_exclusions_are_separate():
    user = UserFactory()
    services.add_item(PantryItem, user, "Käse")
    assert names(ExcludedIngredient, user) == []


@pytest.mark.parametrize(
    "language, starters",
    [
        ("de", ["Pflanzenöl", "Salz", "Wasser", "Zucker"]),
        ("en", ["Salt", "Sugar", "Vegetable oil", "Water"]),
    ],
)
def test_seed_starter_pantry_uses_the_users_language_once(language, starters):
    user = UserFactory(language=language)
    services.seed_starter_pantry(user)
    services.seed_starter_pantry(user)
    assert names(PantryItem, user) == starters


def test_deleting_the_user_deletes_their_lists():
    user = UserFactory()
    services.add_item(PantryItem, user, "Käse")
    services.add_item(ExcludedIngredient, user, "Koriander")
    user.delete()
    assert not PantryItem.objects.exists() and not ExcludedIngredient.objects.exists()
