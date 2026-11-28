from django.contrib import admin

from pantry.models import ExcludedIngredient, PantryItem


class UserIngredientAdmin(admin.ModelAdmin):
    list_display = ("name", "user", "created_at")
    search_fields = ("name", "user__email")
    raw_id_fields = ("user",)
    list_select_related = ("user",)


admin.site.register(PantryItem, UserIngredientAdmin)
admin.site.register(ExcludedIngredient, UserIngredientAdmin)
