# Recipes

**Last reviewed:** 2026-12-23

## Scope

The user's saved recipes and the list that shows them.

## Behavior

Tests are named relative to `backend/`.

- The recipe list shows only the signed-in user's recipes, newest first. Test:
  `recipes/tests/test_views.py::test_recipes_of_other_users_never_appear`,
  `tests/e2e/test_recipes.py::test_saved_recipes_are_listed_newest_first`
- A recipe's diet describes the recipe, not its owner: changing the diet
  preference leaves saved recipes as they are. Test:
  `recipes/tests/test_services.py::test_the_diet_belongs_to_the_recipe_not_to_the_user`
- The diet is shown as a badge, except omnivore, which is stored but never
  shown. Test:
  `recipes/tests/test_views.py::test_every_diet_but_omnivore_has_a_badge`

## Related Documentation

- [Accounts](accounts.md): the diet preference.
