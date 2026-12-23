from django import forms
from .models import TranslationSuggestion, User


class UserForm(forms.ModelForm):
    password = forms.CharField(label="Passwort", widget=forms.PasswordInput, required=False)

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


class LanguagePreferenceForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ["preferred_language"]
