"""Demo users for development: fixed inputs for manual and real-model runs.

Change the data here; `manage.py seed_demo` resets both users to it.
"""

from allauth.account.models import EmailAddress
from django.db import transaction

from accounts.models import Diet, TimeBudget, User
from accounts.services import update_preferences
from pantry.models import ExcludedIngredient, PantryItem
from pantry.services import add_item, seed_starter_pantry

PASSWORD = "demo-password-dev-only"

# A typical stocked kitchen, on top of the starter basics.
DEMO = {
    "email": "demo@schlemmbot.test",
    "preferences": {
        "language": "en",
        "default_servings": 2,
        "default_time_budget": TimeBudget.MIN_30,
        "diet": Diet.OMNIVORE,
    },
    "pantry": [
        "Pasta",
        "Rice",
        "Potatoes",
        "Onions",
        "Garlic",
        "Canned tomatoes",
        "Eggs",
        "Butter",
        "Milk",
        "Flour",
        "Parmesan",
        "Bell pepper",
        "Carrots",
        "Lemon",
        "Olive oil",
        "Black pepper",
        "Paprika powder",
    ],
    "excluded": ["Coriander"],
}

# Only what registration gives every new user.
BASICS = {
    "email": "basics@schlemmbot.test",
    "preferences": {"language": "en"},
    "pantry": [],
    "excluded": [],
}

USERS = (DEMO, BASICS)


@transaction.atomic
def reset_user(data: dict) -> User:
    """Delete and recreate the user, as if freshly registered and set up."""
    User.objects.filter(email__iexact=data["email"]).delete()
    user = User.objects.create_user(data["email"], PASSWORD)
    EmailAddress.objects.create(user=user, email=user.email, primary=True, verified=True)
    update_preferences(user, **data["preferences"])
    seed_starter_pantry(user)
    for name in data["pantry"]:
        add_item(PantryItem, user, name)
    for name in data["excluded"]:
        add_item(ExcludedIngredient, user, name)
    return user
