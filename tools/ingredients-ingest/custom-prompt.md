# Custom Ingredients — LLM Prompt

Use this prompt with any LLM (ChatGPT, Claude, local model) to generate custom
ingredient entries from `in/missing_ingredients_custom.txt`.

## Workflow

1. Open `in/missing_ingredients_custom.txt` — this contains free-text notes about
   ingredients the BLS doesn't cover with everyday terms (e.g. "Nudeln", "Spaghetti").
2. Copy the **prompt** below into your LLM of choice.
3. Paste the contents of `missing_ingredients_custom.txt` where indicated.
4. Save the LLM's JSON output to `in/ingredients-custom-raw.json`.
5. Run `uv run custom_ingest.py` to validate and produce `out/ingredients-custom.json`.
6. Run `uv run ingest.py <BLS xlsx>` to merge into `out/ingredients.json`.

---

## Prompt

```
You are generating ingredient reference data entries for a bilingual (German/English)
cooking app. The app already has ~3,000 ingredients from the German BLS 4.0 food
database, but some everyday terms are missing because the BLS uses scientific names
(e.g. "Teigwaren" instead of "Nudeln").

Your task: convert the user's notes into a JSON array of ingredient entries.

Rules:
- Each entry needs: blsCode, nameDe, nameEn
- blsCode format: "CUSTOM-" followed by exactly 6 digits, starting from CUSTOM-000001
  and incrementing (CUSTOM-000002, CUSTOM-000003, ...)
- nameDe: the German everyday term (lowercase unless it's a proper noun in German —
  German nouns are always capitalized)
- nameEn: the English equivalent (lowercase)
- Do NOT include isRaw or blsGroup — those are set automatically
- Each entry should be a distinct ingredient. If the user writes "Nudeln (alle Sorten)",
  create entries for the most common specific types (Spaghetti, Penne, etc.) plus a
  generic "Nudeln" entry
- Avoid duplicates with common BLS terms. If a term already exists in the BLS under its
  everyday name, skip it

Output ONLY the JSON array, no explanation. Example format:

[
  { "blsCode": "CUSTOM-000001", "nameDe": "Nudeln", "nameEn": "pasta" },
  { "blsCode": "CUSTOM-000002", "nameDe": "Spaghetti", "nameEn": "spaghetti" }
]

Here are the user's notes:

---
{PASTE CONTENTS OF missing_ingredients_custom.txt HERE}
---
```

---

## After the LLM

Save the output as `in/ingredients-custom-raw.json` (this file is gitignored).
Then validate and produce the tracked output:

```sh
uv run custom_ingest.py
```

This checks every entry against the guards (code format, no duplicates, no BLS
collision) and writes `out/ingredients-custom.json`. If validation fails, fix the
raw file and re-run.

Finally, merge into the final seed file:

```sh
uv run ingest.py in/BLS_4_0_Daten_2025_DE.xlsx
```

This reads `out/ingredients-custom.json` and merges it with the BLS pool into
`out/ingredients.json` — the file the app seeds from.
