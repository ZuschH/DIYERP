from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import AuditLog, TranslationSuggestion, User


@admin.register(User)
class ERPUserAdmin(UserAdmin):
    pass


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ("created_at", "actor", "action", "model_name", "summary")
    list_filter = ("action", "model_name")
    search_fields = ("summary", "object_id")
    readonly_fields = ["actor", "action", "model_name", "object_id", "summary", "created_at"]


@admin.register(TranslationSuggestion)
class TranslationSuggestionAdmin(admin.ModelAdmin):
    list_display = ("target_language", "context_key", "status", "submitted_by", "reviewed_by", "created_at")
    list_filter = ("status", "target_language", "source_language")
    search_fields = ("source_text", "suggested_text", "reviewed_text", "context_key")

