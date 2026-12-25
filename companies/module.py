from core.modules import ModuleDefinition, SearchDefinition
from django.utils.translation import gettext_lazy as _
from parties.models import Company

MODULE = ModuleDefinition("companies", _("Companies"), _("Organisations, locations and addresses"), "companies:list", "parties.view_company", 16, "companies/", "companies.urls", source_label="Companies", source_description="Organisations, locations and addresses", search_definitions=(SearchDefinition(Company, "name", ("legal_name",), ("name", "legal_name", "notes"), (), "companies:detail", "parties.view_company", "Companies"),))
