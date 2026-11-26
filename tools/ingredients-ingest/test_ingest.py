import json
import tempfile
import unittest
from pathlib import Path

from ingest import derive_is_raw, is_cooked, merge_with_custom


class MergeWithCustomTests(unittest.TestCase):
    def test_rejects_custom_name_that_collides_with_regenerated_bls(self):
        with tempfile.TemporaryDirectory() as directory:
            out_dir = Path(directory)
            (out_dir / "ingredients-custom.json").write_text(
                json.dumps([{"blsCode": "CUSTOM-000001", "nameDe": "Hafer", "nameEn": "Oats"}]),
                encoding="utf-8",
            )

            with self.assertRaisesRegex(ValueError, "Hafer.*exists in BLS"):
                merge_with_custom(
                    [{"blsCode": "A000001", "nameDe": "HAFER", "nameEn": "Oats"}], out_dir
                )

            self.assertFalse((out_dir / "ingredients.json").exists())

    def test_merges_custom_entries_when_names_remain_distinct(self):
        with tempfile.TemporaryDirectory() as directory:
            out_dir = Path(directory)
            (out_dir / "ingredients-custom.json").write_text(
                json.dumps([{"blsCode": "CUSTOM-000001", "nameDe": "Spaghetti", "nameEn": "Spaghetti"}]),
                encoding="utf-8",
            )

            merged, custom_count = merge_with_custom(
                [{"blsCode": "A000001", "nameDe": "Teigwaren", "nameEn": "Pasta"}], out_dir
            )

            self.assertEqual(custom_count, 1)
            self.assertEqual([item["nameDe"] for item in merged], ["Spaghetti", "Teigwaren"])


class FilterRuleTests(unittest.TestCase):
    def test_smoked_food_is_kept_but_not_raw(self):
        name = "Lachs geräuchert (Räucherlachs)"
        self.assertFalse(is_cooked(name))
        self.assertFalse(derive_is_raw(name, "Salmon smoked"))

    def test_smoked_then_cooked_food_is_dropped(self):
        self.assertTrue(is_cooked("Kasseler, Rohpökelware, geräuchert, gebraten ohne Fett (Pfanne)"))

    def test_gently_cooked_food_is_dropped(self):
        self.assertTrue(is_cooked("Tofu gargezogen"))

    def test_raw_cured_smoked_meat_is_not_raw(self):
        self.assertFalse(
            derive_is_raw("Schwein Bauchspeck, Rohpökelware, geräuchert", "Pork belly, raw cured, smoked")
        )
