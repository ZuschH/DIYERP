from django import forms
from django.db.models import Q
from parties.models import Address, Company, CompanyContact, Contact, Location, LocationContact, OrganizationUnit

COUNTRY_CODES = tuple((code, code) for code in "AF AL DZ AS AD AO AI AQ AG AR AM AW AU AT AZ BS BH BD BB BY BE BZ BJ BM BT BO BQ BA BW BV BR IO BN BG BF BI CV KH CM CA KY CF TD CL CN CX CC CO KM CG CD CK CR CI HR CU CW CY CZ DK DJ DM DO EC EG SV GQ ER EE SZ ET FK FO FJ FI FR GF PF TF GA GM GE DE GH GI GR GL GD GP GU GT GG GN GW GY HT HM VA HN HK HU IS IN ID IR IQ IE IM IL IT JM JP JE JO KZ KE KI KP KR KW KG LA LV LB LS LR LY LI LT LU MO MG MW MY MV ML MT MH MQ MR MU YT MX FM MD MC MN ME MS MA MZ MM NA NR NP NL NC NZ NI NE NG NU NF MK MP NO OM PK PW PS PA PG PY PE PH PN PL PT PR QA RE RO RU RW BL SH KN LC MF PM VC WS SM ST SA SN RS SC SL SG SX SK SI SB SO ZA GS SS ES LK SD SR SJ SE CH SY TW TJ TZ TH TL TG TK TO TT TN TR TM TC TV UG UA AE GB US UM UY UZ VU VE VN VG VI WF EH YE ZM ZW".split())
TAX_IDENTIFIER_TYPES = (
    ("vat", "VAT / Umsatzsteuer-ID"),
    ("tax", "Tax number / Steuernummer"),
    ("tin", "TIN"),
    ("ein", "EIN (US Employer Identification Number)"),
    ("gst", "GST number"),
    ("abn", "ABN (Australian Business Number)"),
    ("uen", "UEN (Singapore)"),
    ("other", "Other"),
)

class CompanyForm(forms.ModelForm):
    organization_parent = forms.ModelChoiceField(queryset=OrganizationUnit.objects.filter(unit_type="company"), required=False, label="Parent organization")
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["thumbnail"].widget = forms.FileInput(attrs={"accept": "image/*"})
        self.fields["organization_parent"].queryset = OrganizationUnit.objects.filter(unit_type="company").exclude(company=self.instance) if self.instance and self.instance.pk else OrganizationUnit.objects.filter(unit_type="company")
        if self.instance and self.instance.pk and hasattr(self.instance, "organization_unit"):
            self.initial["organization_parent"] = self.instance.organization_unit.parent_id
    class Meta:
        model = Company
        fields = ["name", "notes", "thumbnail", "organization_parent"]

    def save(self, commit=True):
        company = super().save(commit=False)
        if self.data.get("thumbnail-clear"):
            company.thumbnail.delete(save=False)
            company.thumbnail = ""
        parent_unit = self.cleaned_data.get("organization_parent")
        company.parent = parent_unit.company if parent_unit and parent_unit.company_id else None
        if commit:
            company.save()
        return company

    def clean_organization_parent(self):
        parent_unit = self.cleaned_data.get("organization_parent")
        current = parent_unit
        while current:
            if self.instance and current.company_id == self.instance.pk:
                raise forms.ValidationError("A company cannot be its own ancestor.")
            current = current.parent
        return parent_unit

class CompanyContactForm(forms.ModelForm):
    contact = forms.ModelChoiceField(queryset=Contact.objects.order_by("last_name", "first_name"), label="Contact")
    class Meta:
        model = CompanyContact
        fields = ["contact", "role", "is_primary"]

    def __init__(self, *args, **kwargs):
        self.company = kwargs.pop("company", None)
        language = kwargs.pop("language", None)
        super().__init__(*args, **kwargs)

    def clean_contact(self):
        contact = self.cleaned_data["contact"]
        if self.company and CompanyContact.objects.filter(company=self.company, contact=contact).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError("This contact is already linked to this company.")
        return contact

class LocationContactForm(forms.ModelForm):
    contact = forms.ModelChoiceField(queryset=Contact.objects.order_by("last_name", "first_name"), label="Contact")
    class Meta:
        model = LocationContact
        fields = ["contact", "role", "is_primary"]

