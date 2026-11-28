"""Starter ingredients added to every new pantry once, at registration.

They are ordinary pantry items afterwards: they count toward the total, can be
removed, and stay absent until the user adds them again.
"""

from django.utils.translation import gettext_lazy as _

STARTERS = (_("Salt"), _("Sugar"), _("Water"), _("Vegetable oil"))
