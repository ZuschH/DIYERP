from core.modules import ModuleDefinition, SearchDefinition
from .dashboard import get_dashboard_status
from .models import Article, Product
from django.utils.translation import gettext_lazy as _

MODULE = ModuleDefinition("products", _("Articles"), _("Article master data, products, and stock"), "products:articles", "products.view_article", 30, "products/", "products.urls", get_dashboard_status, "Articles", "Article master data, products, and stock", (SearchDefinition(Article, "name", ("number",), ("name", "number", "description", "standard_reference"), ("kind", "procurement_type", "lifecycle"), "products:article-detail", "products.view_article", "Articles"), SearchDefinition(Product, "name", ("sku",), ("name", "sku", "description"), ("category", "product_type"), "products:detail", "products.view_product", "Products")))
