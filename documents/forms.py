from django import forms
from .models import ManagedDocument

class ManagedDocumentForm(forms.ModelForm):
    class Meta:
        model = ManagedDocument
        fields = ["name", "version", "description", "file", "category", "technical_type", "status", "article", "location"]
        widgets = {"technical_type": forms.Select(), "category": forms.Select()}
