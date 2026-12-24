import pytest
from django.urls import reverse

from accounts.models import User
from recipes.tests.factories import make_recipe

pytestmark = pytest.mark.django_db


@pytest.mark.parametrize("rows", ["ingredients", "steps"])
def test_the_last_ingredient_or_step_cannot_be_deleted(client, rows):
    admin = User.objects.create_superuser("admin@example.org", "a-long-test-password")
    recipe = make_recipe(admin)
    client.force_login(admin)
    url = reverse("admin:recipes_recipe_change", args=[recipe.pk])
    page = client.get(url).context
    data = dict(page["adminform"].form.initial)
    for inline in page["inline_admin_formsets"]:
        formset = inline.formset
        data |= {f"{formset.prefix}-{k}": v for k, v in formset.management_form.initial.items()}
        for form in formset.initial_forms:
            data |= {form.add_prefix(name): form[name].value() or "" for name in form.fields}
            if formset.prefix == rows:
                data[form.add_prefix("DELETE")] = "on"

    response = client.post(url, data)

    assert response.status_code == 200
    errors = {
        inline.formset.prefix: inline.formset.non_form_errors().as_data()
        for inline in response.context["inline_admin_formsets"]
    }
    assert [prefix for prefix, found in errors.items() if found] == [rows]
    assert getattr(recipe, rows).count() == 2
