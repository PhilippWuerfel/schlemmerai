from allauth.account.adapter import DefaultAccountAdapter

from accounts.services import PREFERENCE_FIELDS
from pantry.services import seed_starter_pantry

# Status messages the page itself already makes obvious.
SILENT_MESSAGES = {
    "account/messages/logged_in.txt",
    "account/messages/logged_out.txt",
}


class AccountAdapter(DefaultAccountAdapter):
    def add_message(self, request, level, message_template=None, *args, **kwargs):
        if message_template in SILENT_MESSAGES:
            return
        super().add_message(request, level, message_template, *args, **kwargs)

    def save_user(self, request, user, form, commit=True):
        # Preferences chosen in the signup form (accounts.forms.SignupForm).
        for name in PREFERENCE_FIELDS:
            if form.cleaned_data.get(name) not in (None, ""):
                setattr(user, name, form.cleaned_data[name])
        user = super().save_user(request, user, form, commit=commit)
        if commit:
            seed_starter_pantry(user)
        return user
