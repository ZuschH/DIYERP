from core.modules import ModuleDefinition, SearchDefinition
from .models import Customer
from django.utils.translation import gettext_lazy as _

MODULE = ModuleDefinition("customers", _("Customers"), _("Customer master data and contacts"), "customers:list", "customers.view_customer", 20, "customers/", "customers.urls", source_label="Customers", source_description="Customer master data and contacts", search_definitions=(SearchDefinition(Customer, "company_name", ("contact_name", "email"), ("company_name", "contact_name", "email", "phone", "notes"), (), "customers:detail", "customers.view_customer"),))
