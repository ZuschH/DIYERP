from django import forms
from .models import ManagedDocument

class ManagedDocumentForm(forms.ModelForm):
    class Meta:
        model = ManagedDocument
        fields = ["name", "file", "category", "technical_type"]
        widgets = {"technical_type": forms.Select(), "category": forms.Select()}
