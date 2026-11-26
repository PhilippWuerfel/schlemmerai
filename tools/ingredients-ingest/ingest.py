#!/usr/bin/env python3
"""Ingredient reference data ETL — BLS 4.0 + custom entries → merged seed JSON.

NON-RUNTIME ETL. Run once (or whenever a new BLS release lands). The app never
imports this; it only reads the committed JSON this produces.

Input  : BLS_4_0_Daten_2025_DE.xlsx (7,140 foods x 418 columns).
           col A = BLS Code, col B = German name, col C = English name.
         out/ingredients-custom.json (optional — manually curated custom entries).
Output : out/ingredients.json — rule-filtered BLS pool merged with the custom
         entries (the file the app loads).

Rule filter (deterministic, reproducible):
  - drop BLS groups X and Y (prepared dishes) except a short allowlist
  - drop dish-like entries (" mit ", " with ")
  - drop cooked-marked entries (", gebraten" / ", gekocht" / ... preparation verbs)
The survivors are simple base ingredients suitable for an autocomplete pool.

isRaw is the raw-first ranking signal: True when the name is explicitly raw
(", roh" / "raw") OR carries no preparation qualifier at all; False when a
non-cooked prep qualifier remains (dried, frozen, pickled, smoked, ...).
Smoked foods (Räucherlachs, Speck, Schinken) are kept: they are bought ready to
eat, and smoked-then-cooked entries still carry a cooked participle.

Custom entries live in out/ingredients-custom.json (produced by custom_ingest.py).
They use the CUSTOM-NNNNNN code namespace and blsGroup "CUSTOM". This script
merges them into the final out/ingredients.json alongside the BLS pool.

  BLS 4.0 data: (c) Max Rubner-Institut, CC BY 4.0.

Usage:
  uv run ingest.py /path/to/BLS_4_0_Daten_2025_DE.xlsx
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import openpyxl

# BLS groups X (soups, sauces, dressings, side dishes) and Y (prepared dishes,
# desserts) hold recipes, not pantry items. Drop them except for the few entries
# people keep in stock; stock cubes, mustard, ketchup and mayonnaise sit in R/Q.
DISH_GROUPS = {"X", "Y"}
DISH_GROUP_KEEP = {
    "X372012",  # Pesto verde
    "X3A7010",  # Pesto rosso
    "X416243",  # Gemüsebrühe
    "X411243",  # Hühnerbrühe
    "Y183013",  # Fleischbrühe (Rind)
    "Y843143",  # Apfelmus
    "X9A6030",  # Hefeteig für Pizza/Pizzateig, roh
}

# Composite / served-with markers → not a single base ingredient. NB: we do NOT
# treat "/" as dish-like — BLS uses it to list regional synonyms of one base food
# ("Rote Rübe/Rote Bete, roh"), so dropping on "/" loses real staples.
DISH_DE = re.compile(r"\bmit\b", re.IGNORECASE)
DISH_EN = re.compile(r"\bwith\b", re.IGNORECASE)

# Cooked-preparation participles. Matched as whole words ANYWHERE (not only after
# a comma), so both "…, gekocht" and "Rote-Bete-Gemüse gedünstet" are dropped.
COOKED = re.compile(
    r"\b("
    r"gebraten|gekocht|gebacken|gedünstet|gegart|gegrillt|frittiert|"
    r"gedämpft|gargezogen|blanchiert|paniert|geschmort|pochiert|gratiniert|"
    r"überbacken|zubereitet"
    r")\b",
    re.IGNORECASE,
)

# Non-cooked preparation / preservation markers. Kept in the pool, but mark the
# item not-raw. "Konserve" (canned) appears as a trailing ", Konserve" token.
OTHER_PREP = re.compile(
    r",\s*("
    r"getrocknet|gefriergetrocknet|tiefgefroren|gefroren|eingelegt|"
    r"konserviert|konserve|gesalzen|gezuckert|geröstet|kandiert"
    r")",
    re.IGNORECASE,
)

# Smoked is a non-cooked prep marker too, but BLS writes it with or without a
# comma ("Lachs geräuchert (Räucherlachs)"), so match it as a whole word.
SMOKED = re.compile(r"\bgeräuchert\b", re.IGNORECASE)

RAW_DE = re.compile(r",\s*roh\b", re.IGNORECASE)
RAW_EN = re.compile(r"\braw\b", re.IGNORECASE)


def is_dish_like(name_de: str, name_en: str) -> bool:
    return bool(DISH_DE.search(name_de) or DISH_EN.search(name_en))


def is_cooked(name_de: str) -> bool:
    return bool(COOKED.search(name_de))


def derive_is_raw(name_de: str, name_en: str) -> bool:
    # Checked first: raw-cured smoked meat is "raw cured, smoked" in English.
    if SMOKED.search(name_de):
        return False
    if RAW_DE.search(name_de) or RAW_EN.search(name_en):
        return True
    # Survivors are already not cooked; only a residual non-cooked prep marker
    # (dried/frozen/pickled/...) keeps an item from counting as raw.
    return not OTHER_PREP.search(name_de)


def bls_group(code: str) -> str | None:
    code = (code or "").strip()
    return code[0] if code and code[0].isalpha() else None


def merge_with_custom(bls_items: list[dict], out_dir: Path) -> tuple[list[dict], int]:
    custom_path = out_dir / "ingredients-custom.json"
    custom_items: list[dict] = []
    if custom_path.is_file():
        custom_items = json.loads(custom_path.read_text(encoding="utf-8"))

    # A BLS refresh can introduce a name that was valid when the custom artifact was
    # generated. Recheck against this run's source before producing an invalid seed.
    bls_names = {item["nameDe"].casefold() for item in bls_items}
    for item in custom_items:
        if item["nameDe"].casefold() in bls_names:
            raise ValueError(
                f"custom nameDe '{item['nameDe']}' now exists in BLS; "
                "remove it from the custom entries and rerun custom_ingest.py"
            )

    merged = bls_items + custom_items
    merged.sort(key=lambda it: it["nameDe"].casefold())

    merged_path = out_dir / "ingredients.json"
    merged_path.write_text(json.dumps(merged, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    return merged, len(custom_items)


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        print("error: expected exactly one argument (path to the BLS xlsx)", file=sys.stderr)
        return 2

    xlsx_path = Path(sys.argv[1])
    if not xlsx_path.is_file():
        print(f"error: no such file: {xlsx_path}", file=sys.stderr)
        return 2

    wb = openpyxl.load_workbook(xlsx_path, read_only=True, data_only=True)
    ws = wb[wb.sheetnames[0]]

    seen: set[str] = set()
    items: list[dict] = []
    total = dropped_group = dropped_dish = dropped_cooked = 0

    rows = ws.iter_rows(min_row=2, values_only=True)  # row 1 is the header
    for row in rows:
        code = (str(row[0]).strip() if row[0] is not None else "")
        name_de = (str(row[1]).strip() if row[1] is not None else "")
        name_en = (str(row[2]).strip() if row[2] is not None else "")
        if not code or not name_de:
            continue
        total += 1

        if bls_group(code) in DISH_GROUPS and code not in DISH_GROUP_KEEP:
            dropped_group += 1
            continue
        if is_dish_like(name_de, name_en):
            dropped_dish += 1
            continue
        if is_cooked(name_de):
            dropped_cooked += 1
            continue
        if code in seen:
            continue
        seen.add(code)

        items.append(
            {
                "blsCode": code,
                "nameDe": name_de,
                "nameEn": name_en,
                "isRaw": derive_is_raw(name_de, name_en),
                "blsGroup": bls_group(code),
            }
        )

    wb.close()
    items.sort(key=lambda it: it["nameDe"].casefold())

    out_dir = Path(__file__).resolve().parent / "out"
    out_dir.mkdir(exist_ok=True)

    try:
        merged, custom_count = merge_with_custom(items, out_dir)
    except ValueError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1

    print(f"read       {total} data rows")
    print(f"dropped    {dropped_group} dish group, {dropped_dish} dish-like, {dropped_cooked} cooked-marked")
    print(f"bls        {len(items)} ingredients ({sum(i['isRaw'] for i in items)} raw)")
    print(f"custom     {custom_count} ingredients")
    print(f"merged     {len(merged)} total → {out_dir / 'ingredients.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
