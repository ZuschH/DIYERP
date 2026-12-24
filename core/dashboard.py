from dataclasses import dataclass
from enum import IntEnum
from datetime import datetime
from django.utils import timezone
from django.urls import reverse
from django.utils.translation import gettext as _, ngettext


class DashboardSeverity(IntEnum):
    OK = 0
    INFO = 1
    WARNING = 2
    ERROR = 3


@dataclass(frozen=True)
class DashboardMessage:
    text: str
    target_url: str = ""
    severity: DashboardSeverity | None = None
    priority: int = 0
    due_at: datetime | None = None


@dataclass(frozen=True)
class DashboardStatus:
    severity: DashboardSeverity
    title: str
    message: str = ""
    pending_count: int = 0
    target_url: str = ""
    messages: tuple[DashboardMessage, ...] = ()
    priority: int = 0
    source_text: str = ""

    @property
    def effective_messages(self):
        messages = self.messages or ((DashboardMessage(self.message, self.target_url, self.severity, self.priority),) if self.message else ())
        return tuple(sorted(messages, key=lambda item: item.priority, reverse=True))


@dataclass(frozen=True)
class DashboardTask:
    title: str
    due_at: datetime
    url: str = ""
    module_key: str = ""


def priority_for_overdue(days: int) -> int:
    """Shared escalation scale for AddOns: 0 normal, 3 highest."""
    if days >= 14:
        return 3
    if days >= 7:
        return 2
    if days >= 1:
        return 1
    return 0


def status_for_due(task: DashboardTask, now=None) -> DashboardStatus:
    now = now or timezone.now()
    if task.due_at < now:
        overdue_days = max(1, (now.date() - task.due_at.date()).days)
        return DashboardStatus(DashboardSeverity.ERROR, _("Overdue"), _("%(title)s has been overdue for %(days)s day(s).") % {"title": task.title, "days": overdue_days}, 1, task.url, priority=priority_for_overdue(overdue_days))
    if task.due_at.date() == now.date():
        message = _("%(title)s is due today.") % {"title": task.title}
        return DashboardStatus(DashboardSeverity.WARNING, _("Due today"), message, 1, task.url, priority=1, messages=(DashboardMessage(message, task.url, DashboardSeverity.WARNING, 1, task.due_at),))
    message = _("%(title)s is upcoming.") % {"title": task.title}
    return DashboardStatus(DashboardSeverity.INFO, _("Upcoming"), message, 1, task.url, priority=0, messages=(DashboardMessage(message, task.url, DashboardSeverity.INFO, 0, task.due_at),))


def combine_statuses(statuses):
    statuses = list(statuses)
    if not statuses:
        return OK_STATUS
    highest = max(statuses, key=lambda status: status.severity)
    messages = tuple(message for status in statuses for message in status.effective_messages)
    combined_message = " ".join(status.message for status in statuses if status.message)
    return DashboardStatus(
        highest.severity,
        highest.title,
        combined_message,
        sum(status.pending_count for status in statuses),
        highest.target_url,
        priority=max(status.priority for status in statuses),
        messages=messages,
    )


OK_STATUS = DashboardStatus(DashboardSeverity.OK, "OK")


def status_css(status: DashboardStatus) -> str:
    return {
        DashboardSeverity.OK: "",
        DashboardSeverity.INFO: "primary",
        DashboardSeverity.WARNING: "warning",
        DashboardSeverity.ERROR: "danger",
    }[status.severity]


def get_translation_review_status(user):
    """Return the System-module status for pending translation reviews."""
    if not user.has_perm("core.view_translationsuggestion"):
        return OK_STATUS
    from .models import TranslationSuggestion

    pending = TranslationSuggestion.objects.filter(status="pending")
    count = pending.count()
    if not count:
        return OK_STATUS
    oldest = pending.order_by("created_at").first()
    age_hours = (timezone.now() - oldest.created_at).total_seconds() / 3600
    target = reverse("translation-list")
    source_text = ngettext(
        "%(count)s translation suggestion awaiting review.",
        "%(count)s translation suggestions awaiting review.",
        count,
    )
    message = source_text % {"count": count}
    if age_hours >= 48:
        return DashboardStatus(DashboardSeverity.ERROR, _("Review overdue"), message, count, target, priority=3, source_text=source_text)
    if age_hours >= 24:
        return DashboardStatus(DashboardSeverity.WARNING, _("Review due"), message, count, target, priority=2, source_text=source_text)
    return DashboardStatus(DashboardSeverity.INFO, _("New suggestion"), message, count, target, priority=1, source_text=source_text)
