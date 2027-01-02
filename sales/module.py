from django.utils.translation import gettext_lazy as _
from core.modules import ModuleDefinition, SearchDefinition
from products.models import Product

MODULE = ModuleDefinition(
    "sales",
    _("Products"),
    _("Sales products and commercial operations"),
    "products:list",
    "products.view_product",
    40,
    source_label="Products",
    source_description="Sales products and commercial operations",
    search_definitions=(SearchDefinition(Product, "name", ("sku",), ("name", "sku", "description"), ("category", "product_type"), "products:detail", "products.view_product", "Products"),),
)
