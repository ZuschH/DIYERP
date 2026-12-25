from django import forms
from parties.models import Company, Location

class CompanyForm(forms.ModelForm):
    class Meta:
        model = Company
        fields = ["name", "legal_name", "notes"]

class LocationForm(forms.ModelForm):
    class Meta:
        model = Location
        fields = ["name", "address", "is_headquarters", "latitude", "longitude"]
