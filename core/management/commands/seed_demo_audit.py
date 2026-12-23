from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from core.models import AuditLog


class Command(BaseCommand):
    help = "Creates simulated audit entries for UI testing."

    def add_arguments(self, parser):
        parser.add_argument("--count", type=int, default=15)

    def handle(self, *args, **options):
        count = max(0, options["count"])
        actor = get_user_model().objects.filter(is_staff=True).first()
        actions = [("create", "Beispieldatensatz angelegt"), ("update", "Beispieldatensatz geändert"), ("delete", "Beispieldatensatz gelöscht")]
        for index in range(count):
            action, text = actions[index % len(actions)]
            AuditLog.objects.create(actor=actor, action=action, model_name="demo.TestRecord", object_id=str(index + 1), summary=f"{text} #{index + 1}")
        self.stdout.write(self.style.SUCCESS(f"{count} simulierte Audit-Eintraege erzeugt."))
