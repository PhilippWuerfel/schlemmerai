from django.contrib import admin

from recipes.models import Recipe


@admin.register(Recipe)
class RecipeAdmin(admin.ModelAdmin):
    list_display = ("title", "user", "diet", "created_at")
    search_fields = ("title", "user__email")
    raw_id_fields = ("user",)
    list_select_related = ("user",)
