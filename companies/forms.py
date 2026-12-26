from django import forms
from parties.models import Address, Company, CompanyContact, Contact, Location, LocationContact

class CompanyForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["parent"].queryset = Company.objects.exclude(pk=self.instance.pk) if self.instance and self.instance.pk else Company.objects.all()
    class Meta:
        model = Company
        fields = ["name", "parent", "notes", "thumbnail"]

    def clean_parent(self):
        parent = self.cleaned_data.get("parent")
        current = parent
        while current:
            if self.instance and current.pk == self.instance.pk:
                raise forms.ValidationError("A company cannot be its own ancestor.")
            current = current.parent
        return parent

class CompanyContactForm(forms.ModelForm):
    contact = forms.ModelChoiceField(queryset=Contact.objects.order_by("last_name", "first_name"), label="Contact")
    class Meta:
        model = CompanyContact
        fields = ["contact", "role", "is_primary"]

class LocationContactForm(forms.ModelForm):
    contact = forms.ModelChoiceField(queryset=Contact.objects.order_by("last_name", "first_name"), label="Contact")
    class Meta:
        model = LocationContact
        fields = ["contact", "role", "is_primary"]

class LocationForm(forms.ModelForm):
    address_line1 = forms.CharField(max_length=200, label="Address line 1", help_text="Primary address line; use the local format.", widget=forms.TextInput(attrs={"title": "Primary address line; use the local format."}))
    address_line2 = forms.CharField(max_length=200, label="Address line 2", required=False, help_text="Optional second line, such as a unit, building or district.", widget=forms.TextInput(attrs={"title": "Optional second address line."}))
    postal_code = forms.CharField(max_length=20, label="Postal code", help_text="Use the postal code format of the country.", widget=forms.TextInput(attrs={"title": "Country-specific postal code."}))
    locality = forms.CharField(max_length=100, label="Locality", help_text="City, town, village or equivalent local area.", widget=forms.TextInput(attrs={"title": "City, town, village or equivalent local area."}))
    administrative_area = forms.CharField(max_length=100, label="Administrative area", required=False, help_text="Optional state, province, prefecture or region.", widget=forms.TextInput(attrs={"title": "State, province, prefecture or region."}))
    country_code = forms.CharField(max_length=2, label="Country code", initial="DE", help_text="ISO 3166-1 alpha-2 code, for example DE, US or JP.", widget=forms.TextInput(attrs={"title": "ISO 3166-1 alpha-2 country code."}))

    def __init__(self, *args, **kwargs):
        self.company = kwargs.pop("company", None)
        super().__init__(*args, **kwargs)
        company = self.company or (self.instance.company if self.instance and self.instance.pk else None)
        self.fields["parent"].queryset = Location.objects.filter(company=company).exclude(pk=self.instance.pk) if company else Location.objects.none()
        self.fields["latitude"].help_text = "Optional decimal latitude (-90 to 90)."
        self.fields["latitude"].widget.attrs["title"] = "Optional decimal latitude (-90 to 90)."
        self.fields["longitude"].help_text = "Optional decimal longitude (-180 to 180)."
        self.fields["longitude"].widget.attrs["title"] = "Optional decimal longitude (-180 to 180)."
        self._load_address_initials()

    class Meta:
        model = Location
        fields = ["name", "parent", "legal_name", "tax_identifier", "tax_identifier_type", "registration_number", "central_phone", "central_fax", "central_email", "website_url", "is_customer", "is_supplier", "is_headquarters", "latitude", "longitude", "thumbnail"]

    def _load_address_initials(self):
        if self.instance and self.instance.pk and self.instance.address_id:
            for field in ("address_line1", "address_line2", "postal_code", "locality", "administrative_area", "country_code"):
                self.initial[field] = getattr(self.instance.address, field)

    def clean_parent(self):
        parent = self.cleaned_data.get("parent")
        company = self.company or (self.instance.company if self.instance and self.instance.pk else None)
        if parent and company and parent.company_id != company.pk:
            raise forms.ValidationError("The parent location must belong to the same company.")
        current = parent
        while current:
            if self.instance and current.pk == self.instance.pk:
                raise forms.ValidationError("A location cannot be its own ancestor.")
            current = current.parent
        return parent

    def save(self, commit=True):
        location = super().save(commit=False)
        address = location.address if location.pk else Address()
        for field in ("address_line1", "address_line2", "postal_code", "locality", "administrative_area", "country_code"):
            setattr(address, field, self.cleaned_data[field])
        address.save()
        location.address = address
        if commit:
            location.save()
        return location
