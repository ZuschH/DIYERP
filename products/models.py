from decimal import Decimal
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils.translation import gettext_lazy as _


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
        text = format(value, "f").rstrip("0").rstrip(".")
        return text or "0"

    @property
    def formatted_stock_quantity(self):
        return self.format_quantity(self.stock_quantity)

    @property
    def formatted_minimum_stock(self):
        return self.format_quantity(self.minimum_stock)

