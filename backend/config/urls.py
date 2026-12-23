from django.contrib import admin
from django.urls import include, path

from config import views

urlpatterns = [
    path("", views.home, name="home"),
    path("", include("accounts.urls")),
    path("", include("pantry.urls")),
    path("", include("recipes.urls")),
    path("accounts/", include("allauth.urls")),
    path("about/", views.legal_page, {"page": "about"}, name="about"),
    path("imprint/", views.legal_page, {"page": "imprint"}, name="imprint"),
    path("privacy/", views.legal_page, {"page": "privacy"}, name="privacy"),
    path("admin/", admin.site.urls),
]
