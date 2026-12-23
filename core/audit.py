from .models import AuditLog


def record(actor, action, instance, summary):
    AuditLog.objects.create(
        actor=actor if getattr(actor, "is_authenticated", False) else None,
        action=action,
        model_name=instance._meta.label,
        object_id=str(instance.pk),
        summary=summary,
    )
