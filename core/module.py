from .modules import ModuleDefinition
from django.utils.translation import gettext_lazy as _

MODULE = ModuleDefinition("core", _("System"), _("Users, roles and system settings"), "system-overview", None, 10)
