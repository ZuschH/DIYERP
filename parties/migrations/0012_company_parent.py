from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [("parties", "0011_repair_location_parent_column")]
    operations = [migrations.AddField(
        model_name="company",
        name="parent",
        field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="children", to="parties.company", verbose_name="Parent company"),
    )]
