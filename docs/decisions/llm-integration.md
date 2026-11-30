# LLM Integration

**Last reviewed:** 2026-11-30
**Status:** Accepted

## Context

Recipe generation and the recipe chat need an LLM. The provider must be
swappable (Claude first, Qwen or others later, possibly an own model
served behind an OpenAI-compatible API). Development, CI, and agents must work
without network access or cost. LLM output is untrusted input.

## Decision

- **Pydantic AI** is the only LLM abstraction. Provider and model come from
  configuration; application code never imports a provider SDK. It is
  installed as `pydantic-ai-slim` with only the extras of the configured
  providers (`anthropic` first).
- **Replaceable library:** only the `llm` app imports `pydantic_ai`. Other
  apps call `llm` services that take and return plain Pydantic models,
  strings, or async iterators of them. Output schemas and prompt blocks are
  plain Pydantic and text with no Pydantic AI types. Chat history is stored
  in an own model (role and text), never as serialized Pydantic AI messages.
  Tests outside `llm` fake the `llm` services, not the library; `llm`'s own
  tests use Pydantic AI's test and function models. Replacing the library
  then rewrites the `llm` adapter and its tests, not the callers, stored
  data, or other tests.
- **Two model slots:** one for generation, one for chat, each set by an
  environment variable. Recipe generation starts with Claude Sonnet 4.6
  (`AI_RECIPE_MODEL`); per-recipe chat starts with Claude Haiku 5.5
  (`AI_CHAT_MODEL`).
- **Structured output:** generation returns Pydantic models that are validated
  before anything is shown as final or saved. The edit schema for stored
  recipes is looser than the generation schema.
- **Prompt assembly:** a stable system prompt (role, rules, the style
  module's guidance) followed by composable per-request context blocks
  (preferences, pantry, mode, request). Later retrieved knowledge is one more
  block.
- **Style modules:** the cooking style the recipes lean towards is a
  self-contained, replaceable module. The Planetary Health Diet (PHD) is the
  first one and the default. A module is one package under `llm/styles/` that
  owns its guidance text and reference values and exposes them as one prompt
  block; nothing outside the package knows its content. The MVP has only this
  module and no user choice; choosing between modules, and retrieval (RAG)
  inside a module, come later.
- **Constraint order:** diet and excluded ingredients are hard constraints,
  then the explicit request, then the style module's default. Generated ingredients are
  also checked against hard constraints in code. For that the model names,
  per ingredient, the exact pantry entry it is (or none) and its origin
  (plant, meat, fish, dairy, egg, honey): the code checks that the named
  entries exist and that no origin breaks the diet, instead of guessing from
  ingredient words, which would misread "eggplant" or "coconut milk".
- **Modes:** Free mode marks ingredients missing from the user's pantry as
  extras. Strict mode uses only the current pantry, including in recipe steps:
  “cooking oil” does not imply “sesame oil”. If three distinct recipes are not
  possible, return an insufficient-pantry result, not recipes. Both modes
  respect exclusions.
- **Chat answers in prose** and never edits a recipe; the user applies changes
  through the edit form.
- **Rendering:** structured output renders through autoescaped templates. Chat
  prose is Markdown, converted by markdown-it-py with raw HTML disabled and
  then cleaned by nh3 against a tag allowlist with no attributes, links, or
  images. Containers holding LLM or user content carry `hx-ignore`.
- **Cost bounds:** output token limits, windowed chat history, input length
  limits, and a per-user daily quota.
- **Offline:** without an API key, a Pydantic AI test or function model
  produces schema-valid output, and all tests use it.

## Consequences

- Prompt caching is available through Pydantic AI's `cache` model setting.
  It only takes effect when the stable prefix exceeds the model's minimum
  cacheable length, anything per-request in the system prompt breaks it, and
  each cache write costs more than uncached input while entries expire after
  minutes. It stays off until traffic makes repeated prefixes within that
  window likely.
- Swapping or adding a provider is a configuration change plus, if needed, an
  optional dependency extra.
- Pydantic AI's default output mode calls an output tool. Newer Claude models
  (Sonnet 5.5, Opus 5.5) reject forced tool choice, so a model upgrade must
  confirm the output mode works, or use native structured output.
- Streaming one structured output with partial validation (cards appear
  while the batch streams) is the least proven part; step 4 of the MVP plan
  prototypes it first.

## Alternatives

- **LiteLLM:** broad provider coverage, but compromised PyPI releases in March
  2026 conflict with the dependency rule.
- **Provider SDKs directly:** best access to provider features, but every
  provider switch touches the adapter, and the fake model and partial
  streaming of structured output must be built by hand. The fallback, behind
  the same `llm` services, if Pydantic AI fails the streaming prototype.
- **Instructor:** structured output with partial streaming across providers
  and lighter than Pydantic AI, but no built-in test or function model. The
  other fallback.
- **LangChain:** large dependency surface for what is single calls and short
  chats.
- **AI-driven recipe editing from chat:** built and removed in `schlemmbot`; it
  duplicated the edit form with far more complexity.
