from django.utils.translation import gettext_lazy as _
from core.modules import ModuleDefinition

MODULE = ModuleDefinition("documents", _("Documents"), _("Central document management"), "documents:list", "documents.view_manageddocument", 35, "documents/", "documents.urls", source_label="Documents", source_description="Central document management")
