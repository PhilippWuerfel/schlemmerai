# AGENTS.md

This file holds only what the code does not show; prefer enforcing a rule with
tooling, and delete a line once it no longer changes what an agent does.

## Ask First

- Take a destructive or irreversible action, or change production.
- Push to `main` or merge a pull request.
- Add or replace a dependency, integration, permission, or credential.
- Change a public interface, persisted data, protocol, or configuration in a
  way that may require compatibility or migration work.
- Change behavior or boundaries in a way that conflicts with a specification,
  `docs/architecture.md`, or an accepted decision.
- Depart from an owner-agreed outcome, constraint, or acceptance criterion.

## Working Preferences

- Do not add `Co-authored-by` trailers to commits.
- Agreed steps and owner-provided conditions are constraints. A concern is not
  permission to redesign the agreed approach; raise it first.
- Do not invent scale, users, availability needs, or future requirements: no
  speculative workarounds, rollback automation, or configurability.
- Assess security findings against code and configuration; scanner severity
  alone does not justify work. Avoid broad audits without a concrete reason.
- Before implementation, state observable acceptance criteria and planned
  checks in the session, issue or plan. Outside a plan, a request that already
  settles the behavior confirms them; if it leaves behavior open, propose
  criteria and wait for the owner. Pass the criteria unchanged to the review
  and the pull request, and the owner's request to the review. Derive expected
  results from intended behavior, not from the implementation under test.
- Match test scope to risk. Never weaken or skip checks, or rerun them until
  they pass; an unrun required check is missing evidence, not a pass.
- Record a check that failed unexpectedly, or a test that missed a bug, under
  Unexpected Failures in the pull request it belongs to. If it belongs to none
  and is still open, propose an issue to the owner.
- Consider property-based tests when a rule must hold across many inputs or
  operation sequences and violations can be checked reliably. Use example-based
  tests for specific scenarios and known regressions.
- Update the governing specification, architecture section, or decision in the
  same pull request as the behavior.
- Before reporting a change as done or opening its pull request, also outside
  a plan, have the diff reviewed in a subagent: with `review-change`, and also
  with `documentation-review` if it changes documentation. A documentation-only
  change needs only `documentation-review`. Report the findings.
- Give each pull request its own branch from the latest `origin/main`, or from
  the branch it builds on.
- Parallel work gets its own worktree under `.worktrees/`; never change
  another agent's checkout.
- In a worktree, start its own services and data with the project's worktree
  setup, run checks there, and run the worktree teardown before removing it.
  Read-only reference data stays in the primary checkout and is shared, not
  copied.

## Commands

- Run the app: `docker compose up` (http://localhost:8000; the host needs no
  Python or Node). `scripts/worktree-setup.sh` starts it in the background,
  loads the ingredient suggestions, and resets the demo users and the admin
  from `backend/accounts/demo.py`; log in as `demo@schlemmerai.test` or, for
  `/admin/`, `admin@schlemmerai.test`, password `demo-password-dev-only`.
- Tests: `docker compose run --rm --build test` (pass pytest arguments after
  `test`, e.g. `... test pytest accounts`). Deeper property tests:
  `docker compose run --rm --build -e HYPOTHESIS_PROFILE=deep test pytest pantry`.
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

## Invariants The Code Does Not Show

- User-facing text exists in German and English, through gettext.
- Screens work on phone and desktop viewports, as in the mockups in
  `docs/design/`.
- Tests never call an LLM provider (see `docs/decisions/llm-integration.md`).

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
`uvx copier update`; local edits are kept, and edits that overlap a
template change show up as conflict markers.
