from django.forms.renderers import TemplatesSetting


class FormRenderer(TemplatesSetting):
    """Project-wide renderer: every field renders through the daisyUI field group."""

    field_template_name = "ui/forms/field.html"
