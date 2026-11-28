from allauth.account.internal.flows.email_verification import (
    send_verification_email_to_address,
)
from allauth.account.models import EmailAddress
from django.contrib import messages
from django.contrib.auth import logout
from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.utils.translation import gettext as _
from django.views.decorators.http import require_http_methods, require_POST

from accounts import services
from accounts.forms import DeleteAccountForm, PreferencesForm
from pantry.views import picker_context


def _settings_context(request: HttpRequest, **overrides) -> dict:
    user = request.user
    sheet_form = PreferencesForm(user, sheets=True, auto_id="sheet_%s")
    context = {
        "nav": "settings",
        "form": PreferencesForm(user),
        "sheet_form": sheet_form,
        "summary": {
            name: sheet_form.display_value(name)
            for name in ("language", "default_time_budget", "diet")
        },
        "delete_form": DeleteAccountForm(user),
        "email_verified": services.has_verified_email(user),
        "exclusions": picker_context(request, "excluded", compact=True),
    }
    context.update(overrides)
    return context


@require_http_methods(["GET", "POST"])
def settings_view(request: HttpRequest) -> HttpResponse:
    if request.method == "GET":
        return render(request, "accounts/settings.html", _settings_context(request))

    form = PreferencesForm(request.user, request.POST)
    if form.is_valid():
        changed = form.submitted_preferences()
        language_before = request.user.language
        services.update_preferences(request.user, **changed)
        if request.user.language != language_before:
            # The whole page, including the navigation, changes language.
            if request.htmx:
                response = HttpResponse(status=204)
                response["HX-Refresh"] = "true"
                return response
            return redirect("settings")
        if not request.htmx:
            return redirect("settings")
        context = _settings_context(request)
    else:
        context = _settings_context(request, form=form)
    return render(request, "accounts/settings.html#preferences", context)


@require_POST
def delete_account_view(request: HttpRequest) -> HttpResponse:
    form = DeleteAccountForm(request.user, request.POST)
    if not form.is_valid():
        context = _settings_context(request, delete_form=form, open_dialog="delete-account")
        return render(request, "accounts/settings.html", context, status=400)
    user = request.user
    logout(request)
    services.delete_account(user)
    messages.success(request, _("Your account and all of its data have been deleted."))
    return redirect("account_login")


@require_POST
def resend_verification_view(request: HttpRequest) -> HttpResponse:
    address = (
        EmailAddress.objects.filter(user=request.user, verified=False).order_by("-primary").first()
    )
    # allauth's own resend flow, so its per-address rate limit applies; when
    # limited it skips silently because earlier links stay valid.
    if address is not None and send_verification_email_to_address(request, address):
        messages.info(
            request,
            _("We sent a new confirmation link to %(email)s.") % {"email": address.email},
        )
    next_url = request.POST.get("next", "")
    if not url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
        next_url = "home"
    return redirect(next_url)
