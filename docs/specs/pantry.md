# Pantry

**Last reviewed:** 2026-11-28

## Scope

The per-user pantry, the excluded-ingredients preference, and the ingredient
picker with its suggestions that both lists use.

## Behavior

- Both lists hold free-text names: what the user typed, or a suggestion they
  picked. Names are stored as entered (whitespace collapsed, up to 200
  characters) and are not translated when the language changes. The pantry
  holds names only, no quantities.
- Every new account starts with four pantry items, added once at
  registration in the chosen language: salt, sugar, water, and vegetable oil
  (`pantry/basics.py`). They are ordinary
  items: they count toward the total, can be removed, and stay absent until
  the user adds them again.
- The pantry and the excluded ingredients are separate per-user lists. Each
  name appears at most once per list, ignoring case: two names are the same
  when they are equal once lowercased ("Salz" and "SALZ", but not "Maß" and
  "MASS"); adding it again changes nothing. Items are shown in alphabetical
  order, ignoring case, and the number of items is shown with the list.
  Each item stays on one line; a name too long for it is cut off with "…",
  and the full name shows on hover. Removing an item touches only the
  signed-in user's list.
- Excluded ingredients are a cooking preference: a card in the settings from
  the `lg` breakpoint, and a screen of their own below it (the settings row
  shows the count).
- The picker first offers the typed text ("Add “…”"), then from 2
  characters up to 8 suggestions in the UI language (German or English) that
  are not already in the list and differ from the typed text. Matches contain
  the query; from 4 characters, trigram word similarity also matches typos.
  Order: name starts with the query, a word in it does, similarity, raw foods
  first, shorter names first. Desktop shows the food group next to each
  suggestion.
- Enter adds the text as typed. A click on a suggestion, or the arrow keys
  and Enter, adds that suggestion. The field then empties for the next
  ingredient.
- If the typed text is already in the list (ignoring case), the picker says
  so instead of offering to add it; Enter then changes nothing and keeps the
  field as typed.
- On phones the search field sits above the tab bar and the options open
  upward with the typed text next to the field.
- Deleting the account deletes both lists.

## Suggestion Data

- `backend/pantry/data/ingredients.json` is a committed snapshot produced
  outside the app by `tools/ingredients-ingest` (BLS 4.0 plus hand-curated
  everyday names) and copied in. The `load_ingredients` management command
  replaces all rows of `pantry.Ingredient` with its entries; run it by hand
  on a new database and after a new file. Until then the picker offers only
  the typed text. Nothing refers to these rows.
- Contains data from the Bundeslebensmittelschlüssel 4.0, © Max
  Rubner-Institut, CC BY 4.0; the about page carries this credit.

## Evidence

- `backend/pantry/tests/test_catalog.py`, `test_services.py`, `test_views.py`
  (the number shown matches the items after adding and removing),
  `test_properties.py` (property-based: a name appears once ignoring case;
  the picker says "already in the list" exactly when adding changes nothing;
  after any sequence of adding and removing by two users, each list holds
  exactly what a model says, so removing touches only the signed-in user's
  list of that kind, and only once).
- `backend/accounts/tests/test_views.py`: signup seeds the starters.
- `backend/tests/e2e/test_pantry.py`: pantry on desktop and phone (typed
  text, suggestion by click and by arrow keys), excluded ingredients in the
  settings card and on the phone screen.

## Related Documentation

- [Localization decision](../decisions/localization.md)
- [Accounts](accounts.md)
- [Architecture](../architecture.md)
