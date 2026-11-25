# Decisions

Decision records explain consequential, non-obvious choices whose current
rationale helps maintainers avoid reopening the same question. The complete
boundary between document types is defined in the
[knowledge ownership section](../../AGENTS.md#knowledge-ownership).

## Current Decisions

| Topic | Decision | Status |
|---|---|---|
| [Application stack](application-stack.md) | Django monolith, PostgreSQL, htmx 4, custom user model, service layer for later frontends | Accepted |
| [UI components](ui-components.md) | Tailwind with daisyUI and a shadcn-style theme, native HTML primitives, project-wide form renderer | Accepted |
| [LLM integration](llm-integration.md) | Pydantic AI, two model slots, validated structured output, offline fake model | Accepted |
| [Account access](account-access.md) | allauth, open registration, LLM features after email verification, Scaleway SMTP | Accepted |
| [Progressive web app](progressive-web-app.md) | Installable PWA, hand-written service worker, offline page only, no cached user pages | Proposed |
| [Localization](localization.md) | Django i18n, German and English, LLM output in the user's language | Accepted |
| [Recipe sharing](recipe-sharing.md) | Revocable public link per recipe via random token, read-only `noindex` page without owner data | Accepted |

## Lifecycle

- Add a record only when a maintainer could reasonably revisit a consequential
  choice without understanding its tradeoffs.
- Keep one short record per independently changeable topic and use a stable,
  lowercase, dash-separated topic name without a sequence number.
- Use `Proposed` while a new topic has no accepted choice and `Accepted` once the
  choice is adopted.
- Update the topic in place when its context, choice, or rationale changes.
- Keep earlier rationale only while it explains a current constraint,
  compatibility requirement, migration, or recurring question.
- Use Git for ordinary history and delete obsolete records.
- Create a new file only for a distinct topic that can change independently, not
  because an existing choice was revised.

[`_template.md`](_template.md) is an authoring template, not a current decision.
Copy it to a stable topic name and add that file, never the template itself, to
the index. Keep current system facts in architecture or specifications and
active work in a plan or issue.
