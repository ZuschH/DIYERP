from django.db import migrations, models
import django.db.models.deletion


def create_units(apps, schema_editor):
    OrganizationUnit = apps.get_model("parties", "OrganizationUnit")
    Company = apps.get_model("parties", "Company")
    Location = apps.get_model("parties", "Location")
    company_units = {}
    for company in Company.objects.all():
        company_units[company.pk] = OrganizationUnit.objects.create(unit_type="company", name=company.name, company_id=company.pk)
    for location in Location.objects.all():
        OrganizationUnit.objects.create(unit_type="location", name=location.name, location_id=location.pk, parent_id=company_units[location.company_id].pk)


class Migration(migrations.Migration):
    dependencies = [("parties", "0013_location_relation_type")]
    operations = [
        migrations.CreateModel(
            name="OrganizationUnit",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("unit_type", models.CharField(choices=[("company", "Company"), ("location", "Location")], max_length=20, verbose_name="Unit type")),
                ("name", models.CharField(max_length=200, verbose_name="Name")),
                ("company", models.OneToOneField(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name="organization_unit", to="parties.company")),
                ("location", models.OneToOneField(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name="organization_unit", to="parties.location")),
                ("parent", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="children", to="parties.organizationunit", verbose_name="Parent unit")),
            ],
            options={"ordering": ["name"], "verbose_name": "Organization unit", "verbose_name_plural": "Organization units"},
        ),
        migrations.RunPython(create_units, migrations.RunPython.noop),
    ]
