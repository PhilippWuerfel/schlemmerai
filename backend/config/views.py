from django.contrib.auth.decorators import login_not_required
from django.http import HttpRequest, HttpResponse
from django.shortcuts import render
from django.utils.translation import get_language

from accounts.services import has_verified_email


def home(request: HttpRequest) -> HttpResponse:
    # Placeholder for the Kochen screen until the cooking app arrives (MVP plan).
    context = {"nav": "cook", "email_verified": has_verified_email(request.user)}
    return render(request, "home.html", context)


@login_not_required
def legal_page(request: HttpRequest, page: str) -> HttpResponse:
    """About, imprint, and privacy; one template per language (long legal prose)."""
    language = "de" if (get_language() or "").startswith("de") else "en"
    layout = "base.html" if request.user.is_authenticated else "base_bare.html"
    return render(request, f"legal/{language}/{page}.html", {"page": page, "layout": layout})
