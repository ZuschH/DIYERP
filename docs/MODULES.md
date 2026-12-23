# Module Contract

An ERP module is a self-contained Django app. In addition to the usual Django files, it provides a `module.py` file:

```python
from core.modules import ModuleDefinition

MODULE = ModuleDefinition(
    key="inventory",
    label="Inventory",
    description="Stock levels and inventory movements",
    url_name="inventory:list",
    permission="inventory.view_stock",
    order=40,
)
```

## Required components

- `apps.py` with its own `AppConfig`
- `models.py` and migrations
- `urls.py`
- `views.py` and templates
- `module.py` with exactly one `MODULE` definition
- `admin.py` when master data should be managed through the admin interface
- `tests.py` for business and security rules

## Rules

- A module must not import internal implementation details from another business module.
- Shared functionality belongs in `core` or in explicitly defined services.
- Write operations must enforce permissions and create audit records where applicable.
- Visible text must be translatable.
- Business data changes require tests.

Automatic registration provides the foundation for future automatic URL, menu, and permission registration.

## Disabling modules

A module can be temporarily disabled through the environment:

```env
ERP_DISABLED_MODULES=inventory,accounting
```

Disabled modules are not registered, do not appear in navigation, and are not automatically included in URL routing. The app and its migrations remain in the project and can be enabled again later.
