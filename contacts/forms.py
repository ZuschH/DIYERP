from django import forms
from parties.models import Contact, ContactAddress, ContactEmail, ContactPhone

class ContactForm(forms.ModelForm):
    class Meta:
        model = Contact
        fields = ["salutation", "first_name", "middle_name", "last_name", "name_suffix", "nickname", "preferred_name", "job_title", "department", "organization", "email", "phone", "website", "birthday", "notes", "thumbnail"]

class ContactEmailForm(forms.ModelForm):
    class Meta:
        model = ContactEmail
        fields = ["email", "label", "is_primary"]

class ContactPhoneForm(forms.ModelForm):
    class Meta:
        model = ContactPhone
        fields = ["phone", "label", "is_primary"]

class ContactAddressForm(forms.ModelForm):
    class Meta:
        model = ContactAddress
        fields = ["address", "label", "is_primary"]
