# syntax=docker/dockerfile:1

# ---- assets: Tailwind/daisyUI CSS and htmx (Node runs only here) ----
FROM node:24-slim AS assets
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
RUN npm run build

# ---- base: Python runtime dependencies ----
FROM python:3.14-slim AS base
COPY --from=ghcr.io/astral-sh/uv:0.12.9 /uv /bin/uv
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/opt/venv \
    PATH=/opt/venv/bin:$PATH
# gettext: compilemessages for the translation catalogs.
RUN apt-get update && apt-get install -y --no-install-recommends gettext \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

# ---- dev: source is bind-mounted; the assets service writes static/ ----
FROM base AS dev
RUN uv sync --frozen --no-install-project
EXPOSE 8000
CMD ["sh", "-c", "python manage.py migrate && python manage.py compilemessages --ignore=.venv --ignore=node_modules && uvicorn config.asgi:application --host 0.0.0.0 --port 8000 --reload"]

# ---- test: self-contained image with Chromium for pytest-playwright ----
FROM base AS test
ENV PLAYWRIGHT_BROWSERS_PATH=/ms-playwright
# The Playwright driver needs libatomic, which the slim image lacks.
RUN apt-get update && apt-get install -y --no-install-recommends libatomic1 \
    && rm -rf /var/lib/apt/lists/* \
    && uv sync --frozen --no-install-project \
    && playwright install --with-deps chromium
COPY . .
COPY --from=assets /app/static ./static
RUN DJANGO_SECRET_KEY=build POSTGRES_HOST=unused POSTGRES_DB=unused \
    POSTGRES_USER=unused POSTGRES_PASSWORD=unused SMTP_HOST=unused SMTP_USER=unused \
    SMTP_PASS=unused EMAIL_FROM=unused \
    sh -c "python manage.py collectstatic --noinput && python manage.py compilemessages --ignore=.venv --ignore=node_modules"
CMD ["pytest"]

# ---- prod ----
FROM base AS prod
COPY . .
COPY --from=assets /app/static ./static
RUN DJANGO_SECRET_KEY=build POSTGRES_HOST=unused POSTGRES_DB=unused \
    POSTGRES_USER=unused POSTGRES_PASSWORD=unused SMTP_HOST=unused SMTP_USER=unused \
    SMTP_PASS=unused EMAIL_FROM=unused \
    sh -c "python manage.py collectstatic --noinput && python manage.py compilemessages --ignore=.venv --ignore=node_modules"
RUN useradd --system --uid 10001 app
USER app
EXPOSE 8000
CMD ["uvicorn", "config.asgi:application", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers", "--forwarded-allow-ips", "*"]
