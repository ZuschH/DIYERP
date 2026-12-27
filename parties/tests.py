from django.db import IntegrityError, transaction
from django.test import TestCase
from .models import Address, Company, CompanyContact, Contact, Location, LocationContact, OrganizationUnit


class PartyDomainTests(TestCase):
    def setUp(self):
        self.company = Company.objects.create(name="Example Group")
        self.contact = Contact.objects.create(first_name="Ada", last_name="Lovelace")
        self.address = Address.objects.create(
            address_line1="1-2-3 Chiyoda",
            locality="Tokyo",
            postal_code="100-0001",
            country_code="JP",
        )

    def test_location_supports_international_address_shape(self):
        location = Location.objects.create(company=self.company, name="Tokyo", address=self.address)
        self.assertIn("1-2-3 Chiyoda", str(location.address))
        self.assertIn("JP", str(location.address))

    def test_contact_can_be_linked_to_company_without_duplication(self):
        link = CompanyContact.objects.create(company=self.company, contact=self.contact, role="Director")
        self.assertEqual(self.contact.company_links.get(), link)
        self.assertEqual(self.company.contact_links.get(), link)

    def test_company_has_at_most_one_primary_contact(self):
        first = CompanyContact.objects.create(company=self.company, contact=self.contact, is_primary=True)
        second_contact = Contact.objects.create(first_name="Grace", last_name="Hopper")
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                CompanyContact.objects.create(company=self.company, contact=second_contact, is_primary=True)
        self.assertTrue(first.is_primary)

    def test_location_can_have_a_parent_and_contact(self):
        parent_address = Address.objects.create(postal_code="100-0001", country_code="JP")
        child_address = Address.objects.create(postal_code="75001", country_code="FR")
        parent = Location.objects.create(company=self.company, name="HQ", address=parent_address)
        child = Location.objects.create(company=self.company, name="Branch", address=child_address, parent=parent)
        link = LocationContact.objects.create(location=child, contact=self.contact, role="Manager", is_primary=True)
        self.assertEqual(child.parent, parent)
        self.assertEqual(child.contact_links.get(), link)
        self.assertTrue(link.is_primary)

    def test_company_can_have_a_parent(self):
        parent = Company.objects.create(name="Holding Group")
        child = Company.objects.create(name="Operating Company", parent=parent)
        self.assertEqual(child.parent, parent)
        self.assertIn(child, list(parent.children.all()))

    def test_organization_units_follow_company_and_location_hierarchy(self):
        parent = Company.objects.create(name="Group")
        child = Company.objects.create(name="Subsidiary", parent=parent)
        address = Address.objects.create(postal_code="75177", country_code="DE")
        location = Location.objects.create(company=child, name="Branch", address=address)
        child.refresh_from_db()
        location.refresh_from_db()
        self.assertEqual(child.organization_unit.parent.company, parent)
        self.assertEqual(location.organization_unit.parent.company, child)
        child.name = "Subsidiary Renamed"
        child.save()
        child.organization_unit.refresh_from_db()
        self.assertEqual(child.organization_unit.name, "Subsidiary Renamed")
