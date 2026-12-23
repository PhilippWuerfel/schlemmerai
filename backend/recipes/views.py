from django.http import HttpRequest, HttpResponse
from django.shortcuts import render
from django.views.decorators.http import require_GET

from recipes import services


@require_GET
def recipes_view(request: HttpRequest) -> HttpResponse:
    context = {"nav": "recipes", "recipes": list(services.list_recipes(request.user))}
    return render(request, "recipes/recipes.html", context)
