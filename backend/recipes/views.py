from uuid import UUID

from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import render
from django.views.decorators.http import require_GET

from recipes import services


@require_GET
def recipes_view(request: HttpRequest) -> HttpResponse:
    context = {"nav": "recipes", "recipes": list(services.list_recipes(request.user))}
    return render(request, "recipes/recipes.html", context)


@require_GET
def recipe_view(request: HttpRequest, recipe_id: UUID) -> HttpResponse:
    recipe = services.get_recipe(request.user, recipe_id)
    if recipe is None:
        raise Http404
    return render(request, "recipes/recipe.html", {"nav": "recipes", "recipe": recipe})
