# Accounts

**Last reviewed:** 2026-12-09

## Scope

Registration, sign-in, email verification, access rules, preferences, the
language of the UI, and account deletion.

## Behavior

Tests are named relative to `backend/`.

- Anyone can register with an email address and a password of at least 10
  characters. There is no username; the email is unique regardless of case.
  Test:
  `accounts/tests/test_views.py::test_signup_stores_chosen_preferences_and_sends_confirmation`,
  `::test_signup_needs_a_password_of_at_least_ten_characters`,
  `accounts/tests/test_models.py::test_user_has_uuid_primary_key_and_no_username`,
  `::test_email_is_unique_regardless_of_case`
- After registration the user is signed in at once, gets a confirmation mail,
  and sees a "check your inbox" page. The account counts as verified once a
  confirmation link was used. Unverified users see a banner with a resend
  button on the cook page and an "unconfirmed" badge in the settings. A
  resend that allauth's rate limit stops is skipped without a message. Test:
  `accounts/tests/test_views.py::test_signup_stores_chosen_preferences_and_sends_confirmation`,
  `::test_unverified_banner_on_cook_page`,
  `::test_resend_verification_sends_for_unverified_address`,
  `::test_resend_verification_is_skipped_silently_when_rate_limited`,
  `::test_resend_verification_does_nothing_when_verified`,
  `::test_settings_mark_an_unconfirmed_address`,
  `tests/e2e/test_accounts.py::test_account_lifecycle_on_desktop`
- Every page requires sign-in except allauth's sign-in, registration,
  confirmation, and password-reset pages, and the about, imprint, and privacy
  pages. Anonymous requests to other pages redirect to sign-in. Test:
  `accounts/tests/test_views.py::test_app_pages_require_login`,
  `::test_public_pages`, `pantry/tests/test_views.py::test_pages_require_login`,
  `tests/e2e/test_accounts.py::test_account_lifecycle_on_desktop`
- Registration also asks for the four preferences, prefilled with their
  defaults and the language the visitor sees; the chosen values are stored on
  the new account. It also copies the starter ingredients into the new
  pantry (see [Pantry](pantry.md)). Test:
  `accounts/tests/test_views.py::test_signup_prefills_preferences_with_defaults_and_request_language`,
  `::test_signup_stores_chosen_preferences_and_sends_confirmation`,
  `::test_signup_rejects_invalid_preferences`,
  `::test_signup_seeds_the_starter_pantry`
- Preferences and their defaults: language (`en`), default servings (2, range 1–12), default time
  budget (30 minutes; choices any, 15, 30, 45, 60), diet (omnivore; choices
  omnivore, pescetarian, vegetarian, vegan). Each change saves on its own; a
  preference update never touches other fields or other users. Excluded
  ingredients are a further preference, empty by default and managed like
  the pantry (see [Pantry](pantry.md)). Test:
  `accounts/tests/test_services.py::test_preference_defaults`,
  `::test_update_preferences_saves_only_given_fields`,
  `::test_update_preferences_rejects_invalid_values`,
  `::test_update_preferences_rejects_other_fields`,
  `accounts/tests/test_views.py::test_preference_update_changes_only_own_user`,
  `::test_partial_preference_update_keeps_other_fields`,
  `::test_invalid_preferences_are_not_saved`,
  `tests/e2e/test_accounts.py::test_account_lifecycle_on_desktop`,
  `::test_preferences_on_phone_use_sheets`
- Signed-in users see the UI in their saved language regardless of the
  browser. Signed-out visitors get the language from `Accept-Language`
  (German or English, English otherwise). Changing the language reloads the
  whole page. Test:
  `accounts/tests/test_views.py::test_saved_language_overrides_accept_language`,
  `::test_anonymous_visitors_follow_accept_language`,
  `::test_language_change_refreshes_page_for_htmx`
- Users can change their password and their email address (the new address
  becomes active after confirmation) and reset a forgotten password by mail.
  Test: `accounts/tests/test_views.py::test_password_change`,
  `::test_email_change_takes_effect_after_confirmation`,
  `tests/e2e/test_accounts.py::test_account_lifecycle_on_desktop`
- Deleting the account requires the current password. It signs the user out
  and deletes the user and, through cascading foreign keys, all their data,
  including the pantry and the excluded ingredients. Test:
  `accounts/tests/test_views.py::test_delete_account_needs_correct_password`,
  `::test_delete_account_removes_user_and_signs_out`,
  `accounts/tests/test_services.py::test_delete_account_removes_user_and_email_addresses`,
  `pantry/tests/test_services.py::test_deleting_the_user_deletes_their_lists`

## Related Documentation

- [Account access decision](../decisions/account-access.md)
- [Localization decision](../decisions/localization.md)
- [Architecture](../architecture.md)
