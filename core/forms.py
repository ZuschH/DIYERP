from django import forms
from .models import TranslationSuggestion, User


class UserForm(forms.ModelForm):
    password = forms.CharField(label="Password", widget=forms.PasswordInput, required=False)

    class Meta:
        model = User
        fields = ["username", "first_name", "last_name", "email", "preferred_language", "groups", "is_active", "password"]
        widgets = {"groups": forms.CheckboxSelectMultiple}

    def save(self, commit=True):
        user = super().save(commit=False)
        if self.cleaned_data.get("password"):
            user.set_password(self.cleaned_data["password"])
        if commit:
            user.save()
            self.save_m2m()
        return user

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not self.instance.pk:
            self.fields["password"].required = True
            self.fields["preferred_language"].initial = "en-us"


class TranslationReviewForm(forms.ModelForm):
    class Meta:
        model = TranslationSuggestion
        fields = ["reviewed_text"]
        widgets = {"reviewed_text": forms.Textarea(attrs={"rows": 3})}


class TranslationSuggestionForm(forms.ModelForm):
    class Meta:
        model = TranslationSuggestion
        fields = ["source_text", "source_language", "target_language", "suggested_text", "context_key"]

    def clean(self):
        cleaned = super().clean()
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
