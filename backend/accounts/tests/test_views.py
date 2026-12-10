import re

import pytest
from allauth.account.models import EmailAddress
from django.contrib.auth import authenticate
from django.core import mail
from django.urls import reverse

from accounts.models import Diet, TimeBudget, User
from accounts.services import PREFERENCE_FIELDS
from accounts.tests.factories import PASSWORD, UserFactory
from pantry.models import PantryItem

pytestmark = pytest.mark.django_db


@pytest.mark.parametrize("name", ["home", "settings"])
def test_app_pages_require_login(client, name):
    response = client.get(reverse(name))
    assert response.status_code == 302
    assert response["Location"].startswith(reverse("account_login"))


@pytest.mark.parametrize(
    "name, args",
    [
        ("about", []),
        ("imprint", []),
        ("privacy", []),
        ("account_login", []),
        ("account_signup", []),
        ("account_reset_password", []),
        ("account_confirm_email", ["an-unknown-key"]),
    ],
)
def test_public_pages(client, name, args):
    assert client.get(reverse(name, args=args)).status_code == 200


SIGNUP = {
    "email": "short-password@example.org",
    "language": "de",
    "default_servings": "2",
    "default_time_budget": TimeBudget.MIN_30,
    "diet": Diet.OMNIVORE,
}


@pytest.mark.parametrize("password, accepted", [("nine-char", False), ("ten-chars!", True)])
def test_signup_needs_a_password_of_at_least_ten_characters(client, password, accepted):
    response = client.post(reverse("account_signup"), {**SIGNUP, "password1": password})
    assert response.status_code == (302 if accepted else 200)
    assert User.objects.filter(email=SIGNUP["email"]).exists() == accepted
    if not accepted:
        assert "password1" in response.context["form"].errors


def test_signup_prefills_preferences_with_defaults_and_request_language(client):
    response = client.get(reverse("account_signup"), HTTP_ACCEPT_LANGUAGE="en")
    form = response.context["form"]
    assert {name: form[name].value() for name in PREFERENCE_FIELDS} == {
        "language": "en",
        "default_servings": 2,
        "default_time_budget": TimeBudget.MIN_30,
        "diet": Diet.OMNIVORE,
    }


def test_signup_stores_chosen_preferences_and_sends_confirmation(client):
    response = client.post(
        reverse("account_signup"),
        {
            "email": "new@example.org",
            "password1": "a-long-new-password",
            "language": "en",
            "default_servings": "4",
            "default_time_budget": TimeBudget.MIN_15,
            "diet": Diet.VEGAN,
        },
    )
    assert response.status_code == 302
    user = User.objects.get(email="new@example.org")
    assert (user.language, user.default_servings, user.default_time_budget, user.diet) == (
        "en",
        4,
        TimeBudget.MIN_15,
        Diet.VEGAN,
    )
    assert len(mail.outbox) == 1
    assert "new@example.org" in mail.outbox[0].to


@pytest.mark.parametrize("field, value", [("default_servings", "13"), ("diet", "carnivore")])
def test_signup_rejects_invalid_preferences(client, field, value):
    data = {
        "email": "new@example.org",
        "password1": "a-long-new-password",
        "language": "de",
        "default_servings": "2",
        "default_time_budget": TimeBudget.MIN_30,
        "diet": Diet.OMNIVORE,
    }
    response = client.post(reverse("account_signup"), {**data, field: value})
    assert response.status_code == 200
    assert field in response.context["form"].errors
    assert not User.objects.filter(email="new@example.org").exists()


def test_preference_update_changes_only_own_user(client):
    user, other = UserFactory(), UserFactory()
    client.force_login(user)
    response = client.post(
        reverse("settings"), {"diet": Diet.VEGAN, "default_servings": "5"}, HTTP_HX_REQUEST="true"
    )
    assert response.status_code == 200
    user.refresh_from_db()
    other.refresh_from_db()
    assert (user.diet, user.default_servings) == (Diet.VEGAN, 5)
    assert (other.diet, other.default_servings) == (Diet.OMNIVORE, 2)


def test_partial_preference_update_keeps_other_fields(client):
    user = UserFactory(diet=Diet.VEGETARIAN)
    client.force_login(user)
    client.post(reverse("settings"), {"default_time_budget": "15"}, HTTP_HX_REQUEST="true")
    user.refresh_from_db()
    assert (user.default_time_budget, user.diet) == ("15", Diet.VEGETARIAN)


@pytest.mark.parametrize(
    "data", [{"default_servings": "0"}, {"default_servings": "13"}, {"diet": "carnivore"}]
)
def test_invalid_preferences_are_not_saved(client, data):
    user = UserFactory()
    client.force_login(user)
    response = client.post(reverse("settings"), data, HTTP_HX_REQUEST="true")
    assert response.status_code == 200
    user.refresh_from_db()
    assert (user.default_servings, user.diet) == (2, Diet.OMNIVORE)


