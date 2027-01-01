from django.utils.translation import gettext_lazy as _
from core.modules import ModuleDefinition, SearchDefinition
from .models import ManagedDocument

MODULE = ModuleDefinition("documents", _("Documents"), _("Central document management"), "documents:list", "documents.view_manageddocument", 35, "documents/", "documents.urls", source_label="Documents", source_description="Central document management", search_definitions=(SearchDefinition(ManagedDocument, "name", ("version",), ("name", "description", "detected_extension", "technical_type"), ("category", "status"), "documents:detail", "documents.view_manageddocument", "Documents"),))
