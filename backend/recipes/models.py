import uuid

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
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
