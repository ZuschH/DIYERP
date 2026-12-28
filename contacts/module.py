from core.modules import ModuleDefinition, SearchDefinition
from django.utils.translation import gettext_lazy as _
from parties.models import Contact
from .dashboard import get_dashboard_status

MODULE = ModuleDefinition("contacts", _("Contacts"), _("People and contact details"), "contacts:list", "parties.view_contact", 15, "contacts/", "contacts.urls", get_dashboard_status, source_label="Contacts", source_description="People and contact details", search_definitions=(SearchDefinition(Contact, "last_name", ("first_name",), ("first_name", "last_name", "email_addresses__email", "phone_numbers__phone"), (), "contacts:detail", "parties.view_contact", "Contacts"),))
