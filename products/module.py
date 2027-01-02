from core.modules import ModuleDefinition, SearchDefinition
from .dashboard import get_dashboard_status
from .models import Article
from django.utils.translation import gettext_lazy as _

MODULE = ModuleDefinition("products", _("Articles"), _("Article master data and technical specifications"), "products:articles", "products.view_article", 30, "products/", "products.urls", get_dashboard_status, "Articles", "Article master data and technical specifications", (SearchDefinition(Article, "name", ("number",), ("name", "number", "description", "standard_reference"), ("kind", "procurement_type", "lifecycle"), "products:article-detail", "products.view_article", "Articles"),))
