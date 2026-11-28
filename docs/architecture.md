# Architecture

## System Context

SchlemmerAI is a cooking companion web app for phones and desktops: people keep
a pantry and recipes and generate recipes with an LLM. It is one Django
monolith; neighboring systems are PostgreSQL, Sentry for error reports, and
(in later steps) an SMTP provider and the LLM provider. The MVP scope is in
[the MVP plan](plans/2026-11-25-mvp.md).

## System Structure

- **Django project** (`backend/config`): settings from the environment, URL
  routing, the ASGI entry point, the project-wide form renderer, Sentry setup,
  and the app shell view.
- **Apps** own their models, services, views, templates, and tests. Present:
  `accounts` (custom user model). `pantry`, `recipes`, `cooking`, and `llm`
  join with their plan steps.
- **Templates** (`backend/templates`): `base_document.html` (document head and
  scripts), `base.html` (app shell: sidebar from `lg`, mobile header and
  bottom dock below), `base_bare.html` (pages without app chrome), and shared
  partials under `ui/`. The mockups in `docs/design/` are the reference for
  every screen.
- **Assets** (`backend/assets`, `backend/package.json`): Tailwind CSS v4 with
  daisyUI 5 and the SchlemmerAI themes, and htmx 4.
  The build writes `backend/static/`, which is not committed.

## Code Map

- `backend/config/settings.py`: all settings; required environment variables
  fail at startup when missing.
- `backend/config/sentry.py`: server Sentry options and scrubbing.
- `backend/assets/app.css`: theme values mirrored from
  `docs/design/theme.css`.
- `backend/accounts/models.py`: `accounts.User`.
- `backend/Dockerfile`: stages `assets`, `base`, `dev`, `test`, `prod`.
- `compose.yaml`: development services `db`, `web`, `assets`, and `test`.

## Boundaries and Invariants

- `accounts.User` has a UUID primary key and no username; email is the login
  and is unique regardless of case (database constraint on `Lower(email)`).
- User-owned models use random UUID primary keys.
- The Content Security Policy allows only same-origin scripts, styles, images,
  fonts, and connections. Templates therefore contain no inline scripts, styles, or event
  handlers; runtime values reach scripts through `<meta>` tags.
- Forms render through `config.forms.FormRenderer` and
  `templates/ui/forms/field.html`, never hand-written field markup.

## Key Runtime Flows

- **Page request:** uvicorn → Django ASGI handler → middleware (security, CSP,
  WhiteNoise for `/static/`, sessions, locale, CSRF, auth, htmx) → view →
  template extending `base.html`.
- **Error report:** unhandled server exceptions go through the Sentry Django
  integration and `before_send` when `SENTRY_DSN` is set. Browser errors are
  not reported.

## Deployment and Operations

- Development: `docker compose up` runs PostgreSQL 18, the app with uvicorn
  `--reload` on `127.0.0.1:8000` (migrations run on start), and the asset
  watcher. Local secrets go in `.envs/.app.dev` (see
  `.envs/.app.dev.example`).
- Tests: `docker compose run --rm --build test` builds a self-contained image
  with Chromium and runs pytest against the Compose database. The same command
  runs in the `pre-push` hook and in CI (`.github/workflows/ci.yml`), which
  also runs the pre-commit hooks.
- Production image: the `prod` stage collects static files at build time and
  runs uvicorn as a non-root user behind Traefik. Production Compose and the
  deploy workflow follow in MVP step 7.

## Cross-Cutting Concerns

- **Configuration:** environment variables only, listed in
  `.envs/.app.dev.example`. Without `DJANGO_DEBUG`, secure cookies, HSTS, SSL
  redirect, and the Traefik `X-Forwarded-Proto` header apply.
- **Localization:** `LocaleMiddleware` with German and English and no URL
  prefixes; templates mark text for translation.
- **Error reporting:** Sentry's `data_collection` turns off user identity, IP
  inference, cookies, headers (except an allowlist), bodies, query strings,
  and stack-frame variables; `before_send` replaces `/r/<token>` in URLs with
  `/r/[token]`.

## External Dependencies

- PostgreSQL 18.
- Sentry (optional; enabled by `SENTRY_DSN`).

## Current Decisions

- [Application stack](decisions/application-stack.md)
- [UI components](decisions/ui-components.md)
- [LLM integration](decisions/llm-integration.md)
- [Account access](decisions/account-access.md)
- [Localization](decisions/localization.md)
- [Recipe sharing](decisions/recipe-sharing.md)
