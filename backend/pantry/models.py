import uuid

from django.conf import settings
from django.contrib.postgres.indexes import GinIndex
from django.db import models
from django.db.models.functions import Lower
from django.utils.translation import gettext_lazy as _

# Food groups of the suggestion data: the BLS code's leading letter, plus the
# hand-curated entries. Labels follow what each group actually contains.
INGREDIENT_GROUPS = {
    "B": _("Bread"),
    "C": _("Cereals and grains"),
    "D": _("Cakes and pastries"),
    "E": _("Eggs and pasta"),
    "F": _("Fruit"),
    "G": _("Vegetables"),
    "H": _("Nuts, seeds, and legumes"),
    "K": _("Potatoes and mushrooms"),
    "M": _("Dairy"),
    "N": _("Drinks"),
    "P": _("Alcoholic drinks"),
    "Q": _("Fats and oils"),
    "R": _("Spices and condiments"),
    "S": _("Sweets and sugar"),
    "T": _("Fish and seafood"),
    "U": _("Meat"),
    "V": _("Poultry, game, and offal"),
    "W": _("Sausages and cold cuts"),
    "X": _("Soups and sauces"),
    "Y": _("Prepared foods"),
    "CUSTOM": "",
}


def name_field(language: str | None) -> str:
    """The Ingredient field holding names in the given UI language."""
    return "name_en" if (language or "").startswith("en") else "name_de"


class Ingredient(models.Model):
    """A suggestion for the ingredient picker (pantry/data/ingredients.json).

    Filled by data migrations; nothing refers to these rows.
    """

    bls_code = models.CharField(_("BLS code"), max_length=16, unique=True)
    name_de = models.CharField(_("German name"), max_length=200)
    name_en = models.CharField(_("English name"), max_length=200)
    is_raw = models.BooleanField(_("raw"), default=False)
    group = models.CharField(_("group"), max_length=8)

    class Meta:
        verbose_name = _("ingredient")
        verbose_name_plural = _("ingredients")
        indexes = [
            GinIndex(
                fields=["name_de"], name="pantry_ingr_name_de_trgm", opclasses=["gin_trgm_ops"]
            ),
            GinIndex(
                fields=["name_en"], name="pantry_ingr_name_en_trgm", opclasses=["gin_trgm_ops"]
            ),
        ]

    def __str__(self) -> str:
        return self.name_de

    @property
    def group_label(self) -> str:
        return INGREDIENT_GROUPS.get(self.group, "")


class UserIngredient(models.Model):
    """An ingredient name in one of a user's lists; one row per name, ignoring case.

    Names are free text as entered or picked from the suggestions; they are
    not translated.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    name = models.CharField(_("name"), max_length=200)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        abstract = True
        ordering = ["created_at"]
        constraints = [
            models.UniqueConstraint("user", Lower("name"), name="%(app_label)s_%(class)s_unique"),
        ]

    def __str__(self) -> str:
        return self.name


class PantryItem(UserIngredient):
    """An ingredient the user has at home (names only, no quantities)."""

    class Meta(UserIngredient.Meta):
        verbose_name = _("pantry item")
        verbose_name_plural = _("pantry items")


class ExcludedIngredient(UserIngredient):
    """An ingredient the user never wants in suggestions (a cooking preference)."""

    class Meta(UserIngredient.Meta):
        verbose_name = _("excluded ingredient")
        verbose_name_plural = _("excluded ingredients")
