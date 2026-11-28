from django import forms

from pantry.catalog import normalize


class IngredientPickerForm(forms.Form):
    """Adds one name to a list: the clicked suggestion, else the typed text.

    The search field is the name itself, so Enter adds what was typed; each
    suggestion is a submit button named `suggestion` (pantry/_picker.html).
    """

    name = forms.CharField(max_length=200)
    suggestion = forms.CharField(required=False, max_length=200)

    def clean_name(self) -> str:
        return normalize(self.cleaned_data["name"])

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("suggestion"):
            cleaned["name"] = cleaned["suggestion"]
        return cleaned
