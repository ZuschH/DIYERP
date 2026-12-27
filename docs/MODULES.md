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

## Search contract

Modules and AddOns may register searchable records through `SearchDefinition`:

```python
from core.modules import ModuleDefinition, SearchDefinition

search_definitions=(
    SearchDefinition(
        model=StockItem,
        title_field="name",
        subtitle_fields=("sku",),
        search_fields=("name", "sku", "description"),
        tag_fields=("category",),
        url_name="inventory:detail",
        permission="inventory.view_stock",
        module_label="Inventory",
    ),
)
```

Search definitions must declare permission requirements. The framework applies permission filtering, result limits, module labels, and direct record URLs centrally.

## Shared party foundation

The `parties` app is the shared domain foundation for Contacts and Companies. It owns `Contact`, `Company`, `Address`, `Location`, and `CompanyContact` so that business AddOns do not duplicate people, organisations, or addresses.

- `Contact` represents a natural person independently of a business role.
- `Company` is an organisation container.
- `Location` belongs to a Company and owns one international `Address`.
- `CompanyContact` links a Contact to many Companies and may carry a role.
- Customer and Supplier behaviour belongs in AddOns layered on top of these records.
- Companies and Locations form a nested organization tree through parent relationships; a separate headquarters flag is intentionally not used.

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
