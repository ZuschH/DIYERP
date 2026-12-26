from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("parties", "0012_company_parent")]
    operations = [migrations.AddField(
        model_name="location",
        name="relation_type",
        field=models.CharField(choices=[("branch", "Branch"), ("site", "Site"), ("office", "Office"), ("other", "Other")], default="site", max_length=20, verbose_name="Relation type"),
    )]
