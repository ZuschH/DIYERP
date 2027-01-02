from decimal import Decimal
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils.translation import gettext_lazy as _
from django.utils.formats import number_format
from django.core.exceptions import ValidationError
from django.db import transaction
from parties.models import Location


class Product(models.Model):
    class ProductType(models.TextChoices):
        STOCK = "stock", "Stock item"
        SERVICE = "service", "Service"
        BUNDLE = "bundle", "Bundle"
    class Unit(models.TextChoices):
        PIECE = "piece", "Piece"
        HOUR = "hour", "Hour"
        KILOGRAM = "kg", "Kilogram"
        LITER = "liter", "Liter"
    sku = models.CharField("SKU", max_length=50, unique=True)
    article = models.ForeignKey("Article", null=True, blank=True, on_delete=models.PROTECT, related_name="products")
    name = models.CharField("Name", max_length=200)
    product_type = models.CharField("Product type", max_length=20, choices=ProductType.choices, default=ProductType.STOCK)
    unit = models.CharField("Unit", max_length=20, choices=Unit.choices, default=Unit.PIECE)
    category = models.CharField("Category", max_length=100, blank=True)
    description = models.TextField("Description", blank=True)
    price = models.DecimalField("Price", max_digits=12, decimal_places=2, default=Decimal("0.00"), validators=[MinValueValidator(Decimal("0.00"))])
    stock_quantity = models.DecimalField("Stock", max_digits=12, decimal_places=3, default=Decimal("0.000"), validators=[MinValueValidator(Decimal("0.000"))])
    minimum_stock = models.DecimalField("Minimum stock", max_digits=12, decimal_places=3, default=Decimal("0.000"), validators=[MinValueValidator(Decimal("0.000"))])
    tax_rate = models.DecimalField("Tax rate (%)", max_digits=5, decimal_places=2, default=Decimal("19.00"), validators=[MinValueValidator(Decimal("0.00")), MaxValueValidator(Decimal("100.00"))])
    is_active = models.BooleanField("Active", default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def clean(self):
        super().clean()
        if self.article_id and not self.article.is_ready_for_use:
            raise ValidationError({"article": _("A product must reference an article that is ready for use.")})

    class Meta:
        ordering = ["sku"]
        verbose_name = _("Product")
        verbose_name_plural = _("Products")

    def __str__(self):
        return f"{self.sku} – {self.name}"

    @property
    def stock_status_css(self):
        if self.product_type == self.ProductType.STOCK and self.stock_quantity == 0:
            return "danger"
        if self.product_type == self.ProductType.STOCK and self.stock_quantity < self.minimum_stock:
            return "warning"
        return ""

    @staticmethod
    def format_quantity(value):
        text = format(value, "f").rstrip("0").rstrip(".") or "0"
        decimal_value = Decimal(text)
        decimal_places = len(text.partition(".")[2])
        return number_format(decimal_value, decimal_pos=decimal_places, use_l10n=True, force_grouping=True)

    @property
    def formatted_stock_quantity(self):
        return self.format_quantity(self.stock_quantity)

    @property
    def formatted_minimum_stock(self):
        return self.format_quantity(self.minimum_stock)

    @property
    def formatted_price(self):
        return number_format(self.price, decimal_pos=2, use_l10n=True, force_grouping=True)

    @property
    def formatted_tax_rate(self):
        text = format(self.tax_rate, "f").rstrip("0").rstrip(".") or "0"
        return number_format(Decimal(text), decimal_pos=len(text.partition(".")[2]), use_l10n=True, force_grouping=True)


class ArticleNumberSequence(models.Model):
    key = models.CharField(max_length=20, unique=True, default="article")
    next_value = models.PositiveBigIntegerField(default=1)


class Article(models.Model):
    class Kind(models.TextChoices):
        COMPONENT = "component", "Component"
        ASSEMBLY = "assembly", "Assembly"

    class ProcurementType(models.TextChoices):
        PURCHASED = "purchased", "Purchased part"
        PURCHASED_REWORK = "purchased_rework", "Purchased part with rework"
        MANUFACTURED = "manufactured", "Manufactured item"

    class Lifecycle(models.TextChoices):
        DRAFT = "draft", "Draft"
        REVIEW = "review", "Review"
        RELEASED = "released", "Released"
        BLOCKED = "blocked", "Blocked"

    number = models.CharField(max_length=30, unique=True, editable=False)
    revision = models.CharField(max_length=20, default="A")
    name = models.CharField(max_length=200)
    thumbnail = models.ImageField(upload_to="articles/thumbnails/", blank=True)
    kind = models.CharField(max_length=20, choices=Kind.choices, default=Kind.COMPONENT)
    procurement_type = models.CharField(max_length=30, choices=ProcurementType.choices, default=ProcurementType.PURCHASED)
    parent = models.ForeignKey("self", null=True, blank=True, on_delete=models.PROTECT, related_name="children")
    description = models.TextField(blank=True)
    sales_category = models.CharField("Sales category", max_length=100, blank=True)
    sales_unit = models.CharField("Sales unit", max_length=20, choices=Product.Unit.choices, default=Product.Unit.PIECE)
    sales_price = models.DecimalField("Base sales price", max_digits=12, decimal_places=2, default=Decimal("0.00"), validators=[MinValueValidator(Decimal("0.00"))])
    sales_tax_rate = models.DecimalField("Sales tax rate (%)", max_digits=5, decimal_places=2, default=Decimal("19.00"), validators=[MinValueValidator(Decimal("0.00")), MaxValueValidator(Decimal("100.00"))])
    standard_reference = models.CharField(max_length=200, blank=True)
    technical_documentation = models.CharField(max_length=500, blank=True)
    design_documentation = models.CharField(max_length=500, blank=True)
    documentation_approved = models.BooleanField(default=False)
    lifecycle = models.CharField(max_length=20, choices=Lifecycle.choices, default=Lifecycle.DRAFT)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["number"]
        permissions = [("release_article", "Can release article")]

    def __str__(self):
        return f"{self.number} – {self.name}"

    @property
    def documentation_complete(self):
        return self.documentation_approved and bool(self.standard_reference or self.technical_documentation or self.design_documentation or self.documents.filter(approved=True).exists())

    @property
    def is_ready_for_use(self):
        documented = self.lifecycle == self.Lifecycle.RELEASED and self.documentation_complete
        if not documented:
            return False
        if self.kind == self.Kind.ASSEMBLY:
            components = self.bill_of_materials.select_related("component").all()
            return components.exists() and all(line.component.is_ready_for_use for line in components)
        return True

    def clean(self):
        super().clean()
        if self.pk and self.parent_id == self.pk:
            raise ValidationError({"parent": _("An article cannot be its own parent.")})
        ancestor = self.parent
        while ancestor:
            if ancestor.pk == self.pk:
                raise ValidationError({"parent": _("Article hierarchies must not contain cycles.")})
            ancestor = ancestor.parent
        if self.parent and self.parent.kind != self.Kind.ASSEMBLY:
            raise ValidationError({"parent": _("Only an assembly can contain child articles.")})

    def save(self, *args, **kwargs):
        if not self.number:
            with transaction.atomic():
                sequence, _ = ArticleNumberSequence.objects.select_for_update().get_or_create(key="article")
                value = sequence.next_value
                sequence.next_value = value + 1
                sequence.save(update_fields=["next_value"])
                self.number = f"ART-{value:08d}"
                return super().save(*args, **kwargs)
        return super().save(*args, **kwargs)

    def tenant_production_status(self, tenant):
        if not tenant:
            return None
        if self.procurement_type == self.ProcurementType.MANUFACTURED:
            return tenant.can_manufacture
        if self.procurement_type == self.ProcurementType.PURCHASED_REWORK:
            return tenant.can_rework and any(supplier.available_for_tenant(tenant) for supplier in self.suppliers.all())
        return None

    def tenant_supply_status(self, tenant):
        if self.procurement_type == self.ProcurementType.PURCHASED:
            return any(supplier.available_for_tenant(tenant) for supplier in self.suppliers.all())
        return self.tenant_production_status(tenant)


class ArticleSupplier(models.Model):
    article = models.ForeignKey(Article, on_delete=models.CASCADE, related_name="suppliers")
    supplier = models.ForeignKey(Location, on_delete=models.PROTECT, related_name="supplied_articles")
    supplier_article_number = models.CharField(max_length=100, blank=True)
    is_preferred = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    authorized_tenants = models.ManyToManyField(Location, blank=True, related_name="tenant_supplier_articles")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-is_preferred", "supplier__name"]
        constraints = [
            models.UniqueConstraint(fields=["article", "supplier"], name="unique_article_supplier"),
            models.UniqueConstraint(fields=["article"], condition=models.Q(is_preferred=True), name="one_preferred_supplier_per_article"),
        ]

    def clean(self):
        super().clean()
        if self.supplier_id and not self.supplier.is_supplier:
            raise ValidationError({"supplier": _("The selected location is not marked as a supplier.")})

    def __str__(self):
        return f"{self.article.number} – {self.supplier.name}"

    def available_for_tenant(self, tenant):
        if not self.is_active:
            return False
        if not tenant:
            return True
        allowed = self.authorized_tenants.all()
        return not allowed.exists() or allowed.filter(pk=tenant.pk).exists()


class ArticleComponent(models.Model):
    assembly = models.ForeignKey(Article, on_delete=models.CASCADE, related_name="bill_of_materials")
    component = models.ForeignKey(Article, on_delete=models.PROTECT, related_name="used_in_assemblies")
    quantity = models.DecimalField(max_digits=14, decimal_places=4, validators=[MinValueValidator(Decimal("0.0001"))])
    position = models.CharField(max_length=40, blank=True)

    class Meta:
        ordering = ["position", "component__number"]
        constraints = [models.UniqueConstraint(fields=["assembly", "component"], name="unique_article_component")]

    def clean(self):
        super().clean()
        if self.assembly_id == self.component_id:
            raise ValidationError({"component": _("An assembly cannot contain itself.")})
        if self.assembly_id and self.assembly.kind != Article.Kind.ASSEMBLY:
            raise ValidationError({"assembly": _("Only an assembly can have components.")})


class ArticleDocument(models.Model):
    class DocumentType(models.TextChoices):
        STANDARD = "standard", "Standard"
        TECHNICAL = "technical", "Technical documentation"
        DESIGN = "design", "Design documentation"

    article = models.ForeignKey(Article, on_delete=models.CASCADE, related_name="documents")
    document_type = models.CharField(max_length=20, choices=DocumentType.choices)
    file = models.FileField(upload_to="articles/documents/")
    approved = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["document_type", "file"]
        permissions = [("approve_articledocument", "Can approve article document")]

