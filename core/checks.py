from django.core.checks import Error, register
from .modules import get_registered_modules


@register()
def module_registry_check(app_configs, **kwargs):
    errors = []
    modules = get_registered_modules()
    keys = [module.key for module in modules]
    for module in modules:
        if not module.key or not module.label:
            errors.append(Error("Jedes ERP-Modul benötigt key und label.", id="erp.E001"))
        if bool(module.url_prefix) != bool(module.urlconf):
            errors.append(Error(f"Modul '{module.key}' benötigt url_prefix und urlconf gemeinsam.", id="erp.E002"))
    duplicates = {key for key in keys if keys.count(key) > 1}
    for key in duplicates:
        errors.append(Error(f"Modulschlüssel '{key}' ist doppelt registriert.", id="erp.E003"))
    return errors
