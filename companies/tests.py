from django.test import TestCase
from django.contrib.auth import get_user_model
from django.urls import reverse

from parties.models import Address, Company, CompanyContact, Contact, Location, OrganizationUnit
from .forms import CompanyForm, LocationForm
from .dashboard import get_dashboard_status
from core.dashboard import DashboardSeverity
from .status import location_issues


class OrganizationParentFormTests(TestCase):
    def test_location_form_defaults_country_from_locale(self):
        self.assertEqual(LocationForm(language="de-at").initial["country_code"], "AT")
        self.assertEqual(LocationForm(language="fr-ch").initial["country_code"], "CH")

    def test_location_form_defaults_currency_to_eur(self):
        form = LocationForm()
        self.assertEqual(form.initial["currency_code"], "EUR")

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

    def test_private_location_does_not_require_business_contact_data(self):
        company = Company.objects.create(name="Private address holder")
        location = Location.objects.create(
            company=company,
            name="Private address",
            address_type="private",
            address=Address.objects.create(address_line1="Main Street 1", postal_code="10000", locality="Berlin"),
        )
        self.assertEqual(location_issues(location), [])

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


class CompanyDetailFilteringTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_superuser(username="company-viewer", password="secret123")
        self.client.login(username="company-viewer", password="secret123")
        self.company = Company.objects.create(name="Company")

    def test_locations_can_be_searched_and_sorted(self):
        Location.objects.create(company=self.company, name="Zeta Site", address=Address.objects.create(postal_code="10000", locality="Berlin"))
        Location.objects.create(company=self.company, name="Alpha Office", address=Address.objects.create(postal_code="20000", locality="Paris"))

        response = self.client.get(reverse("companies:detail", args=[self.company.pk]), {"location_q": "Office", "location_sort": "name"})

        self.assertContains(response, "Alpha Office")
        self.assertNotContains(response, "Zeta Site")

    def test_contacts_can_be_searched_and_sorted(self):
        contact = Contact.objects.create(first_name="Ada", last_name="Lovelace")
        other = Contact.objects.create(first_name="Grace", last_name="Hopper")
        CompanyContact.objects.create(company=self.company, contact=contact, role="Architect")
        CompanyContact.objects.create(company=self.company, contact=other, role="Engineer")

        response = self.client.get(reverse("companies:detail", args=[self.company.pk]), {"contact_q": "Ada", "contact_sort": "name"})

        self.assertContains(response, "Ada Lovelace")
        self.assertNotContains(response, "Grace Hopper")

    def test_global_search_finds_location_locality(self):
        location = Location.objects.create(
            company=self.company,
            name="German Site",
            address=Address.objects.create(postal_code="75177", locality="Pforzheim"),
        )

        response = self.client.get(reverse("global-search"), {"q": "Pforzheim"})

        self.assertEqual(response.status_code, 200)
        self.assertTrue(any(result["title"] == location.name for result in response.json()["results"]))

    def test_company_tree_nests_child_locations(self):
        parent = Location.objects.create(company=self.company, name="France", address=Address.objects.create(postal_code="69000"))
        child = Location.objects.create(company=self.company, name="Germany", parent=parent, address=Address.objects.create(postal_code="75177"))

        response = self.client.get(reverse("companies:list"))
        rows = response.context["company_rows"]
        child_row = next(row for row in rows if row.get("location") == child)
        parent_row = next(row for row in rows if row.get("location") == parent)

        self.assertEqual(child_row["parent_key"], parent_row["key"])
        self.assertEqual(child_row["depth"], parent_row["depth"] + 1)

    def test_company_status_is_red_without_location_or_primary_contact(self):
        status = get_dashboard_status(self.user)
        self.assertEqual(status.severity, DashboardSeverity.ERROR)

    def test_child_location_primary_contact_issue_reaches_company_dashboard(self):
        location = Location.objects.create(company=self.company, name="Site", address=Address.objects.create(postal_code="75177", locality="Pforzheim", country_code="DE"))
        self.company.contact_links.create(contact=Contact.objects.create(first_name="Company", last_name="Primary"), is_primary=True)

        status = get_dashboard_status(self.user)

        self.assertEqual(status.severity, DashboardSeverity.ERROR)
        self.assertTrue(any("primary contact" in message.text.lower() for message in status.messages))

    def test_location_status_is_yellow_for_missing_commercial_data(self):
        location = Location.objects.create(company=self.company, name="Site", address=Address.objects.create(postal_code="75177", locality="Pforzheim"))
        status = get_dashboard_status(self.user)
        self.assertEqual(status.severity, DashboardSeverity.ERROR)
        self.company.contact_links.create(contact=Contact.objects.create(first_name="Ada", last_name="Lovelace"), is_primary=True)
        location.contact_links.create(contact=Contact.objects.create(first_name="Location", last_name="Contact"), is_primary=True)
        status = get_dashboard_status(self.user)
        self.assertEqual(status.severity, DashboardSeverity.WARNING)

    def test_location_status_is_blue_when_only_contact_data_is_missing(self):
        location = Location.objects.create(company=self.company, name="Site", legal_name="Site GmbH", tax_identifier="DE123", registration_number="HRB1", address=Address.objects.create(postal_code="75177", locality="Pforzheim", country_code="DE", address_line1="Main Street 1"))
        self.company.contact_links.create(contact=Contact.objects.create(first_name="Ada", last_name="Lovelace"), is_primary=True)
        location.contact_links.create(contact=Contact.objects.create(first_name="Location", last_name="Contact"), is_primary=True)
        status = get_dashboard_status(self.user)
        self.assertEqual(status.severity, DashboardSeverity.INFO)
