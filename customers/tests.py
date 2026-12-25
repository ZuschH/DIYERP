from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.test import TestCase
from django.urls import reverse
from .models import Customer
from core.models import AuditLog


class CustomerViewsTests(TestCase):
    def setUp(self):
        from django.utils.translation import activate
        activate("en-us")
        self.user = get_user_model().objects.create_user(username="tester", password="secret123")
        self.user.user_permissions.set(Permission.objects.filter(content_type__app_label="customers"))
        self.customer = Customer.objects.create(company_name="Beispiel GmbH", email="info@beispiel.de")

    def test_global_search_returns_customer(self):
        self.client.login(username="tester", password="secret123")
        response = self.client.get(reverse("global-search"), {"q": "Beispiel"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["results"][0]["title"], "Beispiel GmbH")

    def test_dashboard_requires_login(self):
        response = self.client.get(reverse("dashboard"))
        self.assertEqual(response.status_code, 302)

    def test_customer_list_requires_login(self):
        response = self.client.get(reverse("customers:list"))
        self.assertEqual(response.status_code, 302)

    def test_customer_list_requires_view_permission(self):
        self.client.login(username="tester", password="secret123")
        self.user.user_permissions.clear()
        response = self.client.get(reverse("customers:list"))
        self.assertEqual(response.status_code, 403)

    def test_customer_list_shows_customer(self):
        self.client.login(username="tester", password="secret123")
        response = self.client.get(reverse("customers:list"))
        self.assertContains(response, "Beispiel GmbH")

    def test_customer_can_be_created(self):
        self.client.login(username="tester", password="secret123")
        response = self.client.post(reverse("customers:create"), {"company_name": "Neue AG"})
        self.assertRedirects(response, reverse("customers:list"))
        self.assertTrue(Customer.objects.filter(company_name="Neue AG").exists())
        self.assertTrue(AuditLog.objects.filter(action="create", model_name="customers.Customer").exists())

    def test_customer_can_be_viewed_and_edited(self):
        self.client.login(username="tester", password="secret123")
        response = self.client.get(reverse("customers:detail", args=[self.customer.pk]))
        self.assertContains(response, "Beispiel GmbH")
        response = self.client.post(reverse("customers:edit", args=[self.customer.pk]), {"company_name": "Geänderte GmbH"})
        self.assertRedirects(response, reverse("customers:detail", args=[self.customer.pk]))
        self.customer.refresh_from_db()
        self.assertEqual(self.customer.company_name, "Geänderte GmbH")
        self.assertTrue(AuditLog.objects.filter(action="update", object_id=str(self.customer.pk)).exists())

    def test_customer_can_be_deleted(self):
        self.client.login(username="tester", password="secret123")
        response = self.client.post(reverse("customers:delete", args=[self.customer.pk]))
        self.assertRedirects(response, reverse("customers:list"))
        self.assertFalse(Customer.objects.filter(pk=self.customer.pk).exists())
        self.assertTrue(AuditLog.objects.filter(action="delete", object_id=str(self.customer.pk)).exists())

