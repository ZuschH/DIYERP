from django.db import models
from django.utils.translation import gettext_lazy as _


class Customer(models.Model):
    company_name = models.CharField("Company name", max_length=200)
    contact_name = models.CharField("Contact", max_length=200, blank=True)
    email = models.EmailField("Email", blank=True)
    phone = models.CharField("Phone", max_length=50, blank=True)
    notes = models.TextField("Notes", blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["company_name"]
        verbose_name = _("Customer")
        verbose_name_plural = _("Customers")

    def __str__(self):
        return self.company_name

