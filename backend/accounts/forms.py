import copy

from allauth.account.forms import ChangePasswordForm as AllauthChangePasswordForm
from allauth.account.forms import ResetPasswordKeyForm as AllauthResetPasswordKeyForm
from allauth.account.forms import SignupForm as AllauthSignupForm
from django import forms
from django.conf import settings
from django.utils import translation
from django.utils.translation import get_language_info
from django.utils.translation import gettext_lazy as _

from accounts.models import MAX_SERVINGS, MIN_SERVINGS, Diet, TimeBudget, User
from accounts.services import PREFERENCE_FIELDS


def language_choices() -> list[tuple[str, str]]:
    """Language names in their own language, as in every language switch."""
    return [(code, get_language_info(code)["name_local"]) for code, _name in settings.LANGUAGES]


class DietSelect(forms.RadioSelect):
    """Diet as option cards with a short description (settings mockup)."""

    template_name = "accounts/widgets/diet_cards.html"
    descriptions = {
        Diet.OMNIVORE: _("Everything"),
        Diet.PESCETARIAN: _("Fish, no meat"),
        Diet.VEGETARIAN: _("No meat or fish"),
        Diet.VEGAN: _("Plant-based only"),
    }

    def create_option(self, *args, **kwargs):
        option = super().create_option(*args, **kwargs)
        option["description"] = self.descriptions.get(option["value"], "")
        return option


class SheetRadioSelect(forms.RadioSelect):
    """Choice list inside a bottom sheet on phones (mockup-mobile, section 8)."""

    template_name = "accounts/widgets/sheet_radios.html"


class ServingsStepper(forms.NumberInput):
    """Number field between minus and plus buttons (assets/js/app.js steps it)."""

    template_name = "accounts/widgets/stepper.html"


class PreferencesForm(forms.Form):
    """Every field is optional, so each control can save on its own.

    Initial values come from the user; only submitted fields are updated.
    """

    language = forms.ChoiceField(label=_("Language"), choices=settings.LANGUAGES, required=False)
    default_servings = forms.IntegerField(
        label=_("Default servings"),
        min_value=MIN_SERVINGS,
        max_value=MAX_SERVINGS,
        required=False,
        widget=ServingsStepper,
    )
    default_time_budget = forms.ChoiceField(
        label=_("Default time budget"), choices=TimeBudget.choices, required=False
    )
    diet = forms.ChoiceField(
        label=_("Diet"), choices=Diet.choices, required=False, widget=DietSelect
    )

    def __init__(self, user: User, *args, sheets: bool = False, **kwargs):
        initial = {name: getattr(user, name) for name in self.base_fields}
        super().__init__(*args, initial=initial, **kwargs)
        self.fields["language"].choices = language_choices()
        if sheets:
            for name in ("language", "default_time_budget", "diet"):
                self.fields[name].widget = SheetRadioSelect(choices=self.fields[name].choices)

    def display_value(self, name: str) -> str:
        """Label of the current choice, for the summary rows on phones."""
        return dict(self.fields[name].choices).get(self[name].value(), "")

    def submitted_preferences(self) -> dict:
        """Cleaned values of the fields present in the submitted data."""
        return {
            name: self.cleaned_data[name]
            for name in self.fields
            if name in self.data and self.cleaned_data.get(name) not in (None, "")
        }


class DeleteAccountForm(forms.Form):
    password = forms.CharField(
        label=_("Password to confirm"),
        widget=forms.PasswordInput(attrs={"autocomplete": "current-password"}),
        strip=False,
    )

    def __init__(self, user: User, *args, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)

    def clean_password(self):
        password = self.cleaned_data["password"]
        if not self.user.check_password(password):
            raise forms.ValidationError(_("The password is not correct."))
        return password


class ShortPasswordHintMixin:
    """Replace the validator list under a new password with the short mockup hint.

    Validation is unchanged; the validators still explain a rejected password.
    """

    new_password_field = "password1"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields[self.new_password_field].help_text = _("At least 10 characters.")


class SignupForm(ShortPasswordHintMixin, AllauthSignupForm):
    """Email and password, then the preferences, prefilled with the defaults.

    The language starts as the one the visitor sees. `AccountAdapter.save_user`
    stores the chosen preferences on the new user.
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name in PREFERENCE_FIELDS:
            field = copy.deepcopy(PreferencesForm.base_fields[name])
            field.required = True
            field.initial = User._meta.get_field(name).default
            if name in ("language", "diet"):
                field.widget = forms.Select()
                field.choices = language_choices() if name == "language" else Diet.choices
            self.fields[name] = field
        self.fields["language"].initial = translation.get_language()

    def account_fields(self):
        return [field for field in self.visible_fields() if field.name not in PREFERENCE_FIELDS]

    def preference_fields(self):
        return [self[name] for name in PREFERENCE_FIELDS]


class ChangePasswordForm(ShortPasswordHintMixin, AllauthChangePasswordForm):
    pass


class ResetPasswordKeyForm(ShortPasswordHintMixin, AllauthResetPasswordKeyForm):
    pass
