from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.test import TestCase
from django.urls import reverse
from parties.models import Address, Contact, ContactEmail, ContactPhone, ContactAddress, Location, LocationContact
from .status import contact_status
from parties.models import Company, CompanyContact


class ContactVCardTests(TestCase):
    def setUp(self):
        user = get_user_model().objects.create_user(username="tester", password="secret")
        user.user_permissions.add(Permission.objects.get(codename="view_contact"))
        self.client.force_login(user)

    def test_vcard_contains_all_primary_channels(self):
        contact = Contact.objects.create(first_name="Ada", last_name="Lovelace")
        ContactEmail.objects.create(contact=contact, email="ada@example.com", is_primary=True)
        ContactPhone.objects.create(contact=contact, phone="+49456", is_primary=True)
        address = Address.objects.create(address_line1="Main, 1", postal_code="12345", locality="Berlin", country_code="DE")
        ContactAddress.objects.create(contact=contact, address=address, is_primary=True)
        response = self.client.get(reverse("contacts:vcard", args=[contact.pk]))
        self.assertEqual(response.status_code, 200)
        content = response.content.decode()
        self.assertIn("N:Lovelace;Ada;;", content)
        self.assertIn(f"UID:erp-contact-{contact.pk}", content)
        self.assertIn("EMAIL;TYPE=internet;PREF=1:ada@example.com", content)
        self.assertIn("TEL;TYPE=voice;PREF=1:+49456", content)
        self.assertIn("ADR;TYPE=other;PREF=1:;;Main\\, 1;Berlin;;12345;DE", content)

    def test_import_maps_common_channel_labels(self):
        from parties.vcard import import_vcard

        contact = import_vcard("""BEGIN:VCARD\nVERSION:3.0\nN:Test;Tina;;;\nFN:Tina Test\nEMAIL;TYPE=HOME:tina@example.com\nTEL;TYPE=CELL:+49123\nEND:VCARD\n""")
        self.assertEqual(contact.first_name, "Tina")
        self.assertEqual(contact.email_addresses.get().label, "Home")
        self.assertEqual(contact.phone_numbers.get().label, "Cell")

    def test_import_rejects_invalid_birthday(self):
        from parties.vcard import import_vcard

        with self.assertRaisesMessage(ValueError, "invalid birthday"):
            import_vcard("BEGIN:VCARD\nVERSION:3.0\nN:Test;Tina;;;\nBDAY:20230230\nEND:VCARD\n")

    def test_import_normalizes_country_name(self):
        from parties.vcard import import_vcard

        contact = import_vcard("BEGIN:VCARD\nVERSION:3.0\nN:Test;Tina;;;\nADR:;;Main 1;Berlin;;12345;Germany\nEND:VCARD\n")
        self.assertEqual(contact.contact_addresses.get().address.country_code, "DE")

    def test_import_accepts_iso_birthday_format(self):
        from parties.vcard import import_vcard

        contact = import_vcard("BEGIN:VCARD\nVERSION:3.0\nN:Test;Tina;;;\nBDAY:1974-03-15\nEND:VCARD\n")
        self.assertEqual(str(contact.birthday), "1974-03-15")

    def test_import_preserves_vcard_uid(self):
        from parties.vcard import import_vcard

        contact = import_vcard("BEGIN:VCARD\nVERSION:3.0\nUID:thunderbird-123\nN:Test;Tina;;;\nEND:VCARD\n")
        self.assertEqual(contact.external_source, "vcard")
        self.assertEqual(contact.external_id, "thunderbird-123")

    def test_import_rejects_duplicate_vcard_uid(self):
        from parties.vcard import import_vcard

        source = "BEGIN:VCARD\nVERSION:3.0\nUID:thunderbird-duplicate\nN:Test;Tina;;;\nEND:VCARD\n"
        import_vcard(source)
        with self.assertRaisesMessage(ValueError, "already exists"):
            import_vcard(source)

    def test_export_preserves_external_vcard_uid(self):
        contact = Contact.objects.create(first_name="Ada", last_name="Lovelace", external_source="vcard", external_id="outlook-456")
        response = self.client.get(reverse("contacts:vcard", args=[contact.pk]))
        self.assertIn("UID:outlook-456", response.content.decode())

    def test_import_preserves_second_address_line(self):
        from parties.vcard import import_vcard

        contact = import_vcard("BEGIN:VCARD\nVERSION:3.0\nUID:address-2\nN:Test;Tina;;;\nADR:;Building A;Main 1;Berlin;;12345;DE\nEND:VCARD\n")
        self.assertEqual(contact.contact_addresses.get().address.address_line2, "Building A")

    def test_missing_contact_address_is_only_warning_for_business_employees(self):
        external = Contact.objects.create(first_name="External", last_name="Contact")
        employee = Contact.objects.create(first_name="Internal", last_name="Employee")
        ContactEmail.objects.create(contact=external, email="external@example.test")
        ContactPhone.objects.create(contact=external, phone="+49123")
        ContactEmail.objects.create(contact=employee, email="employee@example.test")
        ContactPhone.objects.create(contact=employee, phone="+49456")
        location = Location.objects.create(name="Office", address_type="business", address=Address.objects.create(postal_code="75177"))
        LocationContact.objects.create(location=location, contact=employee)

        self.assertNotEqual(contact_status(external), "warning")
        self.assertEqual(contact_status(employee), "warning")

    def test_company_contact_with_business_location_is_employee(self):
        contact = Contact.objects.create(first_name="Company", last_name="Employee")
        company = Company.objects.create(name="Business Company")
        Location.objects.create(name="Business Site", company=company, address_type="business", address=Address.objects.create(postal_code="75177"))
        CompanyContact.objects.create(company=company, contact=contact)
        ContactEmail.objects.create(contact=contact, email="company@example.test")
        ContactPhone.objects.create(contact=contact, phone="+49456")

        self.assertEqual(contact_status(contact), "warning")
