"""Demo users for development: fixed inputs for manual and real-model runs,
and an admin for the Django admin.

Change the data here; `manage.py seed_demo` resets the users to it.
"""

from allauth.account.models import EmailAddress
from django.db import transaction

from accounts.models import Diet, TimeBudget, User
from accounts.services import update_preferences
from pantry.models import ExcludedIngredient, PantryItem
from pantry.services import add_item, seed_starter_pantry
from recipes.services import save_recipe

PASSWORD = "demo-password-dev-only"

# A typical stocked kitchen, on top of the starter basics.
DEMO = {
    "email": "demo@schlemmerai.test",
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
    # Newest first, as the recipe list shows them.
    "recipes": [
        {
            "title": "Red lentil dal with spinach",
            "servings": 2,
            "minutes": 30,
            "diet": Diet.VEGAN,
        },
        {
            "title": "Shakshuka with feta",
            "servings": 2,
            "minutes": 25,
            "diet": Diet.VEGETARIAN,
        },
        {
            "title": "Lemon chickpea orzo",
            "servings": 4,
            "minutes": 30,
            "diet": Diet.VEGAN,
        },
        {
            "title": "Potato and leek soup",
            "servings": 4,
            "minutes": 40,
            "diet": Diet.VEGETARIAN,
        },
        {
            "title": "Baked oatmeal with apple",
            "servings": 2,
            "minutes": 35,
            "diet": Diet.VEGETARIAN,
        },
    ],
}

# Only what registration gives every new user.
BASICS = {
    "email": "basics@schlemmerai.test",
    "preferences": {"language": "en"},
    "pantry": [],
    "excluded": [],
}

# The Django admin; otherwise a freshly registered user.
ADMIN = {
    "email": "admin@schlemmerai.test",
    "preferences": {"language": "en"},
    "pantry": [],
    "excluded": [],
    "superuser": True,
}

USERS = (DEMO, BASICS, ADMIN)


@transaction.atomic
def reset_user(data: dict) -> User:
    """Delete and recreate the user, as if freshly registered and set up."""
    User.objects.filter(email__iexact=data["email"]).delete()
    create = User.objects.create_superuser if data.get("superuser") else User.objects.create_user
    user = create(data["email"], PASSWORD)
    EmailAddress.objects.create(user=user, email=user.email, primary=True, verified=True)
    update_preferences(user, **data["preferences"])
    seed_starter_pantry(user)
    for name in data["pantry"]:
        add_item(PantryItem, user, name)
    for name in data["excluded"]:
        add_item(ExcludedIngredient, user, name)
    for recipe in reversed(data.get("recipes", [])):
        save_recipe(user, **recipe)
    return user
