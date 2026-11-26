# Account Access

**Last reviewed:** 2026-11-26
**Status:** Accepted

## Context

Registration is open from the MVP onward. LLM calls cost money, so strangers
must not be able to use them unchecked. Transactional email is needed for
verification and password reset, and must work offline in development.

## Decision

- **django-allauth** handles registration, login, email verification, password
  reset, and email change. Users sign in with their email; there are no
  usernames.
- **Access gate:** users can sign in right after registration; LLM features
  (generation and chats) require a verified email.
- **Daily quota** per user on LLM calls, counted in the database.
- **Email:** Django's SMTP backend with Scaleway Transactional Email in
  production (`smtp.tem.scaleway.com`, port 587, STARTTLS). The console
  backend logs mail in development, CI, and agent runs. Production fails at
  startup without SMTP settings.
- **Provider requirement:** the email provider must not rewrite or wrap links,
  because single-use verification links break otherwise.
- **Account deletion** removes all user data through cascading foreign keys.
- **Legal pages** (imprint, privacy) name Scaleway and the LLM provider as
  processors. The privacy notice also explains what error data is sent to
  Sentry and why.

## Consequences

- The sending domain needs SPF, DKIM, and DMARC records before production
  registration opens.
- allauth's headless mode is available if a later SPA or mobile app needs
  authentication over an API.

## Alternatives

- **Django's built-in auth only:** no email verification flow; it would have to
  be written by hand.
- **Hard verification gate before login:** blocks users from looking around
  before the mail arrives, without protecting more than the LLM gate.
- **Invite-only registration:** not wanted for the MVP.
