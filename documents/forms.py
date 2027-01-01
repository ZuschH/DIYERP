from django import forms
from .models import ManagedDocument

class ManagedDocumentForm(forms.ModelForm):
    class Meta:
        model = ManagedDocument
        fields = ["name", "version", "description", "file", "category", "technical_type", "status", "article", "location"]
        widgets = {"technical_type": forms.Select(), "category": forms.Select()}

    def clean(self):
        cleaned = super().clean()
        category = cleaned.get("category")
        technical_type = cleaned.get("technical_type")
        if category == ManagedDocument.Category.TECHNICAL and not technical_type:
            self.add_error("technical_type", "A technical document requires a technical type.")
        if category == ManagedDocument.Category.OFFICE:
            cleaned["technical_type"] = ""
        return cleaned
