from django import forms
from parties.models import Contact, ContactAddress, ContactEmail, ContactPhone, Location

class LocationChoiceField(forms.ModelChoiceField):
    def label_from_instance(self, location):
        owner = location.company.name if location.company_id else "Private"
        return f"{owner} · {location.name} ({location.get_address_type_display()})"

class ContactForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["thumbnail"].widget = forms.FileInput(attrs={"accept": "image/*"})

    def save(self, commit=True):
        contact = super().save(commit=False)
        if self.data.get("thumbnail-clear"):
            contact.thumbnail.delete(save=False)
            contact.thumbnail = ""
        if commit:
            contact.save()
        return contact

    class Meta:
        model = Contact
        fields = ["salutation", "first_name", "middle_name", "last_name", "name_suffix", "nickname", "preferred_name", "job_title", "department", "organization", "website", "birthday", "notes", "thumbnail"]

class ContactEmailForm(forms.ModelForm):
    class Meta:
        model = ContactEmail
        fields = ["email", "label", "is_primary"]

class ContactPhoneForm(forms.ModelForm):
    class Meta:
        model = ContactPhone
        fields = ["phone", "label", "is_primary"]

class ContactAddressForm(forms.ModelForm):
    location = LocationChoiceField(queryset=Location.objects.select_related("company").order_by("company__name", "name"), required=True, label="Company location")
    class Meta:
        model = ContactAddress
        fields = ["location", "label", "is_primary"]
