import re

from django import forms
from django.contrib.auth.forms import AuthenticationForm, PasswordResetForm
from .models import TranslationSuggestion, User
from .models import TenantMembership
from .validators import validate_password_policy


class UserForm(forms.ModelForm):
    password = forms.CharField(label="Password", widget=forms.PasswordInput, required=False, validators=[validate_password_policy], help_text="At least 12 characters with uppercase, lowercase, number and special character; no spaces or control characters.")

    class Meta:
        model = User
        fields = ["username", "contact", "preferred_language", "groups", "is_active", "password"]
        widgets = {"groups": forms.CheckboxSelectMultiple}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._existing_password = self.instance.password if self.instance.pk else ""
        if not self.instance.pk:
            self.fields["password"].required = True
            self.fields["preferred_language"].initial = "en-us"

    def save(self, commit=True):
        user = super().save(commit=False)
        if self.cleaned_data.get("password"):
            user.set_password(self.cleaned_data["password"])
        elif self._existing_password:
            user.password = self._existing_password
        if commit:
            user.save()
            self.save_m2m()
        return user


class TenantAuthenticationForm(AuthenticationForm):
    tenant = forms.ModelChoiceField(queryset=TenantMembership.objects.none(), required=False, label="Tenant")

    def __init__(self, request=None, *args, **kwargs):
        super().__init__(request, *args, **kwargs)
        self.fields["tenant"].queryset = TenantMembership.objects.filter(active=True, location__is_tenant=True, location__address_type="business").select_related("location").order_by("location__name")

    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)
        tenant = self.cleaned_data.get("tenant")
        if tenant and not TenantMembership.objects.filter(user=user, location=tenant.location, active=True).exists():
            raise forms.ValidationError("You are not authorized for this tenant.")


class ContactPasswordResetForm(PasswordResetForm):
    def get_users(self, email):
        users = list(super().get_users(email))
        if users:
            yield from users
            return
        for user in User.objects.filter(is_active=True, contact__email_addresses__email__iexact=email).distinct().select_related("contact"):
            if user.contact and user.contact.email:
                user.email = user.contact.email
                yield user

class TranslationReviewForm(forms.ModelForm):
    class Meta:
        model = TranslationSuggestion
        fields = ["reviewed_text"]
        widgets = {"reviewed_text": forms.Textarea(attrs={"rows": 3})}


class TranslationSuggestionForm(forms.ModelForm):
    class Meta:
        model = TranslationSuggestion
        fields = ["source_text", "source_language", "target_language", "suggested_text", "context_key"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name in ("source_text", "source_language", "target_language", "context_key"):
            self.fields[name].widget.attrs["readonly"] = "readonly"
        self.fields["source_text"].widget = forms.Textarea(attrs={"rows": 3, "readonly": "readonly"})
        self.fields["suggested_text"].widget = forms.Textarea(attrs={"rows": 3})

    def clean(self):
        cleaned = super().clean()
        source = cleaned.get("source_text", "")
        target = cleaned.get("suggested_text", "")
        if "contact(s) missing phone or email" in source.lower() or "companies issues found" in source.lower():
            raise forms.ValidationError("Summary status messages cannot be translated as a single text.")
        source_variables = sorted(re.findall(r"%(?:\([^)]+\))?[#0+\- ]?(?:\d+|\*)?(?:\.\d+|\.\*)?[a-zA-Z]", source))
        target_variables = sorted(re.findall(r"%(?:\([^)]+\))?[#0+\- ]?(?:\d+|\*)?(?:\.\d+|\.\*)?[a-zA-Z]", target))
        if source_variables != target_variables:
            raise forms.ValidationError("Variables in the source text must be preserved exactly.")
        if cleaned.get("source_text") and cleaned.get("target_language"):
            duplicate = TranslationSuggestion.objects.filter(
                source_text=cleaned["source_text"],
                source_language=cleaned.get("source_language"),
                target_language=cleaned["target_language"],
                context_key=cleaned.get("context_key", ""),
                status__in=["pending", "approved"],
            ).exists()
            if duplicate:
                raise forms.ValidationError("An identical translation suggestion already exists.")
        return cleaned


class LanguagePreferenceForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ["preferred_language"]
