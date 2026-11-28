"""Account domain logic; views call these and never touch the models directly."""

from allauth.account.models import EmailAddress

from accounts.models import User

PREFERENCE_FIELDS = ("language", "default_servings", "default_time_budget", "diet")


def update_preferences(user: User, **fields) -> User:
    unknown = set(fields) - set(PREFERENCE_FIELDS)
    if unknown:
        raise ValueError(f"Not a preference: {', '.join(sorted(unknown))}")
    for name, value in fields.items():
        setattr(user, name, value)
    user.full_clean(exclude=["password"])
    user.save(update_fields=list(fields))
    return user


def has_verified_email(user: User) -> bool:
    """LLM features require this (docs/decisions/account-access.md)."""
    return EmailAddress.objects.filter(user=user, verified=True).exists()


def delete_account(user: User) -> None:
    """Remove the user; foreign keys cascade to all of their data."""
    user.delete()
