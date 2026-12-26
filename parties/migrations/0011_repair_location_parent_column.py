from django.db import migrations, models
import django.db.models.deletion


def repair_parent_column(apps, schema_editor):
    Location = apps.get_model("parties", "Location")
    table = Location._meta.db_table
    columns = {column.name for column in schema_editor.connection.introspection.get_table_description(schema_editor.connection.cursor(), table)}
    if "parent_id" not in columns:
        field = models.ForeignKey(
            Location,
            on_delete=django.db.models.deletion.SET_NULL,
            null=True,
            blank=True,
            related_name="children",
            verbose_name="Parent location",
        )
        field.set_attributes_from_name("parent")
        schema_editor.add_field(Location, field)


class Migration(migrations.Migration):
    dependencies = [("parties", "0010_location_parent")]
    operations = [migrations.RunPython(repair_parent_column, migrations.RunPython.noop)]
