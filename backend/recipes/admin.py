from django.contrib import admin

from recipes.models import Recipe, RecipeIngredient, RecipeStep


class RequiredInline(admin.TabularInline):
    """At least one row, also after deleting rows."""

    extra = 0
    min_num = 1

    def get_formset(self, request, obj=None, **kwargs):
        return super().get_formset(request, obj, validate_min=True, **kwargs)


class RecipeIngredientInline(RequiredInline):
    model = RecipeIngredient


class RecipeStepInline(RequiredInline):
    model = RecipeStep


@admin.register(Recipe)
class RecipeAdmin(admin.ModelAdmin):
    list_display = ("title", "user", "diet", "created_at")
    search_fields = ("title", "user__email")
    raw_id_fields = ("user",)
    list_select_related = ("user",)
    inlines = (RecipeIngredientInline, RecipeStepInline)
