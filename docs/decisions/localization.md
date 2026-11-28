# Localization

**Last reviewed:** 2026-11-25
**Status:** Accepted

## Context

The app supports German and English from the start: UI text, ingredient names,
and LLM output.

## Decision

- **Django i18n** (gettext catalogs, `LocaleMiddleware`) for UI text.
- **Language source:** the saved preference for signed-in users, otherwise the
  browser's `Accept-Language`. No language prefixes in URLs.
- **Ingredients:** the BLS suggestion data carries German and English names;
  autocomplete searches in the user's language. The names in a user's lists
  are free text and keep the language they were entered in.
- **LLM output** is generated in the user's language. Saved recipes keep the
  language they were created in; there is no automatic translation.

## Consequences

- Every user-facing string needs both translations; CI should fail on missing
  or fuzzy entries.

## Alternatives

- **Hand-written message catalog** (as in `schlemmbot`): unnecessary when
  Django ships i18n.
- **Translating saved recipes:** extra LLM cost and stale copies for little
  gain in the MVP.
