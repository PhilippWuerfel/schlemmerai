# SchlemmerAI

A cooking companion web app: keep a pantry and recipes, and generate recipes
with an LLM. One Django monolith with PostgreSQL; see
[docs/architecture.md](docs/architecture.md).

## Run It Locally

You need Docker with Compose; the host needs no Python or Node.

```sh
docker compose up
```

This builds the images, applies the migrations, and serves the app on
http://localhost:8000. Your data stays in a Docker volume between runs.

The first time, in a second terminal, load the ingredient suggestions and
create the demo users:

```sh
docker compose exec web python manage.py load_ingredients
docker compose exec web python manage.py seed_demo
```

Log in as `demo@schlemmerai.test`, or as `admin@schlemmerai.test` for
`/admin/`, with the password `demo-password-dev-only`. Running `seed_demo`
again resets the demo users and whatever they changed.

For local secrets (for example `ANTHROPIC_API_KEY`), copy
`.envs/.app.dev.example` to `.envs/.app.dev`.

## Tests

```sh
docker compose run --rm --build test
```

Pass pytest arguments after `test`, e.g. `... test pytest accounts`.

## A Second Checkout (Git Worktree)

Each checkout is its own Compose project, named after its directory, with its
own database. In a worktree, start the app on a free port, then remove its
containers and data before you remove the worktree:

```sh
WEB_PORT=8001 scripts/worktree-setup.sh   # start, load suggestions, demo users
scripts/worktree-teardown.sh              # before `git worktree remove`
```
