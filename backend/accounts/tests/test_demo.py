import pytest
from django.core.management import CommandError, call_command

from accounts.demo import ADMIN, BASICS, DEMO, PASSWORD
from accounts.models import User
from accounts.services import has_verified_email
from pantry.models import ExcludedIngredient, PantryItem
from pantry.services import item_names

pytestmark = pytest.mark.django_db

STARTERS = {"salt", "sugar", "water"}


def test_seed_demo_creates_the_demo_users(settings):
    settings.DEBUG = True
    call_command("seed_demo")

    demo = User.objects.get(email=DEMO["email"])
    assert has_verified_email(demo)
    assert demo.language == "en"
    assert {name.lower() for name in DEMO["pantry"]} | STARTERS <= item_names(PantryItem, demo)
    assert item_names(ExcludedIngredient, demo) == {"coriander"}

    basics = User.objects.get(email=BASICS["email"])
    assert len(item_names(PantryItem, basics)) == 4
    assert item_names(ExcludedIngredient, basics) == set()
    assert not demo.is_staff and not basics.is_staff

    admin = User.objects.get(email=ADMIN["email"])
    assert admin.is_staff and admin.is_superuser
    assert admin.check_password(PASSWORD)


def test_seed_demo_resets_to_the_same_state(settings):
    settings.DEBUG = True
    call_command("seed_demo")
    demo = User.objects.get(email=DEMO["email"])
    PantryItem.objects.filter(user=demo).delete()

    call_command("seed_demo")

    demo = User.objects.get(email=DEMO["email"])
    assert len(item_names(PantryItem, demo)) == len(DEMO["pantry"]) + 4
    assert User.objects.filter(email__in=[u["email"] for u in (DEMO, BASICS, ADMIN)]).count() == 3


def test_seed_demo_refuses_without_debug(settings):
    settings.DEBUG = False
    with pytest.raises(CommandError):
        call_command("seed_demo")
