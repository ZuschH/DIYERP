from core.modules import ModuleDefinition, SearchDefinition
from django.utils.translation import gettext_lazy as _
from parties.models import Company, Location
from .dashboard import get_dashboard_status

MODULE = ModuleDefinition("companies", _("Companies"), _("Organisations, locations and addresses"), "companies:list", "parties.view_company", 16, "companies/", "companies.urls", get_dashboard_status, source_label="Companies", source_description="Organisations, locations and addresses", search_definitions=(
    SearchDefinition(Company, "name", (), ("name", "notes"), (), "companies:detail", "parties.view_company", "Companies"),
    SearchDefinition(Location, "name", (), ("name", "legal_name", "address__locality", "address__postal_code", "address__administrative_area"), (), "companies:location-detail", "parties.view_location", "Companies"),
))
