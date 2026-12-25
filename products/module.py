from core.modules import ModuleDefinition, SearchDefinition
from .models import Product
from .dashboard import get_dashboard_status
from django.utils.translation import gettext_lazy as _

MODULE = ModuleDefinition("products", _("Products"), _("Product master data and stock"), "products:list", "products.view_product", 30, "products/", "products.urls", get_dashboard_status, "Products", "Product master data and stock", (SearchDefinition(Product, "name", ("sku",), ("name", "sku", "description"), ("category", "product_type"), "products:detail", "products.view_product"),))
