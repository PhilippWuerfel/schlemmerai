#!/usr/bin/env python3
"""Custom ingredient entries — validate raw LLM output → deterministic seed JSON.

NON-RUNTIME. Takes the raw (untracked) LLM output from in/ingredients-custom-raw.json,
applies deterministic guards, and writes the tracked out/ingredients-custom.json.

Input  : in/ingredients-custom-raw.json (gitignored, produced by an LLM from custom-prompt.md).
Output : out/ingredients-custom.json (tracked, deterministic).

Guards (fail-fast on violation):
  - every blsCode must match /^CUSTOM-\\d{6}$/
  - no duplicate blsCode within the custom set (blsCode is the seed's upsert key,
    so a dup would silently overwrite a sibling at seed time)
  - no duplicate nameDe within the custom set
  - no nameDe already present in BLS (the non-custom entries of the last
    out/ingredients.json; ingest.py rechecks against the xlsx) — the custom entry
    would be redundant. Matching is exact (casefold); near-matches like "Nudeln" vs
    BLS "Teigwaren" are the point of the custom set, and fuzzy ranking is the
    runtime search's job, not this guard's.

Fields set deterministically (overriding any LLM output):
  - blsGroup = "CUSTOM"
  - isRaw = false

Usage:
  uv run custom_ingest.py
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

CUSTOM_CODE = re.compile(r"^CUSTOM-\d{6}$")

HERE = Path(__file__).resolve().parent
RAW_PATH = HERE / "in" / "ingredients-custom-raw.json"
MERGED_PATH = HERE / "out" / "ingredients.json"
OUT_PATH = HERE / "out" / "ingredients-custom.json"


def main() -> int:
    if not RAW_PATH.is_file():
        print(f"error: raw input not found: {RAW_PATH}", file=sys.stderr)
        print("       run the LLM prompt first (see custom-prompt.md)", file=sys.stderr)
        return 2

    raw: list[dict] = json.loads(RAW_PATH.read_text(encoding="utf-8"))
    if not isinstance(raw, list):
        print("error: raw input must be a JSON array", file=sys.stderr)
        return 1

    bls_names: set[str] = set()
    if MERGED_PATH.is_file():
        merged = json.loads(MERGED_PATH.read_text(encoding="utf-8"))
        bls_names = {it["nameDe"].casefold() for it in merged if it["blsGroup"] != "CUSTOM"}

    seen_codes: set[str] = set()
    seen_names: set[str] = set()
    items: list[dict] = []

    for i, entry in enumerate(raw):
        code = entry.get("blsCode", "")
        name_de = entry.get("nameDe", "")
        name_en = entry.get("nameEn", "")

        if not CUSTOM_CODE.match(code):
            print(
                f"error: entry {i} has invalid blsCode '{code}' "
                f"(expected CUSTOM-NNNNNN, 6 digits)",
                file=sys.stderr,
            )
            return 1

        if code in seen_codes:
            print(f"error: duplicate blsCode '{code}' in custom entries", file=sys.stderr)
            return 1

        if not name_de or not name_en:
            print(
                f"error: entry {i} ({code}) missing nameDe or nameEn",
                file=sys.stderr,
            )
            return 1

        name_key = name_de.casefold()

        if name_key in seen_names:
            print(
                f"error: duplicate nameDe '{name_de}' in custom entries",
                file=sys.stderr,
            )
            return 1

        if name_key in bls_names:
            print(
                f"error: nameDe '{name_de}' already exists in BLS (redundant custom entry)",
                file=sys.stderr,
            )
            return 1

        seen_codes.add(code)
        seen_names.add(name_key)
        items.append(
            {
                "blsCode": code,
                "nameDe": name_de,
                "nameEn": name_en,
                "isRaw": False,
                "blsGroup": "CUSTOM",
            }
        )

    items.sort(key=lambda it: it["nameDe"].casefold())

    OUT_PATH.parent.mkdir(exist_ok=True)
    OUT_PATH.write_text(json.dumps(items, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(f"validated  {len(items)} custom entries")
    print(f"wrote      {OUT_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
