from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("parties", "0022_alter_location_company")]
    operations = [migrations.AddField(model_name="location", name="is_tenant", field=models.BooleanField(default=False, verbose_name="Tenant"))]
