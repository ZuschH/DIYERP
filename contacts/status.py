from datetime import date, timedelta
from django.utils import timezone

def contact_is_employee(contact, tenant_location_id=None):
    if not tenant_location_id:
        return False
    links = contact.location_links.filter(location__address_type="business")
    links = links.filter(location_id=tenant_location_id)
    return links.exists()

def contact_status(contact, tenant_location_id=None):
    has_email = contact.email_addresses.exists()
    has_phone = contact.phone_numbers.exists()
    if not has_email or not has_phone:
        return "danger"
    is_employee = contact_is_employee(contact, tenant_location_id)
    if is_employee and not contact.contact_addresses.exists():
        return "warning"
    if contact.birthday:
        today = timezone.localdate()
        try:
            birthday = contact.birthday.replace(year=today.year)
        except ValueError:
            birthday = date(today.year, 2, 28)
        if today <= birthday <= today + timedelta(days=30):
            return "info"
    return ""
