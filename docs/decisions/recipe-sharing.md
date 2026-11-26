# Recipe Sharing

**Last reviewed:** 2026-11-26
**Status:** Accepted

## Context

Users want to send a recipe to people who have no account. Recipes are private
by default, and a shared recipe must be easy to take back.

## Decision

- **Public link per recipe:** sharing creates a random token
  (`secrets.token_urlsafe`, at least 16 bytes) stored on the recipe; the public
  page lives at `/r/<token>`. The token is independent of the recipe's UUID.
- **Revocation:** turning sharing off deletes the token, so the old link
  returns 404. Sharing again creates a new token.
- **Public page:** read-only title, time, servings, ingredients, and steps; no
  author name, chat, favorites, or other owner data; `noindex`; no login
  required and no LLM calls.
- **Sign-up from a shared recipe:** the public page invites visitors to keep
  the recipe: a call to action at the end of the recipe and, on phones, a
  fixed bar at the bottom. Its register and login links carry the share token;
  after sign-up or login the recipe is copied into the new account (into the
  "want to cook" list) and the user lands on the copy. The copy is independent
  of the original, so revoking the link or editing the original does not
  touch it.
- **Signed-in visitors:** a visitor who is already logged in sees no sign-up
  pitch, only one "save to my recipes" button (fixed at the bottom on
  phones). It copies the recipe the same way; once copied, or when the
  visitor owns the recipe, the button opens their copy instead.
- **Snapshot semantics:** the page always shows the current saved recipe;
  later edits are visible to anyone with the link.
- **Reporting:** the public page links to a report form (reason, description,
  optional contact email, good-faith confirmation). Reports are stored with
  the recipe, shown in the Django admin, and announced to the operator address
  by email. The form is rate-limited per IP address.
- **Moderation:** an admin action turns sharing off for a recipe and emails the
  owner a short statement of reasons. The recipe itself stays private and
  intact.

## Consequences

- User-edited text, and LLM output that a prompt can steer, becomes publicly
  reachable. That makes the app a hosting service under the EU Digital
  Services Act, with a contact point, a notice-and-action mechanism, and a
  statement of reasons on removal; the reporting and moderation rules above
  cover these.
- The public page renders text only, without links or images, which keeps it
  unattractive for spam.
- Tests must cover that unknown and revoked tokens reveal nothing.

## Alternatives

- **Public URL by recipe UUID:** cannot be revoked without changing the
  recipe's identity.
- **Frozen copy at share time:** avoids surprising recipients with edits but
  adds a second recipe representation for little gain.
- **Sharing only between accounts:** recipients would need to register.