def test_language_change_refreshes_page_for_htmx(client):
    client.force_login(UserFactory())
    response = client.post(reverse("settings"), {"language": "en"}, HTTP_HX_REQUEST="true")
    assert response["HX-Refresh"] == "true"


def test_saved_language_overrides_accept_language(client):
    client.force_login(UserFactory(language="en"))
    response = client.get(reverse("settings"), HTTP_ACCEPT_LANGUAGE="de")
    assert b'<html lang="en">' in response.content
    assert b"Default servings" in response.content


def test_anonymous_visitors_follow_accept_language(client):
    german = client.get(reverse("account_login"), HTTP_ACCEPT_LANGUAGE="de")
    english = client.get(reverse("account_login"), HTTP_ACCEPT_LANGUAGE="en")
    other = client.get(reverse("account_login"), HTTP_ACCEPT_LANGUAGE="fr")
    assert b'<html lang="de">' in german.content
    assert b'<html lang="en">' in english.content
    assert b'<html lang="de">' in other.content


def test_delete_account_needs_correct_password(client):
    user = UserFactory()
    client.force_login(user)
    response = client.post(reverse("delete_account"), {"password": "wrong-password"})
    assert response.status_code == 400
    assert User.objects.filter(pk=user.pk).exists()


def test_delete_account_removes_user_and_signs_out(client):
    user = UserFactory()
    client.force_login(user)
    response = client.post(reverse("delete_account"), {"password": PASSWORD})
    assert response.status_code == 302
    assert not User.objects.filter(pk=user.pk).exists()
    assert client.get(reverse("home")).status_code == 302


def test_resend_verification_sends_for_unverified_address(client):
    client.force_login(UserFactory(verified=False))
    response = client.post(reverse("resend_verification"), {"next": "https://evil.example/"})
    assert response["Location"] == reverse("home")
    assert len(mail.outbox) == 1


def test_resend_verification_is_skipped_silently_when_rate_limited(client):
    client.force_login(UserFactory(verified=False))
    client.post(reverse("resend_verification"))
    client.get(reverse("home"))  # shows and clears the first message
    response = client.post(reverse("resend_verification"), follow=True)
    assert len(mail.outbox) == 1
    assert list(response.context["messages"]) == []


def test_resend_verification_does_nothing_when_verified(client):
    client.force_login(UserFactory())
    client.post(reverse("resend_verification"))
    assert mail.outbox == []


def test_unverified_banner_on_cook_page(client):
    client.force_login(UserFactory(verified=False))
    assert b'action="/accounts/resend-verification/"' in client.get(reverse("home")).content
    client.force_login(UserFactory())
    assert b'action="/accounts/resend-verification/"' not in client.get(reverse("home")).content


def test_settings_mark_an_unconfirmed_address(client):
    client.force_login(UserFactory(language="en", verified=False))
    assert b"unconfirmed" in client.get(reverse("settings")).content
    client.force_login(UserFactory(language="en"))
    assert b"unconfirmed" not in client.get(reverse("settings")).content


def test_password_change(client):
    user = UserFactory()
    client.force_login(user)
    new = "a-new-long-password"
    client.post(
        reverse("account_change_password"),
        {"oldpassword": PASSWORD, "password1": new, "password2": new},
    )
    assert authenticate(email=user.email, password=new) is not None
    assert authenticate(email=user.email, password=PASSWORD) is None


def test_email_change_takes_effect_after_confirmation(client):
    user = UserFactory()
    old = user.email
    client.force_login(user)
    client.post(reverse("account_email"), {"action_add": "", "email": "changed@example.org"})
    user.refresh_from_db()
    assert user.email == old
    assert len(mail.outbox) == 1 and mail.outbox[0].to == ["changed@example.org"]

    key = re.search(r"/accounts/confirm-email/([^/]+)/", mail.outbox[0].body).group(1)
    client.post(reverse("account_confirm_email", args=[key]))
    user.refresh_from_db()
    assert user.email == "changed@example.org"
    assert EmailAddress.objects.get(user=user, primary=True).email == "changed@example.org"


def test_signup_seeds_the_starter_pantry(client):
    client.post(
        reverse("account_signup"),
        {
            "email": "seeded@example.org",
            "password1": "a-long-new-password",
            "language": "de",
            "default_servings": "2",
            "default_time_budget": TimeBudget.MIN_30,
            "diet": Diet.OMNIVORE,
        },
    )
    user = User.objects.get(email="seeded@example.org")
    names = PantryItem.objects.filter(user=user).values_list("name", flat=True)
    assert list(names) == ["Salz", "Zucker", "Wasser", "Pflanzenöl"]
