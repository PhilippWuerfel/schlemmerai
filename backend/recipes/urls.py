from django.urls import path

from recipes import views

urlpatterns = [
    path("recipes/", views.recipes_view, name="recipes"),
]
