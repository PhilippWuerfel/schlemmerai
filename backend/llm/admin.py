from django.contrib import admin

from llm.models import LlmCall


@admin.register(LlmCall)
class LlmCallAdmin(admin.ModelAdmin):
    list_display = ["created_at", "user", "kind", "input_tokens", "output_tokens"]
    list_filter = ["kind"]
    search_fields = ["user__email"]
