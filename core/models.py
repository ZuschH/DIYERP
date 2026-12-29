from django.contrib.auth.models import AbstractUser
from django.conf import settings
from django.db import models
from .languages import SUPPORTED_LANGUAGES


class User(AbstractUser):
    """ERP user base with an optional identity in the Contacts module."""

    preferred_language = models.CharField("Preferred language", max_length=20, choices=SUPPORTED_LANGUAGES, default="en-us")
    contact = models.ForeignKey("parties.Contact", on_delete=models.SET_NULL, null=True, blank=True, related_name="user_accounts")


class TenantMembership(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="tenant_memberships")
    location = models.ForeignKey("parties.Location", on_delete=models.CASCADE, related_name="tenant_memberships")
    active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["user", "location"], name="unique_user_tenant_membership")]
        ordering = ["location__name"]

    def __str__(self):
        return str(self.location)


class SystemConfiguration(models.Model):
    CATEGORY_CHOICES = [("database", "Database"), ("smtp", "SMTP"), ("storage", "File storage")]
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES)
    key = models.CharField(max_length=100, unique=True)
    value = models.TextField(blank=True)
    is_secret = models.BooleanField(default=False)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["category", "key"]

    def __str__(self):
        return self.key


class AuditLog(models.Model):
    ACTIONS = [("create", "Created"), ("update", "Updated"), ("delete", "Deleted")]
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    action = models.CharField(max_length=20, choices=ACTIONS)
    model_name = models.CharField(max_length=100)
    object_id = models.CharField(max_length=100, blank=True)
    summary = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]


class TranslationSuggestion(models.Model):
    STATUS = [("pending", "Pending"), ("approved", "Approved"), ("rejected", "Rejected")]
    source_text = models.TextField("Source text")
    source_language = models.CharField("Source language", max_length=20, default="en-us")
    target_language = models.CharField("Target language", max_length=20)
    suggested_text = models.TextField("Suggested translation")
    reviewed_text = models.TextField("Reviewed translation", blank=True)
    context_key = models.CharField("Context key", max_length=200, blank=True)
    status = models.CharField("Status", max_length=20, choices=STATUS, default="pending")
    submitted_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="translation_submissions")
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="translation_reviews")
    created_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]


