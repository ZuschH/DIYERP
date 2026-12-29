from django.urls import reverse
from django.utils.translation import gettext as _, ngettext

from core.dashboard import DashboardMessage, DashboardSeverity, DashboardStatus, OK_STATUS
from parties.models import Company
from .status import company_has_primary_contact, location_issues


def get_dashboard_status(user):
    if not user.has_perm("parties.view_company"):
        return OK_STATUS
    companies = Company.objects.prefetch_related("locations", "contact_links")
    messages = []
    for company in companies:
        if not company.locations.exists():
            messages.append(DashboardMessage(_("%(company)s has no locations assigned.") % {"company": company.name}, reverse("companies:detail", args=[company.pk]), DashboardSeverity.ERROR, 3))
        if not company_has_primary_contact(company):
            messages.append(DashboardMessage(_("%(company)s has no primary contact assigned.") % {"company": company.name}, reverse("companies:detail", args=[company.pk]), DashboardSeverity.ERROR, 3))
        for location in company.locations.all():
            for issue in location_issues(location):
                if issue.code == "location.primary_contact":
                    messages.append(DashboardMessage(_("%(location)s has no primary contact assigned.") % {"location": location.name}, reverse("companies:location-edit", args=[company.pk, location.pk]), DashboardSeverity.ERROR, 3))
            if not all([location.legal_name, location.tax_identifier, location.registration_number, location.address.country_code]):
                messages.append(DashboardMessage(_("%(location)s is missing commercial master data.") % {"location": location.name}, reverse("companies:location-edit", args=[company.pk, location.pk]), DashboardSeverity.WARNING, 2))
            if not all([location.central_phone, location.central_email, location.website_url, location.address.address_line1, location.address.postal_code, location.address.locality]):
                messages.append(DashboardMessage(_("%(location)s is missing contact information.") % {"location": location.name}, reverse("companies:location-edit", args=[company.pk, location.pk]), DashboardSeverity.INFO, 1))
    if not messages:
        return OK_STATUS
    severity = max(message.severity for message in messages)
    count = sum(message.severity == severity for message in messages)
    title = {DashboardSeverity.ERROR: _("Action required"), DashboardSeverity.WARNING: _("Review required"), DashboardSeverity.INFO: _("Information")}[severity]
    message = ngettext("%(count)s Companies issue found.", "%(count)s Companies issues found.", count) % {"count": count}
    return DashboardStatus(severity, title, message, count, messages[0].target_url, messages=tuple(messages), priority=int(severity))
