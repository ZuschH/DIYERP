from django.test import TestCase

from parties.models import Address, Company, Location, OrganizationUnit
from .forms import CompanyForm, LocationForm


class OrganizationParentFormTests(TestCase):
    def test_company_parent_is_selected_and_saved(self):
        parent = Company.objects.create(name="Holding")
        child = Company.objects.create(name="Operating company")

        form = CompanyForm(
            {"name": child.name, "notes": "", "organization_parent": parent.organization_unit.pk},
            instance=child,
        )

        self.assertTrue(form.is_valid(), form.errors)
        form.save()
        child.refresh_from_db()
        self.assertEqual(child.parent, parent)

    def test_location_parent_is_selected_and_saved(self):
        company = Company.objects.create(name="Company")
        parent = Location.objects.create(
            company=company,
            name="Main site",
            address=Address.objects.create(postal_code="10000"),
        )
        child = Location.objects.create(
            company=company,
            name="Workshop",
            address=Address.objects.create(postal_code="20000"),
        )

        data = {
            "name": child.name,
            "relation_type": child.relation_type,
            "legal_name": "",
            "tax_identifier": "",
            "tax_identifier_type": "",
            "registration_number": "",
            "central_phone": "",
            "central_fax": "",
            "central_email": "",
            "website_url": "",
            "is_customer": "",
            "is_supplier": "",
            "latitude": "",
            "longitude": "",
            "organization_parent": parent.organization_unit.pk,
            "address_line1": "Main street",
            "address_line2": "",
            "postal_code": "20000",
            "locality": "Town",
            "administrative_area": "",
            "country_code": "DE",
        }
        form = LocationForm(data, instance=child, company=company)

        self.assertTrue(form.is_valid(), form.errors)
        form.save()
        child.refresh_from_db()
        self.assertEqual(child.parent, parent)
        self.assertEqual(child.organization_unit.parent.location, parent)
