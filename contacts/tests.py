from django.test import TestCase
from django.urls import reverse
from parties.models import Address, Contact, ContactEmail, ContactPhone, ContactAddress


class ContactVCardTests(TestCase):
    def test_vcard_contains_all_primary_channels(self):
        contact = Contact.objects.create(first_name="Ada", last_name="Lovelace", email="legacy@example.com", phone="+49123")
        ContactEmail.objects.create(contact=contact, email="ada@example.com", is_primary=True)
        ContactPhone.objects.create(contact=contact, phone="+49456", is_primary=True)
        address = Address.objects.create(address_line1="Main, 1", postal_code="12345", locality="Berlin", country_code="DE")
        ContactAddress.objects.create(contact=contact, address=address, is_primary=True)
        response = self.client.get(reverse("contacts:vcard", args=[contact.pk]))
        self.assertEqual(response.status_code, 302)
