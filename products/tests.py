from decimal import Decimal
from types import SimpleNamespace
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils.translation import override
from django.urls import reverse
from core.models import AuditLog
from .models import Article, ArticleComponent, ArticleDocument, Product
from .forms import ProductForm
from parties.models import Address, Location


class ProductViewsTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username="warehouse", password="secret123")
        self.user.user_permissions.set(Permission.objects.filter(content_type__app_label="products"))
        self.client.login(username="warehouse", password="secret123")

    def test_product_can_be_created_and_is_audited(self):
        response = self.client.post(reverse("products:create"), {"sku": "A-100", "name": "Testartikel", "product_type": "stock", "unit": "piece", "price": "12.50", "stock_quantity": "4", "minimum_stock": "1", "tax_rate": "19", "is_active": "on"})
        self.assertRedirects(response, reverse("products:list"))
        product = Product.objects.get(sku="A-100")
        self.assertEqual(product.price, Decimal("12.50"))
        self.assertTrue(AuditLog.objects.filter(action="create", object_id=str(product.pk)).exists())

    def test_product_number_formatting_removes_only_trailing_zeroes(self):
        product = Product.objects.create(sku="FMT-100", name="Formatting", stock_quantity=Decimal("1.000"), minimum_stock=Decimal("2.500"), price=Decimal("1234.50"), tax_rate=Decimal("19.00"))
        self.assertEqual(product.formatted_stock_quantity, "1")
        self.assertEqual(product.formatted_minimum_stock, "2.5")
        self.assertTrue(product.formatted_price)
        self.assertEqual(product.formatted_tax_rate, "19")

    def test_product_form_prefills_article_commercial_data(self):
        article = Article.objects.create(name="Basisartikel", sales_category="Controls", sales_unit="piece", sales_price=Decimal("42.50"), sales_tax_rate=Decimal("7.00"))
        product = Product(article=article, sku="PREFILL-100")
        form = ProductForm(instance=product)
        self.assertEqual(form.initial["name"], "Basisartikel")
        self.assertEqual(form.initial["category"], "Controls")
        self.assertEqual(form.initial["price"], Decimal("42.50"))

    def test_global_search_returns_product_detail_link(self):
        product = Product.objects.create(sku="SEARCH-100", name="Search Widget", stock_quantity=2, minimum_stock=1)
        response = self.client.get(reverse("global-search"), {"q": "SEARCH-100"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["results"][0]["title"], "Search Widget")
        self.assertEqual(response.json()["results"][0]["url"], reverse("products:detail", args=[product.pk]))

    def test_tax_rate_above_100_is_rejected(self):
        response = self.client.post(reverse("products:create"), {"sku": "A-101", "name": "Ungültig", "product_type": "stock", "unit": "piece", "price": "1", "stock_quantity": "0", "minimum_stock": "0", "tax_rate": "101", "is_active": "on"})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Product.objects.filter(sku="A-101").exists())

    def test_low_stock_is_reported_on_dashboard(self):
        Product.objects.create(sku="A-102", name="Kritischer Artikel", stock_quantity=1, minimum_stock=5)
        with override("en"):
            response = self.client.get(reverse("dashboard"))
        self.assertContains(response, "Review required")
        self.assertContains(response, "1 products are below minimum stock.")

    def test_empty_stock_is_reported_as_error(self):
        Product.objects.create(sku="A-103", name="Nicht verfügbar", stock_quantity=0, minimum_stock=5)
        with override("en"):
            response = self.client.get(reverse("dashboard"))
        self.assertContains(response, "Error")
        self.assertContains(response, "1 active products are out of stock.")

    def test_missing_supplier_is_reported_separately_on_dashboard(self):
        Article.objects.create(name="Unassigned purchase", lifecycle=Article.Lifecycle.RELEASED, documentation_approved=True, standard_reference="ISO 1")
        with override("en"):
            response = self.client.get(reverse("dashboard"))
        self.assertContains(response, "active articles have no active supplier assigned")

    def test_articles_receive_readable_unique_numbers(self):
        first = Article.objects.create(name="Housing")
        second = Article.objects.create(name="Bracket")
        self.assertEqual(first.number, "ART-00000001")
        self.assertEqual(second.number, "ART-00000002")

    def test_manufactured_article_uses_tenant_manufacturing_capability(self):
        article = Article.objects.create(name="Manufactured", procurement_type=Article.ProcurementType.MANUFACTURED)
        self.assertTrue(article.tenant_production_status(SimpleNamespace(can_manufacture=True, can_rework=False)))
        self.assertFalse(article.tenant_production_status(SimpleNamespace(can_manufacture=False, can_rework=True)))

    def test_rework_article_requires_tenant_rework_capability(self):
        article = Article.objects.create(name="Rework", procurement_type=Article.ProcurementType.PURCHASED_REWORK)
        self.assertFalse(article.tenant_production_status(SimpleNamespace(can_manufacture=True, can_rework=True)))

    def test_article_supplier_is_unique_and_only_one_can_be_preferred(self):
        from .models import ArticleSupplier
        article = Article.objects.create(name="Sourced")
        address = Address.objects.create(address_line1="Supplier street", postal_code="12345", country_code="DE")
        supplier = Location.objects.create(name="Supplier site", address=address, is_supplier=True)
        ArticleSupplier.objects.create(article=article, supplier=supplier, is_preferred=True)
        duplicate = ArticleSupplier(article=article, supplier=supplier, is_preferred=False)
        with self.assertRaises(ValidationError):
            duplicate.full_clean()

    def test_only_assemblies_can_have_children(self):
        component = Article.objects.create(name="Screw")
        child = Article(name="Washer", parent=component)
        with self.assertRaises(ValidationError):
            child.full_clean()

    def test_released_article_requires_approved_documentation(self):
        article = Article.objects.create(name="Released housing", lifecycle=Article.Lifecycle.RELEASED, documentation_approved=True, standard_reference="ISO 1234")
        self.assertTrue(article.is_ready_for_use)
        article.documentation_approved = False
        self.assertFalse(article.is_ready_for_use)

    def test_assembly_is_not_ready_until_all_components_are_ready(self):
        component = Article.objects.create(name="Ready component", lifecycle=Article.Lifecycle.RELEASED, documentation_approved=True, standard_reference="ISO 1")
        assembly = Article.objects.create(name="Ready assembly", kind=Article.Kind.ASSEMBLY, lifecycle=Article.Lifecycle.RELEASED, documentation_approved=True, standard_reference="ISO 2")
        ArticleComponent.objects.create(assembly=assembly, component=component, quantity=Decimal("1"))
        self.assertTrue(assembly.is_ready_for_use)
        component.documentation_approved = False
        component.save(update_fields=["documentation_approved"])
        self.assertFalse(assembly.is_ready_for_use)

    def test_article_list_and_create_are_available(self):
        response = self.client.get(reverse("products:articles"))
        self.assertEqual(response.status_code, 200)
        response = self.client.post(reverse("products:article-create"), {"name": "New article", "kind": "component", "procurement_type": "purchased", "lifecycle": "draft", "is_active": "on"})
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Article.objects.filter(name="New article", number="ART-00000001").exists())

    def test_release_requires_release_permission(self):
        self.user.user_permissions.remove(Permission.objects.get(content_type__app_label="products", codename="release_article"))
        response = self.client.post(reverse("products:article-create"), {"name": "Unreleased", "kind": "component", "procurement_type": "purchased", "lifecycle": "released", "standard_reference": "ISO 1", "documentation_approved": "on", "is_active": "on"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Only an authorized user can release an article.")

    def test_release_action_releases_complete_article(self):
        article = Article.objects.create(name="Releasable", lifecycle=Article.Lifecycle.REVIEW, documentation_approved=True, standard_reference="ISO 10")
        response = self.client.post(reverse("products:article-release", args=[article.pk]))
        self.assertRedirects(response, reverse("products:article-detail", args=[article.pk]))
        article.refresh_from_db()
        self.assertEqual(article.lifecycle, Article.Lifecycle.RELEASED)

    def test_release_action_blocks_incomplete_article(self):
        article = Article.objects.create(name="Incomplete", lifecycle=Article.Lifecycle.REVIEW)
        response = self.client.post(reverse("products:article-release", args=[article.pk]))
        self.assertRedirects(response, reverse("products:article-detail", args=[article.pk]))
        article.refresh_from_db()
        self.assertEqual(article.lifecycle, Article.Lifecycle.REVIEW)

    def test_article_can_be_deleted(self):
        article = Article.objects.create(name="Disposable")
        response = self.client.post(reverse("products:article-delete", args=[article.pk]))
        self.assertRedirects(response, reverse("products:articles"))
        self.assertFalse(Article.objects.filter(pk=article.pk).exists())

    def test_article_revision_defaults_to_a(self):
        article = Article.objects.create(name="Revision article")
        self.assertEqual(article.revision, "A")

    def test_released_article_cannot_be_deleted(self):
        article = Article.objects.create(name="Protected article", lifecycle=Article.Lifecycle.RELEASED)
        response = self.client.post(reverse("products:article-delete", args=[article.pk]))
        self.assertRedirects(response, reverse("products:article-detail", args=[article.pk]))
        self.assertTrue(Article.objects.filter(pk=article.pk).exists())

    def test_released_article_requires_review_before_editing(self):
        article = Article.objects.create(name="Locked article", lifecycle=Article.Lifecycle.RELEASED)
        response = self.client.post(reverse("products:article-edit", args=[article.pk]), {"name": "Changed", "kind": "component", "procurement_type": "purchased", "lifecycle": "released", "is_active": "on"})
        self.assertContains(response, "must be moved back to review")
        article.refresh_from_db()
        self.assertEqual(article.name, "Locked article")

    def test_released_assembly_bom_cannot_be_changed(self):
        assembly = Article.objects.create(name="Locked assembly", kind=Article.Kind.ASSEMBLY, lifecycle=Article.Lifecycle.RELEASED)
        component = Article.objects.create(name="Component")
        response = self.client.post(reverse("products:article-component-create", args=[assembly.pk]), {"component": component.pk, "quantity": "1"})
        self.assertRedirects(response, reverse("products:article-detail", args=[assembly.pk]))
        self.assertFalse(ArticleComponent.objects.filter(assembly=assembly).exists())

    def test_article_used_in_bom_cannot_be_deleted(self):
        assembly = Article.objects.create(name="Assembly", kind=Article.Kind.ASSEMBLY)
        component = Article.objects.create(name="Referenced component")
        ArticleComponent.objects.create(assembly=assembly, component=component, quantity=1)
        response = self.client.post(reverse("products:article-delete", args=[component.pk]))
        self.assertRedirects(response, reverse("products:article-detail", args=[component.pk]))
        self.assertTrue(Article.objects.filter(pk=component.pk).exists())

    def test_approved_article_document_completes_documentation(self):
        article = Article.objects.create(name="Documented", lifecycle=Article.Lifecycle.RELEASED, documentation_approved=True)
        self.assertFalse(article.documentation_complete)
        ArticleDocument.objects.create(article=article, document_type=ArticleDocument.DocumentType.TECHNICAL, file="articles/documents/spec.pdf", approved=True)
        self.assertTrue(article.documentation_complete)

    def test_article_document_can_be_uploaded_through_ui(self):
        article = Article.objects.create(name="Upload target")
        upload = SimpleUploadedFile("spec.pdf", b"test document", content_type="application/pdf")
        response = self.client.post(reverse("products:article-document-create", args=[article.pk]), {"document_type": "technical", "approved": "on", "file": upload})
        self.assertRedirects(response, reverse("products:article-detail", args=[article.pk]))
        document = ArticleDocument.objects.get(article=article)
        self.assertTrue(document.approved)
        self.assertTrue(document.file.name.endswith(".pdf"))

    def test_article_document_can_be_deleted_through_ui(self):
        article = Article.objects.create(name="Delete target")
        document = ArticleDocument.objects.create(
            article=article,
            document_type=ArticleDocument.DocumentType.TECHNICAL,
            file="articles/documents/delete.pdf",
        )
        response = self.client.post(reverse("products:article-document-delete", args=[document.pk]))
        self.assertRedirects(response, reverse("products:article-detail", args=[article.pk]))
        self.assertFalse(ArticleDocument.objects.filter(pk=document.pk).exists())

    def test_editing_document_file_resets_approval(self):
        article = Article.objects.create(name="Edit document")
        document = ArticleDocument.objects.create(
            article=article,
            document_type=ArticleDocument.DocumentType.TECHNICAL,
            file="articles/documents/old.pdf",
            approved=True,
        )
        upload = SimpleUploadedFile("new.pdf", b"new document", content_type="application/pdf")
        response = self.client.post(
            reverse("products:article-document-edit", args=[document.pk]),
            {"document_type": "design", "file": upload},
        )
        self.assertRedirects(response, reverse("products:article-detail", args=[article.pk]))
        document.refresh_from_db()
        self.assertEqual(document.document_type, ArticleDocument.DocumentType.DESIGN)
        self.assertFalse(document.approved)

    def test_product_can_reference_article_basis(self):
        article = Article.objects.create(name="Product basis", lifecycle=Article.Lifecycle.RELEASED, documentation_approved=True, standard_reference="ISO 20")
        product = Product.objects.create(sku="BASIS-1", name="Sellable item", article=article)
        self.assertEqual(product.article, article)

    def test_product_list_searches_article_basis(self):
        article = Article.objects.create(name="Precision housing")
        Product.objects.create(sku="SELL-1", name="Finished item", article=article)
        response = self.client.get(reverse("products:list"), {"q": article.number})
        self.assertContains(response, "Finished item")
        self.assertContains(response, reverse("products:article-detail", args=[article.pk]))

    def test_product_rejects_unreleased_article_basis(self):
        article = Article.objects.create(name="Unreleased basis")
        product = Product(sku="BASIS-2", name="Invalid item", article=article)
        with self.assertRaises(ValidationError):
            product.full_clean()

    def test_assembly_component_has_quantity_and_rejects_self_reference(self):
        assembly = Article.objects.create(name="Assembly", kind=Article.Kind.ASSEMBLY)
        component = Article.objects.create(name="Component")
        line = ArticleComponent.objects.create(assembly=assembly, component=component, quantity=Decimal("2.5000"), position="10")
        self.assertEqual(line.quantity, Decimal("2.5000"))
        invalid = ArticleComponent(assembly=assembly, component=assembly, quantity="1")
        with self.assertRaises(ValidationError):
            invalid.full_clean()

    def test_bill_of_materials_can_be_added_through_ui(self):
        assembly = Article.objects.create(name="UI assembly", kind=Article.Kind.ASSEMBLY)
        component = Article.objects.create(name="UI component")
        response = self.client.post(reverse("products:article-component-create", args=[assembly.pk]), {"component": component.pk, "quantity": "3.0000", "position": "20"})
        self.assertRedirects(response, reverse("products:article-detail", args=[assembly.pk]))
        self.assertTrue(assembly.bill_of_materials.filter(component=component, quantity=Decimal("3.0000")).exists())
