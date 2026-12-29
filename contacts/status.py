from datetime import date, timedelta
from django.utils import timezone

def contact_is_employee(contact):
    return (
        contact.location_links.filter(location__address_type="business").exists()
        or contact.company_links.filter(company__locations__address_type="business").exists()
    )

def contact_status(contact):
    has_email = contact.email_addresses.exists()
    has_phone = contact.phone_numbers.exists()
    if not has_email or not has_phone:
        return "danger"
    is_employee = contact_is_employee(contact)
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
