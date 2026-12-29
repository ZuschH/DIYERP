# User Guide

This guide covers the most important tasks in the ERP interface. It is intended for both regular users and administrators. Visible labels may differ depending on the selected language.

## 1. Sign in

1. Open the ERP address.
2. Enter your username and password.
3. If several tenants are available, select the required tenant.
4. Click **Sign in**.

The last tenant selection is retained in the browser until another tenant is selected. A user can only select tenants for which a membership has been granted.

## 2. Language and navigation

Use the language menu in the top-right corner to change the interface language. The start page and subsequent navigation are then opened using the selected language.

The breadcrumbs below the header show the complete navigation path. Click a breadcrumb to return to a higher-level page.

## 3. Dashboard and status colors

The dashboard shows modules and outstanding notifications. Where possible, a notification links directly to the affected record.

- **Red / Error:** an important required value is missing or an assignment is invalid.
- **Yellow / Review:** a value should be completed or reviewed.
- **Blue / Information:** an informational notice is available, such as an upcoming birthday.
- **Green / Complete:** the required fields for the relevant data type are present.

For companies and locations, relevant issues from child locations are propagated to the parent object and the Companies tile. This makes incomplete data visible even when the parent object itself appears complete.

## 4. Contacts

Under **Master data / Contacts**, you can search, sort, create, and edit contacts.

### Search and sort contacts

Enter a search term. The list filters automatically after a short delay. Sorting can be switched between **First, Last** and **Last, First**, as well as ascending and descending order. Click **Reset** to clear the search and restore the default sorting.

### Contact status

The list and detail view highlight missing or incomplete information. Email address, phone number, and — for employees — contact address are taken into account.

A contact is considered an **Employee** only when it is directly assigned to a Business Location belonging to the currently selected tenant. An assignment to another company or another location is not sufficient.

### Maintain contact details

In the detail view, you can add email addresses, phone numbers, and contact addresses. Mark the primary entry when multiple entries exist. A thumbnail can be uploaded when creating or editing a contact; use the crop function where available to prepare the desired image format before saving.

## 5. Companies and Locations

Under **Master data / Companies**, you manage organizations and their locations.

- A **Business Location** can be enabled as a tenant.
- A **Private Location** can be created without a company and assigned to a contact as a private address.
- Private and business locations have different required fields.
- Locations can be edited and deleted if permissions and existing assignments allow it.

The Companies list provides automatic search. Use **Collapse all** and **Expand all** to control the location tree. Relevant status issues on a location are propagated to its parent.

### Primary contact

In the company detail view, contacts can be linked with roles and locations. The star identifies the primary contact. If a Business Location requires a primary contact and none is assigned, the location and, where applicable, its parent company are marked as having an error.

## 6. Users, contacts, and tenants

Under **Master data / System / Users**, an administrator manages user accounts. A user can be linked to a Contact. The name and email address are then taken from the Contact, so duplicate fields are not required.

Under **Master data / System / Tenants**, existing Business Locations can be enabled as tenants. Tenant permissions are defined through tenant memberships. The active tenant also determines which contact assignments count as employee assignments.

## 7. System configuration

Under **Master data / System / Configuration**, administrators can edit known application parameters, including:

- database engine, host, name, and port;
- SMTP server, port, user, sender, and TLS;
- configurable local or network file locations.

An empty password field preserves the currently stored password. Use **Test email** to verify SMTP delivery. Changes to database or server parameters may require a service restart and should only be made by an administrator.

## 8. Passwords

New passwords must be at least twelve characters long and contain at least one number, one lowercase letter, one uppercase letter, and one special character. Whitespace and control characters are not allowed. When editing an existing user, the password field may remain empty; the existing password is then preserved.

Password reset requires a reachable default email address on the user or on the linked Contact.

## 9. Translation mode

**Translation mode** displays the translation context of a static interface element. For translatable text, you can edit and save a suggested translation.

Dynamic data such as names, addresses, email addresses, phone numbers, IDs, and status messages are not interface labels and are therefore not translated. Aggregated status messages are explicitly blocked. Dropdown values can be translated when they are defined as fixed interface options.

## 10. Administrator notes

After updating the server:

```bash
git pull --ff-only
.venv/bin/python manage.py migrate
.venv/bin/python manage.py collectstatic --noinput
systemctl restart erp-framework.service
```

Afterwards, briefly verify sign-in, tenant selection, Contacts, Companies, system configuration, and translation mode. If static files appear outdated, reload the page without the browser cache.
