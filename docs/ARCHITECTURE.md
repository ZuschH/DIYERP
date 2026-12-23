# ERP Framework – Architectural Foundations

## 1. Layers

- `config/`: global Django configuration and URL entry point
- `core/`: users, roles, navigation, and shared UI components
- Business apps: self-contained modules such as `customers` and `products`
- `templates/`: shared layout and module-specific views

## 2. Modules

Each business module should be as self-contained as possible and should include at least:

```text
module/
├── models.py
├── forms.py
├── views.py
├── urls.py
├── admin.py
└── tests.py
```

Modules must not communicate through internal implementation details. Shared rules belong in `core` or in explicitly defined services.

## 3. Permissions

The first layer uses Django model permissions (`view`, `add`, `change`, `delete`) and groups. A central policy layer may later be added for price changes, location access, or record-specific rules.

## 4. Data model

- Primary keys are technical IDs.
- Business identifiers such as SKUs remain separate, unique fields.
- `created_at` and `updated_at` timestamps belong on important master-data records.
- Critical business data should preferably be deactivated or archived instead of physically deleted.

## 5. Language and UI

All visible text must be translatable. The shared layout is defined in `base.html`. Modal dialogs use Bootstrap and perform write operations through POST with CSRF protection.

## 6. Next cross-cutting topics

1. Further decouple central navigation from module permissions
2. Audit and change logging
3. Consistent validation and error presentation
4. Tenants and organizational units
5. PostgreSQL production configuration
6. Automated tests for every module
