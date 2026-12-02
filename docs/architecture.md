# Architecture

## System Context

SchlemmerAI is a cooking companion web app for phones and desktops: people keep
a pantry and recipes and generate recipes with an LLM. It is one Django
monolith; neighboring systems are PostgreSQL, Sentry for error reports, an SMTP
provider (Scaleway Transactional Email) for account mail, and the LLM
provider (Anthropic). The MVP scope is in
[the MVP plan](plans/2026-11-25-mvp.md).

## System Structure

- **Django project** (`backend/config`): settings from the environment, URL
  routing, the ASGI entry point, the project-wide form renderer, Sentry setup,
  the app shell view, and the legal pages (about, imprint, privacy).
- **Apps** own their models, services, views, templates, and tests. Present:
  `accounts` (custom user with the cooking preferences, django-allauth
  adapter and forms, settings page, account deletion, language middleware);
  `pantry` (the pantry and excluded-ingredient lists of free-text names, and
  the ingredient picker with its suggestions that the settings page also
  embeds); `llm` (recipe generation and the recipe chat through Pydantic AI,
  the hard-constraint checks, the daily limit, and the cooking style
  modules; the only app that imports `pydantic_ai`).
  `recipes` and `cooking` join with their plan steps.
- **Authentication** is django-allauth (`allauth.account`, email only) under
  `/accounts/`. Its pages render through project overrides in
  `templates/allauth/` (layouts and elements) and `templates/account/`.
- **Templates** (`backend/templates`): `base_document.html` (document head and
  scripts), `base.html` (app shell: sidebar from `lg`, mobile header and
  bottom dock below), `base_bare.html` (pages without app chrome), and shared
  partials under `ui/`. `templates/django/forms/` overrides Django's widget and
  error templates to add the daisyUI classes. The mockups in `docs/design/`
  are the reference for every screen.
- **Assets** (`backend/assets`, `backend/package.json`): Tailwind CSS v4 with
  daisyUI 5 and the SchlemmerAI themes, and htmx 4.
  The build writes `backend/static/`, which is not committed. Own scripts live
  in `backend/assets/js/` and are served as `static/js/` directly
  (`STATICFILES_DIRS`); `app.js` opens dialogs and steps number fields through
  `data-` attributes, because the CSP forbids inline handlers.
- **Translations** (`backend/locale/de/`): English source strings, one German
  catalog. `.mo` files are compiled at image build and dev start, not
  committed. Legal pages are one template per language
  (`templates/legal/{de,en}/`).

## Code Map

- `backend/config/settings.py`: all settings; required environment variables
  fail at startup when missing.
- `backend/config/sentry.py`: server Sentry options and scrubbing.
- `backend/assets/app.css`: theme values mirrored from
  `docs/design/theme.css`.
- `backend/accounts/models.py`: `accounts.User` with the preferences and
  the `Diet` and `TimeBudget` choices.
- `backend/accounts/services.py`: preference updates, verified-email check
  (the LLM gate), account deletion.
- `backend/accounts/demo.py`: the demo users that `manage.py seed_demo`
  resets (development only).
- `backend/accounts/middleware.py`: the signed-in user's language.
- `backend/pantry/data/ingredients.json`: committed ingredient snapshot from
  `tools/ingredients-ingest`; the `load_ingredients` management command
  (run by hand) loads it into `pantry.Ingredient` with `pantry/catalog.py`,
  which also runs the picker's trigram search.
- `backend/pantry/services.py`: the per-user lists and the starter pantry
  (`pantry/basics.py`).
- `backend/pantry/templates/pantry/_picker.html`: the ingredient picker
  partials (list, count, search field, suggestions).
- `backend/llm/services.py`: the entry points other apps use
  (`stream_generation`, `stream_answer`), the gate and the daily limit
  (`LlmCall` rows), and the per-request prompt.
- `backend/llm/agents.py`: the recipe and chat agents, their stable
  instructions, and the model choice (configured model, or the fake models in
  `llm/fake.py` without an API key).
- `backend/llm/constraints.py`: the hard constraints checked on every
  generated recipe.
- `backend/llm/styles/`: cooking style modules; `planetary_health/` holds the
  EAT-Lancet reference values (`reference.json`) and its prompt block.
- `backend/llm/management/commands/try_generation.py`: runs one batch (and
  optionally one chat question) for a user from the terminal.
- `backend/scripts/check_translations.sh`: updates the German catalog and
  fails on missing, untranslated, or fuzzy entries (pre-commit hook).
- `backend/Dockerfile`: stages `assets`, `base`, `dev`, `test`, `prod`.
- `compose.yaml`: development services `db`, `web`, `assets`, and `test`.

## Boundaries and Invariants

- `accounts.User` has a UUID primary key and no username; email is the login
  and is unique regardless of case (database constraint on `Lower(email)`).
- User-owned models use random UUID primary keys; remove URLs address the
  user's row. Pantry and excluded-ingredient names are unique per user
  regardless of case (database constraint on `Lower(name)`).
- Code under `tools/` never runs in the app; its output reaches the app only
  as committed files such as the ingredient snapshot.
- The Content Security Policy allows only same-origin scripts, styles, images,
  fonts, and connections. Templates therefore contain no inline scripts, styles, or event
  handlers; runtime values reach scripts through `<meta>` tags.
- Forms render through `config.forms.FormRenderer` and
  `templates/ui/forms/field.html`, never hand-written field markup.
