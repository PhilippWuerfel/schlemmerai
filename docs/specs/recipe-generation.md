# Recipe Generation and Chat

**Last reviewed:** 2026-11-30

## Scope

The LLM services behind cooking and the recipe chat: who may call them, the
daily limit, what a generation request yields, the hard constraints checked
in code, and the chat answer. The screens that use them follow in MVP steps 5
and 6.

## Behavior

- **Access:** only users with a verified email may call the LLM; others get
  `LlmUnavailable("unverified")` and nothing is counted.
- **Daily limit:** every generation batch and every chat answer is one call.
  A call is counted before the provider is asked, so failed or empty answers
  count too. At `AI_DAILY_LIMIT` calls since local midnight (Europe/Berlin)
  further calls get `LlmUnavailable("limit")`.
- **Generation request:** the first wish, every follow-up (each adds to the
  wish), the titles already shown, the language, the pantry, pantry-only
  mode, the excluded ingredients, the diet, the servings, and the time
  budget. Wishes are at most 500 characters, with at most 10 follow-ups.
- **Generation result:** either exactly 3 recipes with distinct titles, or,
  only in pantry-only mode, an "insufficient pantry" message with no
  recipes. Each recipe is delivered as soon as it is complete, before the
  rest of the batch has arrived. An answer with a different number of
  recipes fails; it is not sent to the model again.
- **Recipes:** title, total minutes, servings, ingredients (name, amount, the
  pantry entry it is, if any, and its origin), and steps. An ingredient
  without a pantry entry is an extra.
- **Hard constraints, checked in code on every recipe:** the servings asked
  for; no more minutes than the time budget; no title already shown; every
  named pantry entry exists in the pantry (ignoring case); in pantry-only
  mode every ingredient is a pantry entry; no ingredient origin the diet
  forbids (pescetarian: meat; vegetarian: meat and fish; vegan: every animal
  origin, including honey); no excluded ingredient in the ingredient names or
  steps, matched word by word with simple plural forms. A recipe that breaks
  one stops the batch with `ConstraintViolation`; recipes delivered before it
  were already checked. An "insufficient pantry" answer outside pantry-only
  mode is a violation too.
- **Cooking style:** recipes lean towards the default style module, the
  Planetary Health Diet with the EAT-Lancet 2025 reference intakes, when the
  constraints and the wish leave room.
- **Chat:** a question about one recipe (at most 1000 characters) is answered
  as streamed Markdown prose, with the recipe, the diet, and the excluded
  ingredients as context and the latest 10 turns of the conversation. The
  chat never changes the recipe.
- **Without an API key** fake models answer: three recipes built from the
  pantry that keep the hard constraints, numbered after the titles already
  shown; in pantry-only mode with fewer than 5 pantry items the
  "insufficient pantry" message; a fixed chat answer.

## Evidence

- `backend/llm/services.py`, `backend/llm/constraints.py`,
  `backend/llm/agents.py`, `backend/llm/fake.py`.
- `backend/llm/tests/test_services.py`, `backend/llm/tests/test_constraints.py`,
  `backend/llm/tests/test_boundary.py`.

## Related Documentation

- [LLM integration](../decisions/llm-integration.md)
- [Account access](../decisions/account-access.md)
