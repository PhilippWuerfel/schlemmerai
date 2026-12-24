# Recipes

**Last reviewed:** 2026-12-24

## Scope

The user's saved recipes, the list that shows them, and the page of one recipe.

## Behavior

Tests are named relative to `backend/`.

- The recipe list shows only the signed-in user's recipes, newest first. Test:
  `recipes/tests/test_views.py::test_recipes_of_other_users_never_appear`,
  `tests/e2e/test_recipes.py::test_saved_recipes_are_listed_newest_first`
- A recipe's diet describes the recipe, not its owner: changing the diet
  preference leaves saved recipes as they are. Test:
  `recipes/tests/test_services.py::test_the_diet_belongs_to_the_recipe_not_to_the_user`
- The list shows each recipe's diet after servings and time, except omnivore,
  which is stored but never shown. Test:
  `recipes/tests/test_views.py::test_every_diet_but_omnivore_is_shown`
- Another user's recipe and an unknown address give the same "not found" page.
  Test:
  `recipes/tests/test_views.py::test_recipes_of_others_and_unknown_addresses_are_not_found`
- A recipe has at least one ingredient and one step. Test:
  `recipes/tests/test_services.py::test_save_recipe_refuses_invalid_values`
- Ingredients and steps keep the order they were saved in. Test:
  `recipes/tests/test_services.py::test_ingredients_and_steps_keep_their_order`

## Related Documentation

- [Accounts](accounts.md): the diet preference.
