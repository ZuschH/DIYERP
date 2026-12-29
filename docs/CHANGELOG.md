# Changelog

## 1.0.1 — 2026-12-29

Maintenance release following the 1.0.0 feature freeze.

### Included

- MIT license and package license metadata.
- Debian package builder and Manjaro installation script.
- Expanded deployment security checklist.
- User guide and release documentation.
- CI checks for dependencies, migrations, and static assets.

## 1.0.0 — 2026-12-29

First feature-freeze release of the ERP Framework.

### Included

- Contacts with email addresses, phone numbers, contact addresses, thumbnails, status indicators, filtering, and sorting.
- Companies and hierarchical Business or Private Locations.
- Primary contact assignments and propagated Company or Location status.
- Tenant activation through Business Locations and user-specific tenant memberships.
- User-to-Contact linking and Contact-based password reset delivery.
- Configurable database, SMTP, and file-storage parameters.
- Password policy validation and user management.
- Translation mode with protection for dynamic data and support for fixed dropdown options.
- OpenStreetMap and Leaflet preparation without a proprietary provider dependency.
- Dashboard status aggregation and documentation support.

### Verification

- Django system check passes.
- Migration check reports no pending model changes.
- Complete test suite passes.
- Static assets can be collected with `collectstatic`.

