from django.urls import path

from pantry import views

urlpatterns = [
    path("pantry/", views.pantry_view, name="pantry"),
    path("settings/excluded/", views.excluded_view, name="excluded"),
]

for kind, prefix in (("pantry", "pantry/"), ("excluded", "settings/excluded/")):
    urlpatterns += [
        path(f"{prefix}search/", views.search_view, {"kind": kind}, name=f"{kind}_search"),
        path(f"{prefix}add/", views.add_view, {"kind": kind}, name=f"{kind}_add"),
        path(
            f"{prefix}<uuid:item_id>/remove/",
            views.remove_view,
            {"kind": kind},
            name=f"{kind}_remove",
        ),
    ]
