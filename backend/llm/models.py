import uuid

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _


class LlmCall(models.Model):
    """One request to an LLM provider, counted against the daily limit.

    Recorded before the request, so failed or empty answers count too.
    """

    class Kind(models.TextChoices):
        GENERATION = "generation", _("Recipe generation")
        CHAT = "chat", _("Recipe chat")

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    kind = models.CharField(_("kind"), max_length=16, choices=Kind.choices)
    created_at = models.DateTimeField(_("created at"), auto_now_add=True, db_index=True)
    input_tokens = models.PositiveIntegerField(_("input tokens"), null=True)
    output_tokens = models.PositiveIntegerField(_("output tokens"), null=True)

    class Meta:
        verbose_name = _("LLM call")
        verbose_name_plural = _("LLM calls")
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.kind} {self.created_at:%Y-%m-%d %H:%M}"
