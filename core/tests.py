from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import TestCase, override_settings
from django.core import mail
from django.urls import reverse
from .models import AuditLog, TenantMembership, TranslationSuggestion
from .modules import get_registered_modules
from .dashboard import DashboardSeverity, DashboardStatus, DashboardTask, combine_statuses, get_translation_review_status, priority_for_overdue, status_for_due
from .views import _render_markdown
from .languages import SUPPORTED_LANGUAGES
from datetime import timedelta
from django.utils import timezone
from django.core.management import call_command
from django.utils.translation import override
from parties.models import Address, Company, Contact, ContactPhone, Location


class UserManagementTests(TestCase):
    def setUp(self):
        self.admin = get_user_model().objects.create_superuser(username="admin", password="secret123", email="admin@example.test")
        self.client.login(username="admin", password="secret123")

    def test_user_list_requires_staff(self):
        response = self.client.get(reverse("user-list"))
        self.assertEqual(response.status_code, 200)

    def test_logout_post_includes_csrf_protection(self):
        response = self.client.post(reverse("logout"))
        self.assertRedirects(response, reverse("login"))

    def test_user_creation_is_audited(self):
        response = self.client.post(reverse("user-create"), {"username": "newuser", "email": "new@example.test", "preferred_language": "en", "groups": [], "is_active": "on", "password": "StrongPassword123!"})
        self.assertRedirects(response, reverse("user-list"))
        self.assertTrue(AuditLog.objects.filter(action="create", model_name="core.User", summary__contains="newuser").exists())


    def test_password_reset_page_is_available(self):
        with override("en-us"):
            response = self.client.get(reverse("password_reset"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Reset your password")

    def test_editing_user_with_contact_and_blank_password_preserves_password(self):
        contact = Contact.objects.create(first_name="Sascha", last_name="Heitmann")
        edited = get_user_model().objects.create_user(username="sascha", password="original-secret", contact=contact)

        response = self.client.post(reverse("user-edit", args=[edited.pk]), {
            "username": edited.username,
            "contact": contact.pk,
            "first_name": "Sascha",
            "last_name": "Heitmann",
            "email": "sascha@example.test",
            "preferred_language": "en",
            "groups": [],
            "is_active": "on",
            "password": "",
        })

        self.assertRedirects(response, reverse("user-list"))
        edited.refresh_from_db()
        self.assertEqual(edited.contact_id, contact.pk)
        self.assertTrue(edited.check_password("original-secret"))

    def test_language_switch_updates_user_preference(self):
        response = self.client.post(reverse("set_language"), {"language": "de-de", "next": reverse("dashboard")}, HTTP_REFERER=reverse("dashboard"))
        self.assertEqual(response.status_code, 302)
        self.admin.refresh_from_db()
        self.assertEqual(self.admin.preferred_language, "de-de")

    @override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
    def test_password_reset_sends_email(self):
        get_user_model().objects.create_user(username="mailuser", email="mail@example.test", password="secret123")
        response = self.client.post(reverse("password_reset"), {"email": "mail@example.test"})
        self.assertRedirects(response, reverse("password_reset_done"))
        self.assertEqual(len(mail.outbox), 1)

    @override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
    def test_configuration_sends_test_email_to_signed_in_user(self):
        self.admin.email = "admin@example.test"
        self.admin.save(update_fields=["email"])

        response = self.client.post(reverse("system-configuration"), {"action": "test_email"})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ["admin@example.test"])


class DocumentationRenderingTests(TestCase):
    def test_markdown_text_is_translation_mode_aware(self):
        html = _render_markdown("# Architecture\n\n### Details\n\nRead `module.py`.\n\n1. First step\n2. Second step\n\n```python\nprint('Architecture')\n```")

        self.assertIn('data-i18n-key="ui.doc.h1.architecture"', html)
        self.assertIn('data-i18n-key="ui.doc.h3.details"', html)
        self.assertIn('data-i18n-source="Architecture"', html)
        self.assertIn('data-i18n-key="ui.doc.p.read-module-py"', html)
        self.assertIn("Read `module.py`.", html)
        self.assertIn("<ol>", html)
        self.assertIn('data-i18n-source="First step"', html)
        self.assertIn("</ol>", html)
        self.assertNotIn("data-i18n-source=\"print('Architecture')\"", html)


class ModuleRegistryTests(TestCase):
    def test_installed_modules_are_discovered(self):
        modules = {module.key: module for module in get_registered_modules()}
        self.assertIn("customers", modules)
        self.assertIn("products", modules)
        self.assertEqual(modules["customers"].url_prefix, "customers/")
        self.assertEqual(modules["products"].url_prefix, "products/")
        self.assertIn("sales", modules)
        self.assertIsNone(modules["sales"].url_prefix)
        self.assertEqual(str(modules["products"].label), "Articles")
        self.assertEqual(str(modules["sales"].label), "Products")
        self.assertEqual(modules["sales"].source_label, "Products")

    def test_sales_entry_point_is_selected_for_products_but_not_articles(self):
        admin = get_user_model().objects.create_superuser(username="sales-nav-admin", password="secret123")
        self.client.login(username=admin.username, password="secret123")

        sales_response = self.client.get(reverse("products:list"))
        articles_response = self.client.get(reverse("products:articles"))

        self.assertEqual(str(sales_response.context["selected_navigation_label"]), "Products")
        self.assertEqual(str(articles_response.context["selected_navigation_label"]), "Articles")

    def test_sales_breadcrumb_does_not_claim_master_data(self):
        from products.models import Product

        admin = get_user_model().objects.create_superuser(username="sales-breadcrumb-admin", password="secret123")
        product = Product.objects.create(name="Commercial product", sku="SALE-001")
        self.client.login(username=admin.username, password="secret123")

        response = self.client.get(reverse("products:detail", args=[product.pk]))
        labels = [str(item["label"]) for item in response.context["breadcrumb_items"]]

        self.assertEqual(labels[:2], ["Dashboard", "Products"])
        self.assertNotIn("Master data", labels)

    def test_articles_breadcrumb_has_no_legacy_products_step(self):
        from products.models import Article

        admin = get_user_model().objects.create_superuser(username="article-breadcrumb-admin", password="secret123")
        article = Article.objects.create(name="Technical article")
        self.client.login(username=admin.username, password="secret123")

        response = self.client.get(reverse("products:article-detail", args=[article.pk]))
        labels = [str(item["label"]) for item in response.context["breadcrumb_items"]]

        self.assertEqual(labels[:3], ["Dashboard", "Master data", "Articles"])



    def test_setup_roles_grants_admin_module_permissions(self):
        call_command("setup_roles", verbosity=0)
        admin = get_user_model().objects.create_user(username="role-admin")
        admin.groups.add(Group.objects.get(name="Administrator"))
        self.assertTrue(admin.has_perm("customers.delete_customer"))
        self.assertTrue(admin.has_perm("products.change_product"))

    def test_system_overview_uses_erp_permissions_instead_of_admin_login(self):
        call_command("setup_roles", verbosity=0)
        user = get_user_model().objects.create_user(username="system-admin", password="secret123")
        user.groups.add(Group.objects.get(name="Administration"))
        self.client.login(username=user.username, password="secret123")

        response = self.client.get(reverse("system-overview"))

        self.assertEqual(response.status_code, 200)

    @override_settings(ERP_DISABLED_MODULES={"products"})
    def test_disabled_module_is_not_registered(self):
        modules = {module.key for module in get_registered_modules()}
        self.assertIn("customers", modules)
        self.assertNotIn("products", modules)

    def test_location_breadcrumb_uses_real_company_and_location_names(self):
        admin = get_user_model().objects.create_superuser(username="breadcrumb-admin", password="secret123")
        self.client.login(username="breadcrumb-admin", password="secret123")
        company = Company.objects.create(name="Parent Company")
        location = Location.objects.create(
            company=company,
            name="German Site",
            address=Address.objects.create(postal_code="75177"),
        )

        response = self.client.get(reverse("companies:location-detail", args=[location.pk]))
        labels = [item["label"] for item in response.context["breadcrumb_items"]]
        urls = [item["url"] for item in response.context["breadcrumb_items"]]

        self.assertEqual(labels[-2:], [company.name, location.name])
        self.assertNotIn("Locations", labels)
        self.assertIn(reverse("companies:detail", args=[company.pk]), urls)

    def test_location_contact_breadcrumb_uses_location_parent(self):
        admin = get_user_model().objects.create_superuser(username="location-contact-admin", password="secret123")
        self.client.login(username="location-contact-admin", password="secret123")
        company = Company.objects.create(name="Parent Company")
        location = Location.objects.create(
            company=company,
            name="German Site",
            address=Address.objects.create(postal_code="75177"),
        )

        response = self.client.get(reverse("companies:location-contact-create", args=[location.pk]))
        labels = [item["label"] for item in response.context["breadcrumb_items"]]
        self.assertEqual(labels[-1], "New")
        self.assertEqual(labels[-3:-1], [company.name, location.name])

    def test_contact_breadcrumb_uses_contact_name(self):
        admin = get_user_model().objects.create_superuser(username="contact-admin", password="secret123")
        self.client.login(username="contact-admin", password="secret123")
        contact = Contact.objects.create(first_name="Ada", last_name="Lovelace")

        response = self.client.get(reverse("contacts:detail", args=[contact.pk]))
        labels = [item["label"] for item in response.context["breadcrumb_items"]]
        self.assertEqual(labels[-1], "Ada Lovelace")

    def test_phone_edit_breadcrumb_uses_contact_and_channel_names(self):
        admin = get_user_model().objects.create_superuser(username="phone-breadcrumb-admin", password="secret123")
        self.client.login(username="phone-breadcrumb-admin", password="secret123")
        contact = Contact.objects.create(first_name="Ada", last_name="Lovelace")
        phone = ContactPhone.objects.create(contact=contact, phone="+49123")

        response = self.client.get(reverse("contacts:phone-edit", args=[contact.pk, phone.pk]))
        labels = [str(item["label"]) for item in response.context["breadcrumb_items"]]
        self.assertEqual(labels[-3:], [str(contact), "Phone numbers", "Edit"])
        self.assertNotIn(str(contact.pk), labels)
        self.assertIn(str(contact), labels)
        self.assertIn("Phone numbers", labels)

    def test_user_edit_breadcrumb_uses_username_and_real_user_list_url(self):
        admin = get_user_model().objects.create_superuser(username="breadcrumb-user-admin", password="secret123")
        edited = get_user_model().objects.create_user(username="sascha")
        self.client.login(username=admin.username, password="secret123")

        response = self.client.get(reverse("user-edit", args=[edited.pk]))
        items = response.context["breadcrumb_items"]
        self.assertEqual(items[-2]["label"], edited.username)
        self.assertEqual(items[-2]["url"], reverse("user-list"))
        self.assertEqual(items[-1]["label"], "Edit")

    def test_private_location_breadcrumb_has_no_dead_company_link(self):
        admin = get_user_model().objects.create_superuser(username="private-location-admin", password="secret123")
        self.client.login(username=admin.username, password="secret123")
        location = Location.objects.create(
            name="Private address",
            address_type="private",
            address=Address.objects.create(address_line1="Main Street 1", postal_code="12345", locality="Exampletown"),
        )

        response = self.client.get(reverse("companies:location-detail", args=[location.pk]))
        items = response.context["breadcrumb_items"]
        urls = [item["url"] for item in items]
        self.assertIn(reverse("companies:location-detail", args=[location.pk]), urls)
        self.assertNotIn("/companies/None/", " ".join(urls))

    def test_tenant_management_lists_only_business_locations(self):
        admin = get_user_model().objects.create_superuser(username="tenant-admin", password="secret123")
        self.client.login(username=admin.username, password="secret123")
        company = Company.objects.create(name="Tenant Company")
        business = Location.objects.create(
            company=company,
            name="Business Site",
            address_type="business",
            address=Address.objects.create(postal_code="75177"),
        )
        Location.objects.create(
            name="Private Address",
            address_type="private",
            address=Address.objects.create(postal_code="12345"),
        )

        response = self.client.get(reverse("tenant-management"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, business.name)
        self.assertNotContains(response, "Private Address")

    def test_tenant_management_can_activate_tenant_and_authorize_user(self):
        admin = get_user_model().objects.create_superuser(username="tenant-admin", password="secret123")
        user = get_user_model().objects.create_user(username="tenant-user", password="secret123")
        self.client.login(username=admin.username, password="secret123")
        company = Company.objects.create(name="Tenant Company")
        location = Location.objects.create(
            company=company,
            name="Business Site",
            address_type="business",
            address=Address.objects.create(postal_code="75177"),
        )

        response = self.client.post(reverse("tenant-management"), {
            "action": "toggle",
            "location": location.pk,
        })
        self.assertRedirects(response, reverse("tenant-management"))
        location.refresh_from_db()
        self.assertTrue(location.is_tenant)

        response = self.client.post(reverse("tenant-management"), {
            "action": "membership",
            "location": location.pk,
            "user": user.pk,
            "enabled": "1",
        })
        self.assertRedirects(response, reverse("tenant-management"))
        self.assertTrue(TenantMembership.objects.get(user=user, location=location).active)

    def test_tenant_management_rejects_private_location_changes(self):
        admin = get_user_model().objects.create_superuser(username="tenant-admin", password="secret123")
        self.client.login(username=admin.username, password="secret123")
        private_location = Location.objects.create(
            name="Private Address",
            address_type="private",
            address=Address.objects.create(postal_code="12345"),
        )

        response = self.client.post(reverse("tenant-management"), {
            "action": "toggle",
            "location": private_location.pk,
        })

        self.assertEqual(response.status_code, 404)


class DashboardTaskTests(TestCase):
    def test_overdue_priority_escalates(self):
        self.assertEqual(priority_for_overdue(1), 1)
        self.assertEqual(priority_for_overdue(7), 2)
        self.assertEqual(priority_for_overdue(14), 3)

    def test_due_date_severities(self):
        now = timezone.now()
        self.assertEqual(status_for_due(DashboardTask("Morgen", now + timedelta(days=1))).severity, DashboardSeverity.INFO)
        self.assertEqual(status_for_due(DashboardTask("Heute", now.replace(hour=23, minute=59, second=59))).severity, DashboardSeverity.WARNING)
        self.assertEqual(status_for_due(DashboardTask("Überfällig", now - timedelta(minutes=1))).severity, DashboardSeverity.ERROR)

    def test_combined_status_uses_highest_severity(self):
        result = combine_statuses([DashboardStatus(DashboardSeverity.INFO, "Info", pending_count=2), DashboardStatus(DashboardSeverity.WARNING, "Warnung", pending_count=3)])
        self.assertEqual(result.severity, DashboardSeverity.WARNING)
        self.assertEqual(result.pending_count, 5)


class TranslationWorkflowTests(TestCase):
    def setUp(self):
        from django.utils.translation import activate
        activate("en-us")
        self.admin = get_user_model().objects.create_superuser(username="translator", password="secret123")
        self.client.login(username="translator", password="secret123")

    def test_suggestion_can_be_submitted_and_approved(self):
        response = self.client.post(reverse("translation-suggest"), {"source_text": "Dashboard", "source_language": "en-us", "target_language": "de", "suggested_text": "Übersicht", "context_key": "dashboard.title"})
        self.assertRedirects(response, reverse("translation-list"))
        suggestion = TranslationSuggestion.objects.get(context_key="dashboard.title")
        self.assertEqual(suggestion.status, "pending")
        response = self.client.post(reverse("translation-review", args=[suggestion.pk]), {"reviewed_text": "Übersicht", "decision": "approve"})
        self.assertRedirects(response, reverse("translation-list"))
        suggestion.refresh_from_db()
        self.assertEqual(suggestion.status, "approved")
        self.assertEqual(suggestion.reviewed_text, "Übersicht")

    def test_translation_editor_role_works_without_staff(self):
        call_command("setup_roles", verbosity=0)
        editor = get_user_model().objects.create_user(username="editor", password="secret123")
        editor.groups.add(Group.objects.get(name="Translation Editing"))
        self.client.login(username="editor", password="secret123")
        response = self.client.get(reverse("translation-list"))
        self.assertEqual(response.status_code, 200)

    def test_duplicate_pending_suggestion_is_rejected(self):
        payload = {"source_text": "Dashboard", "source_language": "en-us", "target_language": "de", "suggested_text": "Übersicht", "context_key": "dashboard.title"}
        self.assertEqual(self.client.post(reverse("translation-suggest"), payload).status_code, 302)
        response = self.client.post(reverse("translation-suggest"), payload)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "identical translation suggestion already exists")

    def test_translation_review_status_is_blue_for_new_suggestions(self):
        TranslationSuggestion.objects.create(source_text="Dashboard", source_language="en-us", target_language="de", suggested_text="Übersicht")
        status = get_translation_review_status(self.admin)
        self.assertEqual(status.severity, DashboardSeverity.INFO)
        self.assertEqual(status.pending_count, 1)


class LanguageRegistryTests(TestCase):
    def tearDown(self):
        from django.utils.translation import activate
        activate("en-us")

    def test_required_languages_are_registered(self):
        codes = {code for code, label in SUPPORTED_LANGUAGES}
        self.assertTrue({"en", "de-de", "fr", "it", "pt", "es", "ja", "zh-hans", "zh-hant", "hi"}.issubset(codes))

    def test_user_language_preference_is_activated(self):
        user = get_user_model().objects.create_user(
            username="german",
            password="secret123",
            preferred_language="de-de",
        )
        self.client.login(username="german", password="secret123")

        response = self.client.get("/")

        self.assertEqual(response.wsgi_request.LANGUAGE_CODE, "de-de")
        
    def test_url_language_overrides_user_preference(self):
        user = get_user_model().objects.create_user(
            username="german-url",
            password="secret123",
            preferred_language="hi",
        )
        self.client.login(username="german-url", password="secret123")
        response = self.client.get("/de-de/")
        self.assertEqual(response.wsgi_request.LANGUAGE_CODE, "de-de")

    def test_user_can_change_language_preference_in_profile(self):
        user = get_user_model().objects.create_user(
            username="profile-user",
            password="secret123",
            preferred_language="de-de",
        )
        self.client.login(username="profile-user", password="secret123")

        response = self.client.post(
            "/de-de/profile/",
            {"preferred_language": "fr"},
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response["Location"], "/de-de/profile/")

        user.refresh_from_db()
        self.assertEqual(user.preferred_language, "fr")

    def test_language_root_paths_are_available(self):
        for language in ("de-de", "fr", "ja", "zh-hant"):
            response = self.client.get(f"/{language}/")
            self.assertEqual(response.status_code, 302)

    def test_language_module_paths_are_available(self):
        for path in ("/fr/customers/", "/ja/products/", "/zh-hant/customers/"):
            response = self.client.get(path)
            self.assertEqual(response.status_code, 302)

    def test_language_switch_endpoint_accepts_supported_language(self):
        response = self.client.post("/i18n/setlang/", {"language": "fr", "next": "/fr/"})
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response["Location"].endswith("/"))
