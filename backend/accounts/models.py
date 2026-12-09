import uuid

from django.conf import settings
from django.contrib.auth.base_user import AbstractBaseUser
from django.contrib.auth.models import PermissionsMixin
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models.functions import Lower
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from accounts.managers import UserManager

MIN_SERVINGS = 1
MAX_SERVINGS = 12


class Diet(models.TextChoices):
    OMNIVORE = "omnivore", _("Omnivore")
    PESCETARIAN = "pescetarian", _("Pescetarian")
    VEGETARIAN = "vegetarian", _("Vegetarian")
    VEGAN = "vegan", _("Vegan")


class TimeBudget(models.TextChoices):
    ANY = "any", _("Any")
    MIN_15 = "15", _("15 min")
    MIN_30 = "30", _("30 min")
    MIN_45 = "45", _("45 min")
    MIN_60 = "60", _("60 min")


class User(AbstractBaseUser, PermissionsMixin):
    """Email is the login identifier, unique regardless of case; no username.

    The cooking preferences live on the user; they preset the cooking options.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email = models.EmailField(_("email address"), unique=True)
    is_staff = models.BooleanField(_("staff status"), default=False)
    is_active = models.BooleanField(_("active"), default=True)
    date_joined = models.DateTimeField(_("date joined"), default=timezone.now)

    language = models.CharField(
        _("language"), max_length=8, choices=settings.LANGUAGES, default="en"
    )
    default_servings = models.PositiveSmallIntegerField(
        _("default servings"),
        default=2,
        validators=[MinValueValidator(MIN_SERVINGS), MaxValueValidator(MAX_SERVINGS)],
    )
    default_time_budget = models.CharField(
        _("default time budget"),
        max_length=8,
        choices=TimeBudget.choices,
        default=TimeBudget.MIN_30,
    )
    diet = models.CharField(_("diet"), max_length=16, choices=Diet.choices, default=Diet.OMNIVORE)

    objects = UserManager()

    USERNAME_FIELD = "email"
    EMAIL_FIELD = "email"
    REQUIRED_FIELDS: list[str] = []

    class Meta:
        verbose_name = _("user")
        verbose_name_plural = _("users")
        constraints = [
            models.UniqueConstraint(Lower("email"), name="accounts_user_email_ci_unique"),
        ]

    def __str__(self) -> str:
        return self.email
