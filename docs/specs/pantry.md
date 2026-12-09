# Pantry

**Last reviewed:** 2026-12-09

## Scope

The per-user pantry, the excluded-ingredients preference, and the ingredient
picker with its suggestions that both lists use.

## Behavior

Tests are named relative to `backend/`.

- Both lists hold free-text names: what the user typed, or a suggestion they
  picked. Names are stored as entered (whitespace collapsed, up to 200
  characters) and are not translated when the language changes. The pantry
  holds names only, no quantities. Test:
  `pantry/tests/test_views.py::test_add_with_htmx_returns_the_list_and_the_count`,
  `::test_add_prefers_the_clicked_suggestion`,
  `::test_add_collapses_whitespace_and_keeps_up_to_200_characters`,
  `::test_add_ignores_empty_and_too_long_names`,
  `::test_names_keep_their_language_when_the_language_changes`
- Every new account starts with four pantry items, added once at
  registration in the chosen language: salt, sugar, water, and vegetable oil
  (`pantry/basics.py`). They are ordinary
  items: they count toward the total, can be removed, and stay absent until
  the user adds them again. Test:
  `pantry/tests/test_services.py::test_seed_starter_pantry_uses_the_users_language_once`,
  `accounts/tests/test_views.py::test_signup_seeds_the_starter_pantry`,
  `tests/e2e/test_pantry.py::test_pantry_starts_with_the_basics`
- The pantry and the excluded ingredients are separate per-user lists. Each
  name appears at most once per list, ignoring case: two names are the same
  when they are equal once lowercased ("Salz" and "SALZ", but not "Maß" and
  "MASS"); adding it again changes nothing. Items are shown in alphabetical
  order, ignoring case, and the number of items is shown with the list.
  Removing an item touches only the signed-in user's list. Test:
  `pantry/tests/test_services.py::test_pantry_and_exclusions_are_separate`,
  `::test_lists_are_owner_scoped_and_ignore_case`,
  `::test_lists_are_alphabetical_ignoring_case`,
  `pantry/tests/test_properties.py::test_a_name_appears_once_ignoring_case`,
  `::test_adding_and_removing_leaves_each_list_as_the_model_says`,
  `pantry/tests/test_views.py::test_the_count_shown_matches_the_items`,
  `::test_remove_touches_only_the_signed_in_user`
- Each item stays on one line; a name too long for it is cut off with "…",
  and the full name shows on hover. Test:
  `tests/e2e/test_pantry.py::test_long_names_stay_on_one_line`
- Excluded ingredients are a cooking preference: a card in the settings from
  the `lg` breakpoint, and a screen of their own below it (the settings row
  shows the count). Test:
  `pantry/tests/test_views.py::test_settings_show_the_excluded_ingredients`,
  `tests/e2e/test_pantry.py::test_excluded_ingredients_in_the_settings_card`,
  `::test_excluded_ingredients_on_phone_have_their_own_screen`
- The picker first offers the typed text ("Add “…”"), then from 2
  characters up to 8 suggestions in the UI language (German or English) that
  are not already in the list and differ from the typed text. Matches contain
  the query; from 4 characters, trigram word similarity also matches typos.
  Order: name starts with the query, a word in it does, similarity, raw foods
  first, shorter names first. Desktop shows the food group next to each
  suggestion. Test:
  `pantry/tests/test_catalog.py::test_search_ranks_prefix_then_word_start_then_infix`,
  `::test_search_uses_the_ui_language`,
  `::test_search_tolerates_typos_from_four_characters`,
  `::test_search_needs_two_characters`,
  `::test_search_leaves_out_excluded_names_and_the_query_itself`,
  `::test_search_treats_the_query_as_text_not_a_pattern`,
  `::test_search_offers_at_most_eight_suggestions`,
  `::test_search_puts_raw_foods_then_shorter_names_first_when_otherwise_equal`,
  `pantry/tests/test_views.py::test_search_offers_the_typed_text_then_suggestions_in_the_ui_language`,
  `tests/e2e/test_pantry.py::test_picker_shows_the_food_group_on_desktop_only`
- Enter adds the text as typed. A click on a suggestion, or the arrow keys
  and Enter, adds that suggestion. The field then empties for the next
  ingredient. Test:
  `tests/e2e/test_pantry.py::test_pantry_starts_with_the_basics`
- If the typed text is already in the list (ignoring case), the picker says
  so instead of offering to add it; Enter then changes nothing and keeps the
  field as typed. Test:
  `pantry/tests/test_properties.py::test_the_picker_says_already_in_the_list_exactly_when_adding_changes_nothing`,
  `pantry/tests/test_views.py::test_search_says_when_the_typed_text_is_already_in_the_list`,
  `::test_add_of_a_name_already_in_the_list_changes_nothing`,
  `tests/e2e/test_pantry.py::test_pantry_starts_with_the_basics`
- On phones the search field sits above the tab bar and the options open
  upward with the typed text next to the field. Test:
  `tests/e2e/test_pantry.py::test_picker_on_phone_sits_above_the_tab_bar_and_opens_upward`
- Deleting the account deletes both lists. Test:
  `pantry/tests/test_services.py::test_deleting_the_user_deletes_their_lists`

## Suggestion Data

- `backend/pantry/data/ingredients.json` is a committed snapshot produced
  outside the app by `tools/ingredients-ingest` (BLS 4.0 plus hand-curated
  everyday names) and copied in. The `load_ingredients` management command
  replaces all rows of `pantry.Ingredient` with its entries; run it by hand
  on a new database and after a new file. Until then the picker offers only
  the typed text. Nothing refers to these rows. Test:
  `pantry/tests/test_catalog.py::test_the_command_replaces_all_entries_with_the_committed_file`,
  `pantry/tests/test_views.py::test_search_offers_only_the_typed_text_without_matches`
- Contains data from the Bundeslebensmittelschlüssel 4.0, © Max
  Rubner-Institut, CC BY 4.0; the about page carries this credit. Test:
  `pantry/tests/test_views.py::test_the_about_page_credits_the_suggestion_data`

## Related Documentation

- [Localization decision](../decisions/localization.md)
- [Accounts](accounts.md)
- [Architecture](../architecture.md)