class LocationForm(forms.ModelForm):
    timezone = forms.ChoiceField(choices=Location.TIMEZONE_CHOICES, required=False, initial="Europe/Berlin", label="Time zone")
    organization_parent = forms.ModelChoiceField(queryset=OrganizationUnit.objects.none(), required=False, label="Parent organization")
    address_type = forms.ChoiceField(choices=Location.ADDRESS_TYPES, required=False, initial="business", label="Address type")
    address_line1 = forms.CharField(max_length=200, label="Address line 1", help_text="Primary address line; use the local format.", widget=forms.TextInput(attrs={"title": "Primary address line; use the local format."}))
    address_line2 = forms.CharField(max_length=200, label="Address line 2", required=False, help_text="Optional second line, such as a unit, building or district.", widget=forms.TextInput(attrs={"title": "Optional second address line."}))
    postal_code = forms.CharField(max_length=20, label="Postal code", help_text="Use the postal code format of the country.", widget=forms.TextInput(attrs={"title": "Country-specific postal code."}))
    locality = forms.CharField(max_length=100, label="Locality", help_text="City, town, village or equivalent local area.", widget=forms.TextInput(attrs={"title": "City, town, village or equivalent local area."}))
    administrative_area = forms.CharField(max_length=100, label="Administrative area", required=False, help_text="Optional state, province, prefecture or region.", widget=forms.TextInput(attrs={"title": "State, province, prefecture or region."}))
    country_code = forms.ChoiceField(choices=COUNTRY_CODES, label="Country code", initial="DE", help_text="ISO 3166-1 alpha-2 code.", widget=forms.Select(attrs={"title": "ISO 3166-1 alpha-2 country code."}))
    tax_identifier_type = forms.ChoiceField(choices=(("", "—"),) + TAX_IDENTIFIER_TYPES, required=False, label="Tax identifier type")
    currency_code = forms.ChoiceField(choices=Location.CURRENCY_CHOICES, required=False, initial="EUR", label="Currency")

    def __init__(self, *args, **kwargs):
        self.company = kwargs.pop("company", None)
        language = kwargs.pop("language", None)
        super().__init__(*args, **kwargs)
        self.initial.setdefault("currency_code", "EUR")
        company = self.company or (self.instance.company if self.instance and self.instance.pk else None)
        if company:
            parent_units = OrganizationUnit.objects.filter(Q(company=company) | Q(location__company=company))
            if self.instance and self.instance.pk:
                parent_units = parent_units.exclude(location=self.instance)
            self.fields["organization_parent"].queryset = parent_units
            if self.instance and self.instance.pk and hasattr(self.instance, "organization_unit"):
                self.initial["organization_parent"] = self.instance.organization_unit.parent_id
        self.fields["latitude"].help_text = "Optional decimal latitude (-90 to 90)."
        self.fields["latitude"].widget.attrs["title"] = "Optional decimal latitude (-90 to 90)."
        self.fields["longitude"].help_text = "Optional decimal longitude (-180 to 180)."
        self.fields["longitude"].widget.attrs["title"] = "Optional decimal longitude (-180 to 180)."
        if not (self.instance and self.instance.pk) and language:
            country_defaults = {"de-at": "AT", "de-ch": "CH", "fr-ch": "CH", "it-ch": "CH", "en-gb": "GB", "es-cr": "CR", "fa-ir": "IR", "tr-tr": "TR", "hr-hr": "HR", "hu-hu": "HU", "sl-si": "SI"}
            self.initial["country_code"] = country_defaults.get(language, language.split("-")[-1].upper() if "-" in language else "DE")
        self.fields["thumbnail"].widget = forms.FileInput(attrs={"accept": "image/*"})
        if not (self.instance and self.instance.pk) and language:
            country_defaults = {"de-at": "AT", "de-ch": "CH", "fr-ch": "CH", "it-ch": "CH", "en-gb": "GB", "es-cr": "CR", "fa-ir": "IR", "tr-tr": "TR", "hr-hr": "HR", "hu-hu": "HU", "sl-si": "SI"}
            self.initial["country_code"] = country_defaults.get(language, language.split("-")[-1].upper() if "-" in language else "DE")
        self._load_address_initials()

    class Meta:
        model = Location
        fields = ["name", "relation_type", "address_type", "legal_name", "tax_identifier", "tax_identifier_type", "registration_number", "central_phone", "central_fax", "central_email", "website_url", "is_customer", "is_supplier", "is_tenant", "currency_code", "can_manufacture", "can_rework", "latitude", "longitude", "thumbnail", "organization_parent"]

    def _load_address_initials(self):
        if self.instance and self.instance.pk and self.instance.address_id:
            for field in ("address_line1", "address_line2", "postal_code", "locality", "administrative_area", "country_code"):
                self.initial[field] = getattr(self.instance.address, field)

    def clean_currency_code(self):
        return self.cleaned_data.get("currency_code") or "EUR"

    def clean_organization_parent(self):
        parent_unit = self.cleaned_data.get("organization_parent")
        company = self.company or (self.instance.company if self.instance and self.instance.pk else None)
        if parent_unit and parent_unit.location_id and company and parent_unit.location.company_id != company.pk:
            raise forms.ValidationError("The parent location must belong to the same company.")
        current = parent_unit
        while current:
            if self.instance and hasattr(self.instance, "organization_unit") and current.pk == self.instance.organization_unit.pk:
                raise forms.ValidationError("A location cannot be its own ancestor.")
            current = current.parent
        return parent_unit

    def save(self, commit=True):
        location = super().save(commit=False)
        if self.data.get("thumbnail-clear"):
            location.thumbnail.delete(save=False)
            location.thumbnail = ""
        parent_unit = self.cleaned_data.get("organization_parent")
        location.parent = parent_unit.location if parent_unit and parent_unit.location_id else None
        address = location.address if location.pk else Address()
        for field in ("address_line1", "address_line2", "postal_code", "locality", "administrative_area", "country_code"):
            setattr(address, field, self.cleaned_data[field])
        address.save()
        location.address = address
        if commit:
            location.save()
        return location
