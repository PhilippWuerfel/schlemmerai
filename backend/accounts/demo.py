"""Demo users for development: fixed inputs for manual and real-model runs,
and an admin for the Django admin.

Change the data here; `manage.py seed_demo` resets the users to it.
"""

from decimal import Decimal

from allauth.account.models import EmailAddress
from django.db import transaction

from accounts.models import Diet, TimeBudget, User
from accounts.services import update_preferences
from pantry.models import ExcludedIngredient, PantryItem
from pantry.services import add_item, seed_starter_pantry
from recipes.services import NewIngredient, save_recipe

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
            "ingredients": [
                NewIngredient("red lentils", 200, "g"),
                NewIngredient("onion", 1),
                NewIngredient("garlic cloves", 2),
                NewIngredient("ginger", 2, "cm"),
                NewIngredient("vegetable oil", 1, "tbsp"),
                NewIngredient("turmeric", 1, "tsp"),
                NewIngredient("passata", 400, "g"),
                NewIngredient("water", 400, "ml"),
                NewIngredient("coconut milk", 200, "ml"),
                NewIngredient("baby spinach", 100, "g"),
                NewIngredient("salt"),
            ],
            "steps": [
                "Finely chop the onion, garlic, and ginger. Soften them in the oil over "
                "medium heat.",
                "Toast the turmeric briefly, then add the lentils, passata, and water.",
                "Simmer for 15 minutes until the lentils fall apart. Stir in the coconut milk.",
                "Fold in the spinach until it wilts. Season with salt.",
            ],
        },
        {
            "title": "Shakshuka with feta",
            "servings": 2,
            "minutes": 25,
            "diet": Diet.VEGETARIAN,
            "ingredients": [
                NewIngredient("onion", 1),
                NewIngredient("bell pepper", 1),
                NewIngredient("garlic cloves", 2),
                NewIngredient("olive oil", 2, "tbsp"),
                NewIngredient("paprika powder", 1, "tsp"),
                NewIngredient("canned tomatoes", 400, "g"),
                NewIngredient("eggs", 4),
                NewIngredient("feta", 100, "g"),
                NewIngredient("salt"),
            ],
            "steps": [
                "Slice the onion and pepper and chop the garlic. Fry them in the oil for 8 "
                "minutes.",
                "Stir in the paprika and tomatoes. Simmer for 7 minutes and season with salt.",
                "Make a hollow for each egg and crack the eggs into them. Cover and cook "
                "for 6 minutes until the whites are set.",
                "Crumble the feta over the top and serve.",
            ],
        },
        {
            "title": "Lemon chickpea orzo",
            "servings": 4,
            "minutes": 30,
            "diet": Diet.VEGAN,
            "ingredients": [
                NewIngredient("onion", 1),
                NewIngredient("garlic cloves", 3),
                NewIngredient("olive oil", 2, "tbsp"),
                NewIngredient("orzo", 320, "g"),
                NewIngredient("vegetable stock", 800, "ml"),
                NewIngredient("canned chickpeas", 400, "g"),
                NewIngredient("lemon", 1),
                NewIngredient("baby spinach", 150, "g"),
                NewIngredient("black pepper"),
            ],
            "steps": [
                "Finely chop the onion and garlic and soften them in the oil.",
                "Add the orzo and toast it for a minute. Pour in the stock and simmer for 8 "
                "minutes, stirring often.",
                "Drain the chickpeas, stir them in, and cook for 2 more minutes.",
                "Grate in the lemon zest and squeeze in the juice. Fold in the spinach and "
                "season with pepper.",
            ],
        },
        {
            "title": "Potato and leek soup",
            "servings": 4,
            "minutes": 40,
            "diet": Diet.VEGETARIAN,
            "ingredients": [
                NewIngredient("leeks", 2),
                NewIngredient("potatoes", 600, "g"),
                NewIngredient("butter", 30, "g"),
                NewIngredient("vegetable stock", 1, "l"),
                NewIngredient("cream", 100, "ml"),
                NewIngredient("salt"),
                NewIngredient("black pepper"),
            ],
            "steps": [
                "Slice the leeks and wash them well. Peel and dice the potatoes.",
                "Soften the leeks in the butter for 5 minutes.",
                "Add the potatoes and stock. Simmer for 20 minutes until the potatoes are tender.",
                "Blend until smooth, stir in the cream, and season with salt and pepper.",
            ],
        },
        {
            "title": "Baked oatmeal with apple",
            "servings": 2,
            "minutes": 35,
            "diet": Diet.VEGETARIAN,
            "ingredients": [
                NewIngredient("rolled oats", 120, "g"),
                NewIngredient("baking powder", Decimal("0.5"), "tsp"),
                NewIngredient("cinnamon", 1, "tsp"),
                NewIngredient("milk", 250, "ml"),
                NewIngredient("egg", 1),
                NewIngredient("honey", 2, "tbsp"),
                NewIngredient("apple", 1),
            ],
            "steps": [
                "Heat the oven to 180 °C.",
                "Mix the oats, baking powder, and cinnamon in a small baking dish.",
                "Whisk the milk, egg, and honey and pour them over the oats. Dice the apple "
                "and fold it in.",
                "Bake for 25 minutes until golden and set.",
            ],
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
