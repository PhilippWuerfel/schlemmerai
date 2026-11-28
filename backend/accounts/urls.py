from django.urls import path

from accounts import views

urlpatterns = [
    path("settings/", views.settings_view, name="settings"),
    path("settings/delete/", views.delete_account_view, name="delete_account"),
    path(
        "accounts/resend-verification/",
        views.resend_verification_view,
        name="resend_verification",
    ),
]
