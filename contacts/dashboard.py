from datetime import date, timedelta

from django.urls import reverse
from django.utils import timezone

from core.dashboard import DashboardSeverity, DashboardStatus, OK_STATUS
from parties.models import Contact


def get_dashboard_status(user, tenant_location_id=None):
    contacts = Contact.objects.all()
    missing_channels = contacts.filter(email_addresses__isnull=True).union(contacts.filter(phone_numbers__isnull=True)).count()
    address_filter = {"location_links__location__address_type": "business", "contact_addresses__isnull": True}
    if tenant_location_id:
        address_filter["location_links__location_id"] = tenant_location_id
    missing_addresses = contacts.filter(**address_filter).distinct().count()
    today = timezone.localdate()
    horizon = today + timedelta(days=30)
    birthday_count = 0
    for birthday in contacts.exclude(birthday__isnull=True).values_list("birthday", flat=True):
        try:
            occurrence = birthday.replace(year=today.year)
        except ValueError:
            occurrence = date(today.year, 2, 28)
        if today <= occurrence <= horizon:
            birthday_count += 1
    if missing_channels:
        return DashboardStatus(DashboardSeverity.ERROR, "Contacts incomplete", f"{missing_channels} contact(s) missing phone or email.", missing_channels, reverse("contacts:list"), priority=3)
    if missing_addresses:
        return DashboardStatus(DashboardSeverity.WARNING, "Addresses missing", f"{missing_addresses} contact(s) missing an address.", missing_addresses, reverse("contacts:list"), priority=2)
    if birthday_count:
        return DashboardStatus(DashboardSeverity.INFO, "Birthday upcoming", f"{birthday_count} contact(s) have an upcoming birthday.", birthday_count, reverse("contacts:list"), priority=1)
    return OK_STATUS