- `LoginRequiredMiddleware` makes every view require login. Public views are
  marked `@login_not_required`: allauth's sign-in, registration, and reset
  views, and the legal pages.

## Key Runtime Flows

- **Page request:** uvicorn → Django ASGI handler → middleware (security, CSP,
  WhiteNoise for `/static/`, sessions, locale, CSRF, auth, htmx) → view →
  template extending `base.html`.
- **Registration:** allauth signup (email, password, and the preferences,
  with the language prefilled from the request) → user created with the
  chosen preferences (`AccountAdapter.save_user`) → confirmation mail → signed in at once
  → "check your inbox" page. The mailed link confirms the address
  (`EmailAddress.verified`); until then the cook page shows a resend banner.
- **Preferences:** the settings page posts each change with htmx and swaps
  the preferences partial; a language change answers with `HX-Refresh`.
- **Ingredient picker:** typing in the search field sends an htmx GET after
  200 ms and swaps the options. The search field is the name to add; the
  first option is a nameless submit button, so it and Enter submit the typed
  text, while each suggestion is a submit button carrying its name. `app.js`
  moves focus between field and options with the arrow keys. Add and remove
  answer with the list plus an out-of-band count; `app.js` then empties the
  field. Adding a name already in the list answers 204, which htmx does not
  swap, and `app.js` empties the field only after a 200.
- **Recipe generation:** caller builds a `GenerationRequest` →
  `stream_generation` checks the gate and counts the call → the recipe agent
  streams Pydantic AI native structured output → each recipe is checked
  against the hard constraints and yielded once the next one starts (the
  last when the output is validated) → the batch ends with the insufficient
  pantry message or the token usage, which is stored on the `LlmCall`.
- **Error report and LLM tracing:** unhandled server exceptions go through the
  Sentry Django integration and `before_send` when `SENTRY_DSN` is set. When
  `SENTRY_LLM_TRACES_SAMPLE_RATE` is above `0`, `stream_generation` and
  `stream_answer` also emit independent LLM root spans (`llm.generation`,
  `llm.chat`) with Pydantic AI `gen_ai` child spans scrubbed by
  `before_send_span`; ordinary HTTP requests are not sampled. Browser errors
  are not reported.

## Deployment and Operations

- Development: `docker compose up` runs PostgreSQL 18, the app with uvicorn
  `--reload` on `127.0.0.1:8000` (migrations run on start), and the asset
  watcher. Local secrets go in `.envs/.app.dev` (see
  `.envs/.app.dev.example`). Each checkout, Git worktrees included, is its
  own Compose project named after its directory, so parallel checkouts share
  no containers, data, or image tags; `WEB_PORT` moves the app's host port.
- Tests: `docker compose run --rm --build test` builds a self-contained image
  with Chromium and runs pytest against the Compose database. The same command
  runs in the `pre-push` hook and in CI (`.github/workflows/ci.yml`), which
  also runs the pre-commit hooks.
- Production image: the `prod` stage collects static files at build time and
  runs uvicorn as a non-root user behind Traefik. Production Compose and the
  deploy workflow follow in MVP step 7; a deploy runs `migrate`.

## Cross-Cutting Concerns

- **Configuration:** environment variables only, listed in
  `.envs/.app.dev.example`. `AI_RECIPE_MODEL` and `AI_CHAT_MODEL` are
  Pydantic AI model strings (`anthropic:…`); without `ANTHROPIC_API_KEY`
  the fake models answer; `AI_DAILY_LIMIT` caps LLM calls per user and day.
  Without `DJANGO_DEBUG`, secure cookies, HSTS, SSL
  redirect, and the Traefik `X-Forwarded-Proto` header apply, and startup
  fails without `SMTP_HOST` and `EMAIL_FROM`.
- **Email:** Django `MAILERS`: SMTP (STARTTLS) when `SMTP_HOST` is set,
  otherwise the console backend (development, CI, agents); tests use locmem.
- **Localization:** `LocaleMiddleware` with German and English and no URL
  prefixes chooses from Accept-Language; `UserLanguageMiddleware` then
  activates a signed-in user's saved language. Templates mark text for
  translation.
- **Error and LLM monitoring:** Sentry's `data_collection` turns off user
  identity, IP inference, cookies, headers (except an allowlist), bodies, query
  strings, stack-frame variables, and `gen_ai` inputs and outputs;
  `before_send` and `before_send_span` replace `/r/<token>` in URLs with
  `/r/[token]` and drop raw query strings and CLI arguments. `AnthropicIntegration`
  is disabled so `PydanticAIIntegration` is the single provider-agnostic source
  of `gen_ai` spans.

## External Dependencies

- PostgreSQL 18 with the `pg_trgm` extension (created by the first `pantry`
  migration) for the ingredient suggestions; `django.contrib.postgres`
  provides the lookups and indexes.
- Sentry (optional; enabled by `SENTRY_DSN`).
- Scaleway Transactional Email over SMTP (production).
- django-allauth (accounts).
- Anthropic API (recipe generation with Claude Sonnet 4.6, chat with Claude
  Haiku 5.5) through `pydantic-ai-slim[anthropic]`.

## Current Decisions

- [Application stack](decisions/application-stack.md)
- [UI components](decisions/ui-components.md)
- [LLM integration](decisions/llm-integration.md)
- [Account access](decisions/account-access.md)
- [Localization](decisions/localization.md)
- [Recipe sharing](decisions/recipe-sharing.md)
