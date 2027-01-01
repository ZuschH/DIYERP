from django.urls import reverse
from django.utils.translation import gettext as _
from core.dashboard import DashboardMessage, DashboardSeverity, DashboardStatus, OK_STATUS
from .models import ManagedDocument

def get_dashboard_status(user):
    if not user.has_perm("documents.view_manageddocument"):
        return OK_STATUS
    pending = list(ManagedDocument.objects.filter(status__in=[ManagedDocument.Status.DRAFT, ManagedDocument.Status.IN_REVIEW]).order_by("name"))
    if not pending:
        return OK_STATUS
    messages = tuple(DashboardMessage(_("%(name)s is awaiting document review.") % {"name": item.name}, reverse("documents:detail", args=[item.pk]), DashboardSeverity.WARNING, 2) for item in pending)
    return DashboardStatus(DashboardSeverity.WARNING, _("Review required"), _("%(count)s documents require review.") % {"count": len(pending)}, len(pending), messages[0].target_url, messages=messages, priority=2)
