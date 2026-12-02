# Plans

Repository plans coordinate concrete work that is long-running, interruptible,
or needs coordination beyond the current task. Use the current session or an
issue for focused work. The complete boundary between document types is defined
in the [knowledge ownership section](../../AGENTS.md#knowledge-ownership).

## Active Plans

| Plan | Date | Status |
|---|---|---|
| [MVP](2026-11-25-mvp.md) | 2026-11-25 | In progress |
| [Property tests for adding and removing](2026-12-02-property-tests.md) | 2026-12-02 | In progress |

## Lifecycle

- Name a plan `YYYY-MM-DD-topic.md`, include its date and current status, and add
  it to the active index.
- [`_template.md`](_template.md) is an authoring template, not an active plan.
  Copy it to the dated topic name, add that file rather than the template to the
  index, and keep it current while implementation proceeds.
- Move durable behavior and system facts to specifications or architecture and
  durable rationale to a decision when the work finishes.
- Delete the completed plan by default and use Git for ordinary history.
- Archive a completed plan only when its execution history has concrete
  operational value for a migration, incident, or rollout.

Archived plans use `Completed` status and are not active guidance.
