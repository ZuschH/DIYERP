from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [("core", "0008_alter_user_preferred_language"), ("parties", "0023_location_is_tenant")]
    operations = [migrations.CreateModel(name="TenantMembership", fields=[("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")), ("active", models.BooleanField(default=True)), ("created_at", models.DateTimeField(auto_now_add=True)), ("updated_at", models.DateTimeField(auto_now=True)), ("location", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="tenant_memberships", to="parties.location")), ("user", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="tenant_memberships", to=settings.AUTH_USER_MODEL))], options={"ordering": ["location__name"], "constraints": [models.UniqueConstraint(fields=("user", "location"), name="unique_user_tenant_membership")]} )]
