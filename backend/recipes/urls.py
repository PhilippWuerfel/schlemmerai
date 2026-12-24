from django.urls import path

from recipes import views

urlpatterns = [
    path("recipes/", views.recipes_view, name="recipes"),
    path("recipes/<uuid:recipe_id>/", views.recipe_view, name="recipe"),
]
