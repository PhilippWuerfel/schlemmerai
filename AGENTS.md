# AGENTS.md

<!-- Replace this comment with one short paragraph: what the project is, who
maintains it, and the constraints that shape every change. -->

This file holds only what the code does not show; prefer enforcing a rule with
tooling, and delete a line once it no longer changes what an agent does.

## Ask First

- Take a destructive or irreversible action, or change production.
- Add or replace a dependency, integration, permission, or credential.
- Change a public interface, persisted data, protocol, or configuration in a
  way that may require compatibility or migration work.
- Change behavior or boundaries in a way that conflicts with a specification,
  `docs/architecture.md`, or an accepted decision.
- Depart from an approved active plan.

<!-- Add project-specific approval boundaries here. -->

## Working Preferences

- Do not add `Co-authored-by` trailers to commits.
- Agreed steps and owner-provided conditions are constraints. A concern is not
  permission to redesign the agreed approach; raise it first.
- Do not invent scale, users, availability needs, or future requirements: no
  speculative workarounds, rollback automation, or configurability.
- Assess security findings against code and configuration; scanner severity
  alone does not justify work. Avoid broad audits without a concrete reason.
- Match test scope to risk. Never weaken, skip, or retry checks to get green;
  an unrun required check is missing evidence, not a pass.
- Update the governing specification, architecture section, or decision in the
  same change as the behavior.
- Work in the primary checkout on a new branch from freshly fetched
  `origin/main`. For larger tasks, propose isolated subtasks in
  `.worktrees/<task>/` branched from the task branch; bring finished subtasks
  in uncommitted with `git merge --squash`, then remove the worktree. Worktrees
  isolate checkout and branch state. Where the project runs its services per
  worktree (see Commands), start them with the project's worktree setup, run
  checks in the worktree, and remove its services and data with the project's
  worktree teardown before removing it; otherwise run only checks there that
  need neither, and run app and UI checks in the primary checkout.

<!-- Add owner preferences only after a real correction made them necessary. -->

## Commands

- Run the app: `docker compose up` (http://localhost:8000; the host needs no
  Python or Node). `scripts/worktree-setup.sh` starts it in the background,
  loads the ingredient suggestions, and resets the demo users and the admin
  from `backend/accounts/demo.py`; log in as `demo@schlemmerai.test` or, for
  `/admin/`, `admin@schlemmerai.test`, password `demo-password-dev-only`.
- Tests: `docker compose run --rm --build test` (pass pytest arguments after
  `test`, e.g. `... test pytest accounts`).
- Each checkout is its own Compose project, named after its directory, with
  its own database, data, and images (the primary checkout's is
  `schlemmerai`). Run a second app with `WEB_PORT=8001 docker compose up`.
  Worktree setup is `scripts/worktree-setup.sh`. Before removing a worktree,
  run `scripts/worktree-teardown.sh` in it: it removes the worktree's
  containers, database, and images, and refuses the primary checkout.
- Code checks: `cd backend && uv run pre-commit run --all-files`; install the
  hooks once with `uv run pre-commit install`.
- Host-side Python commands need the variables from `compose.yaml`; prefer
  `docker compose exec web python manage.py ...`.
- Translations: after changing user-facing strings, run
  `backend/scripts/check_translations.sh` (updates
  `backend/locale/de/LC_MESSAGES/django.po`; needs gettext on the host), fill
  in the German `msgstr` entries, and run it again until it passes.

<!-- List the few entry-point commands: full check, single test, build, run.
Point to the project tooling for the rest. -->

## Invariants The Code Does Not Show

<!-- List constraints an agent cannot derive from the code: data conventions,
generated or vendored paths that must not be edited, intent where two patterns
coexist, and security boundaries that must hold. -->

## Read When Relevant

- Changing product or domain behavior: `docs/specs/README.md`, then the topic.
- Changing architecture or a boundary: `docs/architecture.md` and
  `docs/decisions/README.md`.
- Ongoing multi-step work: `docs/plans/README.md`.
- Changing screens or UI behavior: `docs/decisions/ui-components.md` and the
  mockups in `docs/design/`.
- Repeatable procedures: `.agents/skills/README.md`.

## Knowledge Ownership

Specifications hold behavior that must stay true, decisions hold the rationale
for non-obvious choices someone might reopen, architecture holds the current
system shape, plans or issues hold upcoming work, and Git holds history. Keep
each concept in one place, and delete completed plans and obsolete decisions.

Shared files come from the Copier template named in `.copier-answers.yml`.
Make generally useful improvements there and pull them in with
`uvx copier update`; local edits are kept across updates.
