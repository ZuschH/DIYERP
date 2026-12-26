from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [("parties", "0009_locationcontact")]
    operations = [migrations.AddField(
        model_name="location",
        name="parent",
        field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="children", to="parties.location", verbose_name="Parent location"),
    )]
