from .modules import ModuleDefinition
from django.utils.translation import gettext_lazy as _
from .dashboard import get_translation_review_status

MODULE = ModuleDefinition("core", _("System"), _("Users, roles and system settings"), "system-overview", None, 10, status_provider=get_translation_review_status, source_label="System", source_description="Users, roles and system settings")
