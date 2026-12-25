from django import forms
from parties.models import Address, Company, Location

class CompanyForm(forms.ModelForm):
    class Meta:
        model = Company
        fields = ["name", "legal_name", "notes"]

class LocationForm(forms.ModelForm):
    street = forms.CharField(max_length=200, label="Street")
    house_number = forms.CharField(max_length=30, label="House number")
    postal_code = forms.CharField(max_length=20, label="Postal code")
    city = forms.CharField(max_length=100, label="City")
    country_code = forms.CharField(max_length=2, label="Country code", initial="DE")

    class Meta:
        model = Location
        fields = ["name", "is_headquarters", "latitude", "longitude"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk and self.instance.address_id:
            for field in ("street", "house_number", "postal_code", "city", "country_code"):
                self.initial[field] = getattr(self.instance.address, field)

    def save(self, commit=True):
        location = super().save(commit=False)
        address = location.address if location.pk else Address()
        for field in ("street", "house_number", "postal_code", "city", "country_code"):
            setattr(address, field, self.cleaned_data[field])
        address.save()
        location.address = address
        if commit:
            location.save()
        return location
