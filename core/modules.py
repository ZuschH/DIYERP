from dataclasses import dataclass
from importlib import import_module
from django.apps import apps
from django.conf import settings


@dataclass(frozen=True)
class ModuleDefinition:
    key: str
    label: str
    description: str
    url_name: str | None = None
    permission: str | None = None
    order: int = 100
    url_prefix: str | None = None
    urlconf: str | None = None
    status_provider: object | None = None
    source_label: str = ""
    source_description: str = ""


def get_registered_modules():
    discovered = []
    for app_config in apps.get_app_configs():
        try:
            module = import_module(f"{app_config.name}.module")
        except ModuleNotFoundError as error:
            if error.name != f"{app_config.name}.module":
                raise
            continue
        definition = getattr(module, "MODULE", None)
        if definition and definition.key not in settings.ERP_DISABLED_MODULES:
            discovered.append(definition)
    return tuple(sorted(discovered, key=lambda item: item.order))

