# Application Stack

**Last reviewed:** 2026-11-26
**Status:** Accepted

## Context

The app is built by one developer with coding agents and runs on a small VPS.
Earlier attempts lost time to experimental frameworks and ORMs. Dependencies
must be widely adopted and actively maintained. A different web frontend or a
mobile app may be added later without replacing the backend.

## Decision

- **Monolith:** one repository, one Django project under `backend/`. Later
  frontends go beside it (`frontend/`, `mobile/`).
- **Django 6.x** with PostgreSQL, Python managed by **uv**. Upgrade to the next
  LTS release when it ships.
- **Server-rendered UI** with Django templates, template partials, and
  **htmx 4**, pinned to an exact 4.0.x release and served as a static file.
  **django-htmx** provides the request details (`request.htmx`) and response
  helpers; its `htmx_script` tag is not used while it bundles an htmx 4 beta.
- **Layering:** views stay thin (authentication, validation, rendering).
  Domain logic lives in `services.py` modules that take and return Pydantic or
  model objects and never touch requests or responses. A later JSON API calls
  the same services.
- **Apps:** `accounts`, `pantry`, `recipes`, `cooking`, `llm`; a `knowledge` app
  joins with the knowledge-base plan. Each app owns its models, services,
  views, schemas, templates, and tests.
- **Users:** a custom user model `accounts.User` exists from the first
  migration. Email is the login identifier and unique regardless of case;
  there is no username field. allauth runs in email-only mode on top of it.
- **Admin:** the Django admin is enabled from the start, and each app registers
  its models.
- **Runtime:** ASGI with uvicorn so LLM streaming does not block workers;
  WhiteNoise serves static files.
- **Ownership:** every user-owned query filters by the owner in the query
  itself; foreign keys to the user cascade on delete.
- **Identifiers:** user-owned models use random UUID primary keys, so URLs
  reveal neither record counts nor neighboring records. Sequential ids stay
  limited to reference data such as ingredients.
- **Content Security Policy:** Django's built-in CSP support with a strict
  policy: no inline scripts, styles, or event handlers, and no `hx-on`.
- **Testing:** pytest, pytest-django, pytest-playwright, factory_boy.
- **Error monitoring:** Sentry reports unhandled Django and browser errors so
  failures on either side can be diagnosed after deployment. `PUBLIC_SENTRY_DSN`
  enables reporting; without it neither side sends events. `SENTRY_ENVIRONMENT`
  labels events. Exclude credentials, share tokens, and user content (including
  prompts and recipes) from reports.
- **Code checks:** ruff (lint and format) for Python and djLint for templates,
  run as pre-commit hooks; CI runs the same hooks.
- **Deployment:** Docker Compose locally and in production; production joins
  the shared Traefik `proxy` network from `vps-infra` with the `web` service
  only.

## Consequences

- HTMX views return HTML, so a later SPA or mobile app needs a new API layer.
  The service layer keeps that addition small.
- npm's `latest` tag, unpinned CDN URLs, and most tutorials still mean htmx 2,
  and some htmx 2 attributes changed meaning in htmx 4 (`hx-disable` is now
  `hx-ignore`); use the htmx 4 documentation.
- One language (Python) for all runtime code; Node runs only in the CSS build
  stage and the development CSS watcher.

## Alternatives

- **SvelteKit or another JS full-stack framework:** used in `schlemmbot`;
  experimental features and ORM churn cost more than they saved.
- **FastAPI with a separate frontend:** used in `planetary-health-diet`; two
  codebases and no built-in admin, auth, or templates.
- **Microservices or a split repository:** no need at this size.
