from core.modules import ModuleDefinition, SearchDefinition
from django.utils.translation import gettext_lazy as _
from parties.models import Contact

MODULE = ModuleDefinition("contacts", _("Contacts"), _("People and contact details"), "contacts:list", "parties.view_contact", 15, "contacts/", "contacts.urls", source_label="Contacts", source_description="People and contact details", search_definitions=(SearchDefinition(Contact, "last_name", ("first_name", "email"), ("first_name", "last_name", "email", "phone"), (), "contacts:detail", "parties.view_contact", "Contacts"),))
