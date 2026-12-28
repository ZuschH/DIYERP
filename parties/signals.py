from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import Company, Location, OrganizationUnit


@receiver(post_save, sender=Company)
def sync_company_unit(sender, instance, **kwargs):
    unit, _ = OrganizationUnit.objects.get_or_create(
        company=instance,
        defaults={"unit_type": "company", "name": instance.name},
    )
    updates = []
    if unit.name != instance.name:
        unit.name = instance.name
        updates.append("name")
    parent = instance.parent.organization_unit if instance.parent_id and hasattr(instance.parent, "organization_unit") else None
    if unit.parent_id != getattr(parent, "pk", None):
        unit.parent = parent
        updates.append("parent")
    if updates:
        unit.save(update_fields=updates)


@receiver(post_save, sender=Location)
def sync_location_unit(sender, instance, **kwargs):
    unit, _ = OrganizationUnit.objects.get_or_create(
        location=instance,
        defaults={"unit_type": "location", "name": instance.name},
    )
    parent = instance.parent.organization_unit if instance.parent_id and hasattr(instance.parent, "organization_unit") else (instance.company.organization_unit if instance.company_id else None)
    updates = []
    if unit.name != instance.name:
        unit.name = instance.name
        updates.append("name")
    if unit.parent_id != getattr(parent, "pk", None):
        unit.parent = parent
        updates.append("parent")
    if updates:
        unit.save(update_fields=updates)
