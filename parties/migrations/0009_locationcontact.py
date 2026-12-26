from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [("parties", "0008_company_thumbnail_contact_thumbnail_and_more")]
    operations = [
        migrations.CreateModel(
            name="LocationContact",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("role", models.CharField(blank=True, max_length=100, verbose_name="Role")),
                ("is_primary", models.BooleanField(default=False, verbose_name="Primary contact")),
                ("contact", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="location_links", to="parties.contact")),
                ("location", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="contact_links", to="parties.location")),
            ],
            options={"verbose_name": "Location contact", "verbose_name_plural": "Location contacts"},
        ),
        migrations.AddConstraint(model_name="locationcontact", constraint=models.UniqueConstraint(fields=("location", "contact"), name="unique_location_contact")),
        migrations.AddConstraint(model_name="locationcontact", constraint=models.UniqueConstraint(condition=models.Q(("is_primary", True)), fields=("location",), name="one_primary_contact_per_location")),
    ]
