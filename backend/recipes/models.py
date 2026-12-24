import uuid
from decimal import Decimal

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils.formats import number_format
from django.utils.translation import gettext_lazy as _

from accounts.models import MAX_SERVINGS, MIN_SERVINGS, Diet


class Recipe(models.Model):
    """A recipe saved by a user."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    title = models.CharField(_("title"), max_length=200)
    minutes = models.PositiveSmallIntegerField(_("minutes"), validators=[MinValueValidator(1)])
    servings = models.PositiveSmallIntegerField(
        _("servings"),
        validators=[MinValueValidator(MIN_SERVINGS), MaxValueValidator(MAX_SERVINGS)],
    )
    # The strictest diet the recipe fits, not the owner's preference.
    diet = models.CharField(_("diet"), max_length=16, choices=Diet.choices)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _("recipe")
        verbose_name_plural = _("recipes")
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return self.title

    @property
    def diet_label(self) -> str:
        """The diet shown with the recipe; omnivore is stored but not shown."""
        return "" if self.diet == Diet.OMNIVORE else self.get_diet_display()


class RecipeIngredient(models.Model):
    """An ingredient of one recipe, in the order the recipe lists it."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    recipe = models.ForeignKey(Recipe, on_delete=models.CASCADE, related_name="ingredients")
    position = models.PositiveSmallIntegerField(_("position"))
    name = models.CharField(_("name"), max_length=200)
    # Empty for ingredients to taste, such as salt.
    amount = models.DecimalField(
        _("amount"),
        max_digits=7,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(Decimal("0.01"))],
    )
    # Free text in the recipe's language; units are not converted.
    unit = models.CharField(_("unit"), max_length=30, blank=True)

    class Meta:
        verbose_name = _("ingredient")
        verbose_name_plural = _("ingredients")
        ordering = ["position"]
        constraints = [
            models.UniqueConstraint(
                fields=["recipe", "position"], name="recipes_ingredient_position_unique"
            ),
            models.CheckConstraint(
                condition=models.Q(unit="") | models.Q(amount__isnull=False),
                name="recipes_ingredient_unit_needs_amount",
                violation_error_message=_("A unit needs an amount."),
            ),
        ]

    def __str__(self) -> str:
        return self.name

    @property
    def amount_label(self) -> str:
        """The amount in the active language's notation, without trailing zeros."""
        return "" if self.amount is None else number_format(self.amount.normalize())


class RecipeStep(models.Model):
    """A preparation step of one recipe."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    recipe = models.ForeignKey(Recipe, on_delete=models.CASCADE, related_name="steps")
    position = models.PositiveSmallIntegerField(_("position"))
    text = models.CharField(_("text"), max_length=1000)

    class Meta:
        verbose_name = _("step")
        verbose_name_plural = _("steps")
        ordering = ["position"]
        constraints = [
            models.UniqueConstraint(
                fields=["recipe", "position"], name="recipes_step_position_unique"
            ),
        ]

    def __str__(self) -> str:
        return self.text
