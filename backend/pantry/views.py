"""Pantry page, excluded-ingredients screen, and their shared ingredient picker.

Both lists use the same views, parameterized by `kind` in the URL patterns.
"""

import uuid
from dataclasses import dataclass

from django.http import HttpRequest, HttpResponse
from django.shortcuts import render
from django.urls import reverse
from django.utils.functional import Promise
from django.utils.translation import get_language
from django.utils.translation import gettext_lazy as _
from django.views.decorators.http import require_GET, require_POST

from pantry import catalog, services
from pantry.forms import IngredientPickerForm
from pantry.models import ExcludedIngredient, PantryItem


@dataclass(frozen=True)
class Picker:
    model: services.IngredientList
    placeholder: Promise
    empty_text: Promise
    duplicate_text: Promise
    icon: str


PICKERS = {
    "pantry": Picker(
        model=PantryItem,
        placeholder=_("Add ingredient…"),
        empty_text=_("Your pantry is empty. Add what you have at home."),
        duplicate_text=_("“%(name)s” is already in your pantry."),
        icon="search",
    ),
    "excluded": Picker(
        model=ExcludedIngredient,
        placeholder=_("Exclude ingredient…"),
        empty_text=_("No excluded ingredients."),
        duplicate_text=_("“%(name)s” is already excluded."),
        icon="plus",
    ),
}


def picker_context(request: HttpRequest, kind: str, *, compact: bool = False) -> dict:
    """Template context for pantry/_picker.html.

    `compact` is the small inline variant (settings card); otherwise the field
    is pinned above the tab bar on phones.
    """
    picker = PICKERS[kind]
    items = list(services.list_items(picker.model, request.user))
    results_id = f"{kind}-results"
    return {
        "kind": kind,
        "items": items,
        "count": len(items),
        "empty_text": picker.empty_text,
        "compact": compact,
        "add_url": reverse(f"{kind}_add"),
        "remove_url": f"{kind}_remove",
        "results_id": results_id,
        "form": IngredientPickerForm(
            search_url=reverse(f"{kind}_search"),
            results_id=results_id,
            placeholder=picker.placeholder,
            icon=picker.icon,
            compact=compact,
        ),
    }


@require_GET
def pantry_view(request: HttpRequest) -> HttpResponse:
    context = {"nav": "pantry", "picker": picker_context(request, "pantry")}
    return render(request, "pantry/pantry.html", context)


@require_GET
def excluded_view(request: HttpRequest) -> HttpResponse:
    context = {"nav": "settings", "picker": picker_context(request, "excluded")}
    return render(request, "pantry/excluded.html", context)


@require_GET
def search_view(request: HttpRequest, kind: str) -> HttpResponse:
    picker = PICKERS[kind]
    query = catalog.normalize(request.GET.get("name", ""))
    exclude = services.item_names(picker.model, request.user)
    duplicate = picker.duplicate_text % {"name": query} if query.lower() in exclude else None
    context = {
        "query": query,
        "duplicate": duplicate,
        "results": catalog.search(query, get_language(), exclude),
    }
    return render(request, "pantry/_picker.html#results", context)


def _respond(request: HttpRequest, kind: str) -> HttpResponse:
    """The refreshed list and count (htmx swaps them in)."""
    context = {"picker": picker_context(request, kind)}
    return render(request, "pantry/_picker.html#update", context)


@require_POST
def add_view(request: HttpRequest, kind: str) -> HttpResponse:
    form = IngredientPickerForm(request.POST)
    if form.is_valid() and not services.add_item(
        PICKERS[kind].model, request.user, form.cleaned_data["name"]
    ):
        return HttpResponse(status=204)  # already in the list: htmx leaves the page as it is
    return _respond(request, kind)


@require_POST
def remove_view(request: HttpRequest, kind: str, item_id: uuid.UUID) -> HttpResponse:
    services.remove_item(PICKERS[kind].model, request.user, item_id)
    return _respond(request, kind)
