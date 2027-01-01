from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand
from core.modules import get_registered_modules


ROLE_PERMISSIONS = {
    "Administrator": {"customers": "view add change delete", "products": "view add change delete", "parties": "view add change delete"},
    "Administration": {"customers": "view add change", "products": "view add change", "parties": "view add change", "documents": "view add change delete"},
    "Sales": {"customers": "view add change", "products": "view", "parties": "view", "documents": "view"},
    "Warehouse": {"customers": "view", "products": "view add change", "parties": "view", "documents": "view"},
    "Reader": {"customers": "view", "products": "view", "parties": "view", "documents": "view"},
    "Translation Editing": {"core": "view add change"},
}


class Command(BaseCommand):
    help = "Creates or updates the standard ERP roles and permissions."

    def handle(self, *args, **options):
        Group.objects.filter(name__in=["Verwaltung", "Vertrieb", "Lager", "Leser", "Uebersetzungsredaktion", "Übersetzungsredaktion"]).delete()
        for role_name, apps in ROLE_PERMISSIONS.items():
            group, _ = Group.objects.get_or_create(name=role_name)
            permissions = []
            if role_name == "Administrator":
                permissions.extend(Permission.objects.filter(content_type__app_label="core", codename__in=["view_translationsuggestion", "add_translationsuggestion", "change_translationsuggestion", "delete_translationsuggestion"]))
                for module in get_registered_modules():
                    if not module.permission:
                        continue
                    app_label, view_codename = module.permission.split(".")
                    model_name = view_codename.removeprefix("view_")
                    for action in ("view", "add", "change", "delete"):
                        permission = Permission.objects.filter(content_type__app_label=app_label, codename=f"{action}_{model_name}").first()
                        if permission:
                            permissions.append(permission)
                permissions.extend(Permission.objects.filter(content_type__app_label="products"))
            else:
                role_apps = apps
                for app_label, actions in role_apps.items():
                    for action in actions.split():
                        if app_label == "core":
                            model_names = ["translationsuggestion"]
                        elif app_label == "customers":
                            model_names = ["customer"]
                        elif app_label == "products":
                            model_names = ["product", "article", "articlecomponent"]
                        elif app_label == "parties":
                            model_names = ["contact", "company", "address", "location", "companycontact", "locationcontact"]
                        elif app_label == "documents":
                            model_names = ["manageddocument"]
                        else:
                            model_names = []
                        for model_name in model_names:
                            permission = Permission.objects.filter(content_type__app_label=app_label, codename=f"{action}_{model_name}").first()
                            if permission:
                                permissions.append(permission)
            group.permissions.set(permissions)
            self.stdout.write(self.style.SUCCESS(f"Role configured: {role_name}"))
