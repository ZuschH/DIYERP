from django.db import migrations


def migrate_german_locale(apps, schema_editor):
    User = apps.get_model("core", "User")
    User.objects.filter(preferred_language="de").update(preferred_language="de-de")


class Migration(migrations.Migration):
    dependencies = [("core", "0012_alter_user_preferred_language")]
    operations = [migrations.RunPython(migrate_german_locale, migrations.RunPython.noop)]
