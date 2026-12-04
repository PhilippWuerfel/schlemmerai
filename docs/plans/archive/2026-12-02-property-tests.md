# Property Tests for Adding and Removing

**Date:** 2026-12-02
**Status:** In progress

## Outcome

A stateful property test drives long, mixed sequences of adding and removing
through the views, for two users and both lists, and checks after every step
that each list holds exactly what a simple model says. The suite is fast
enough for that, and Hypothesis runs briefly in CI and deeply on request.

## Context

`backend/pantry/tests/test_properties.py` checks single steps: a name appears
once per list ignoring case, and the picker's "already in the list" notice
agrees with adding. Removing, and sequences of steps, are covered only by
fixed examples. Each example takes about 300 ms, almost all of it hashing the
test user's password (PBKDF2, 1.5 million iterations: 287 ms measured).

## Scope

Properties for the stateful test, each from `docs/specs/pantry.md`:

1. After any sequence of adding and removing, each list holds exactly the
   names the model says.
2. Adding works exactly when the name is not in the list yet.
3. Removing never touches another user's list.
4. The pantry and the excluded ingredients are separate lists.
5. Removing an item twice changes nothing the second time.

Plus a plain unit test: the number shown with a list matches its items.

## Non-Goals

- Alphabetical order: the database sorts with the locale's rules, so a test
  could only repeat the database's answer.
- The suggestions: no case-irregular characters occur in the ingredient data.
- Case-insensitive email uniqueness in `accounts` (same pattern, handled by
  allauth); a separate topic if wanted.
- Persisting Hypothesis' example database: a failure found is pinned with
  `@example` instead, which is visible and reviewed.
- Changing app behavior or the spec to make a property pass: a failing
  property is reported with its shrunk example for the owner to decide.

## Work

1. Fast password hashing in tests: a new `backend/conftest.py` sets MD5 as the
   only password hasher in `pytest_configure` (once per run; a function-scoped
   fixture would trip Hypothesis' health check). Production is unaffected.
   Verification: time the full suite before and after;
   `docker compose run --rm --build test` passes.
   Done: 96 tests pass; pytest 122 s before, 35 s after (wall clock 126 s,
   39 s; second of two runs each, `--durations=15`).
2. Unit test for the count: after adding names (one of them twice, in another
   case) and removing one, the number shown matches the items.
   Verification: the test fails against a deliberately wrong count.
3. Stateful test (`RuleBasedStateMachine`) in `test_properties.py`, through
   the views with one logged-in client per user. Rules: add a name (fresh, or
   a case variant of a name already used), remove an item of any user's list
   as the acting user (its own, another user's, or one already removed).
   The model keys names by the database's `lower()` (one judge, as the app).
   Invariant after each step: every list's names equal the model's.
   Verification: a deliberately broken view (e.g. removing without the user
   filter) is found and shrunk; then the real code passes. Add the property to
   the Evidence in `docs/specs/pantry.md`.
   Done: with `remove_item` unfiltered by user, it fails and shrinks to one
   add and one remove by the other user. 25 examples of up to 30 steps take
   11.5 s; one run exercised every kind of removal (own, other user, other
   list, again) and 150 duplicate adds.
4. Hypothesis profiles in `backend/conftest.py`: `ci` (default, today's
   settings) and `deep` (more examples and steps), chosen with
   `HYPOTHESIS_PROFILE`, e.g.
   `docker compose run --rm -e HYPOTHESIS_PROFILE=deep test pytest pantry`.
   Add `.hypothesis` to pytest's `norecursedirs` (removes the collection
   warning) and the command to `AGENTS.md`.
   Verification: the deep run reports the larger example count in
   `--hypothesis-show-statistics`.
   Done: the state machine takes a quarter of the profile's examples and the
   profile's step count. The deep run of `pantry` reports 1000 examples for
   both `@given` tests and runs the state machine 250 times: 41 passed in
   4 min 17 s. The full suite on `ci`: 99 passed in 46 s.

## Risks And Open Questions

- A state machine runs all its examples inside one test's database
  transaction; each run creates fresh users so runs do not see each other.
- Runtime: steps per run times requests per step. Keep the CI profile's step
  count modest and measure it in step 3.

## Completion Criteria

- [x] Properties 1-5 hold in a deep run, and the count test passes.
- [x] A deliberately broken remove is caught by the stateful test.
- [x] The full suite is faster than before step 1, measured.
- [x] `docs/specs/pantry.md` Evidence and `AGENTS.md` Commands are updated.
- [x] Required verification passes.
