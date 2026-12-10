import pytest
from allauth.account.models import EmailAddress
from django.core.exceptions import ValidationError

from accounts import services
from accounts.models import Diet, TimeBudget, User
from accounts.tests.factories import UserFactory

pytestmark = pytest.mark.django_db


def test_preference_defaults():
    user = User.objects.create_user("cook@example.org", "a-long-password")
    assert user.language == "de"
    assert user.default_servings == 2
    assert user.default_time_budget == TimeBudget.MIN_30
    assert user.diet == Diet.OMNIVORE


def test_update_preferences_saves_only_given_fields():
    # The untouched fields start away from their defaults, so a reset would show.
    user = UserFactory(language="en", default_time_budget=TimeBudget.MIN_60)
    services.update_preferences(user, diet=Diet.VEGAN, default_servings=4)
    user.refresh_from_db()
    assert (user.diet, user.default_servings, user.language, user.default_time_budget) == (
        Diet.VEGAN,
        4,
        "en",
        TimeBudget.MIN_60,
    )


@pytest.mark.parametrize(
    "fields",
    [{"default_servings": 0}, {"default_servings": 13}, {"diet": "carnivore"}, {"language": "fr"}],
)
def test_update_preferences_rejects_invalid_values(fields):
    user = UserFactory()
    with pytest.raises(ValidationError):
        services.update_preferences(user, **fields)


def test_update_preferences_rejects_other_fields():
    with pytest.raises(ValueError):
        services.update_preferences(UserFactory(), is_staff=True)


def test_has_verified_email():
    assert services.has_verified_email(UserFactory())
    assert not services.has_verified_email(UserFactory(verified=False))


def test_delete_account_removes_user_and_email_addresses():
    user = UserFactory()
    other = UserFactory()
    services.delete_account(user)
    assert not User.objects.filter(email=user.email).exists()
    assert not EmailAddress.objects.filter(email=user.email).exists()
    assert EmailAddress.objects.filter(user=other).exists()
