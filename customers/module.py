from core.modules import ModuleDefinition
from django.utils.translation import gettext_lazy as _

MODULE = ModuleDefinition("customers", _("Customers"), _("Customer master data and contacts"), "customers:list", "customers.view_customer", 20, "customers/", "customers.urls", source_label="Customers", source_description="Customer master data and contacts")
