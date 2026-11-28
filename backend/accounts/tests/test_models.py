import uuid

import pytest
from django.contrib.auth import authenticate, get_user_model
from django.db import IntegrityError

User = get_user_model()
pytestmark = pytest.mark.django_db


def test_user_has_uuid_primary_key_and_no_username():
    user = User.objects.create_user("cook@example.org", "a-long-password")
    assert isinstance(user.pk, uuid.UUID)
    assert not hasattr(user, "username")


def test_login_by_email_ignores_case():
    User.objects.create_user("Cook@Example.org", "a-long-password")
    assert authenticate(email="cook@example.org", password="a-long-password") is not None


def test_email_is_unique_regardless_of_case():
    User.objects.create_user("cook@example.org", "a-long-password")
    with pytest.raises(IntegrityError):
        User.objects.create_user("COOK@example.org", "another-password")


def test_create_superuser_sets_flags():
    admin = User.objects.create_superuser("admin@example.org", "a-long-password")
    assert admin.is_staff and admin.is_superuser
