from django import forms

from pantry.catalog import normalize


class IngredientSearchInput(forms.TextInput):
    """Search field inside a daisyUI input with a leading icon (pantry mockups)."""

    input_type = "search"
    template_name = "pantry/widgets/search_input.html"

    def __init__(self, *args, icon: str = "plus", compact: bool = False, **kwargs):
        super().__init__(*args, **kwargs)
        self.icon = icon
        self.compact = compact

    def get_context(self, name, value, attrs):
        context = super().get_context(name, value, attrs)
        context["widget"].update(icon=self.icon, compact=self.compact)
        return context


class IngredientPickerForm(forms.Form):
    """Adds one name to a list: the clicked suggestion, else the typed text.

    The search field is the name itself, so Enter adds what was typed; each
    suggestion is a submit button named `suggestion`.
    """

    name = forms.CharField(max_length=200, widget=IngredientSearchInput)
    suggestion = forms.CharField(required=False, max_length=200)

    def __init__(
        self,
        *args,
        search_url: str = "",
        results_id: str = "",
        placeholder: str = "",
        icon: str = "plus",
        compact: bool = False,
        **kwargs,
    ):
        super().__init__(*args, **kwargs)
        self.fields["name"].widget = IngredientSearchInput(
            icon=icon,
            compact=compact,
            attrs={
                "placeholder": placeholder,
                "aria-label": placeholder,
                "autocomplete": "off",
                "aria-controls": results_id,
                "hx-get": search_url,
                "hx-trigger": "input changed delay:200ms",
                "hx-target": f"#{results_id}",
                "hx-swap": "innerHTML",
            },
        )

    def clean_name(self) -> str:
        return normalize(self.cleaned_data["name"])

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("suggestion"):
            cleaned["name"] = cleaned["suggestion"]
        return cleaned
