# Accounts

**Last reviewed:** 2026-11-28

## Scope

Registration, sign-in, email verification, access rules, preferences, the
language of the UI, and account deletion.

## Behavior

- Anyone can register with an email address and a password of at least 10
  characters. There is no username; the email is unique regardless of case.
- After registration the user is signed in at once, gets a confirmation mail,
  and sees a "check your inbox" page. The account counts as verified once a
  confirmation link was used. Unverified users see a banner with a resend
  button on the cook page and an "unconfirmed" badge in the settings.
  Resending is rate-limited by allauth and skipped silently when limited.
- Every page requires sign-in except allauth's sign-in, registration,
  confirmation, and password-reset pages, and the about, imprint, and privacy
  pages. Anonymous requests to other pages redirect to sign-in.
- Registration also asks for the four preferences, prefilled with their
  defaults and the language the visitor sees; the chosen values are stored on
  the new account. It also copies the starter ingredients into the new
  pantry (see [Pantry](pantry.md)).
- Preferences and their defaults: language (`de`), default servings (2, range 1–12), default time
  budget (30 minutes; choices any, 15, 30, 45, 60), diet (omnivore; choices
  omnivore, pescetarian, vegetarian, vegan). Each change saves on its own; a
  preference update never touches other fields or other users. Excluded
  ingredients are a further preference, empty by default and managed like
  the pantry (see [Pantry](pantry.md)).
- Signed-in users see the UI in their saved language regardless of the
  browser. Signed-out visitors get the language from `Accept-Language`
  (German or English, German otherwise). Changing the language reloads the
  whole page.
- Users can change their password and their email address (the new address
  becomes active after confirmation) and reset a forgotten password by mail.
- Deleting the account requires the current password. It signs the user out
  and deletes the user and, through cascading foreign keys, all their data,
  including the pantry and the excluded ingredients.

## Evidence

- `backend/accounts/tests/test_services.py`, `test_views.py`,
  `test_models.py`.
- `backend/tests/e2e/test_accounts.py`: full lifecycle on desktop and the
  settings sheets on a phone.
- `backend/config/tests/test_settings.py`: production requires SMTP.

## Related Documentation

- [Account access decision](../decisions/account-access.md)
- [Localization decision](../decisions/localization.md)
- [Architecture](../architecture.md)
