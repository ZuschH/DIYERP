from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils.translation import gettext_lazy as _

class Contact(models.Model):
    first_name = models.CharField(_("First name"), max_length=100)
    last_name = models.CharField(_("Last name"), max_length=100)
    email = models.EmailField(_("Email"), blank=True)
    phone = models.CharField(_("Phone"), max_length=50, blank=True)
    notes = models.TextField(_("Notes"), blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    class Meta:
        ordering = ["last_name", "first_name"]
        verbose_name = _("Contact")
        verbose_name_plural = _("Contacts")
    def __str__(self):
        return f"{self.first_name} {self.last_name}".strip()

class Address(models.Model):
    street = models.CharField(_("Street"), max_length=200)
    house_number = models.CharField(_("House number"), max_length=30)
    postal_code = models.CharField(_("Postal code"), max_length=20)
    city = models.CharField(_("City"), max_length=100)
    region = models.CharField(_("Region"), max_length=100, blank=True)
    country_code = models.CharField(_("Country code"), max_length=2, default="DE")
    class Meta:
        verbose_name = _("Address")
        verbose_name_plural = _("Addresses")
    def __str__(self):
        return f"{self.street} {self.house_number}, {self.postal_code} {self.city}"

class Company(models.Model):
    name = models.CharField(_("Company name"), max_length=200, unique=True)
    legal_name = models.CharField(_("Legal name"), max_length=200, blank=True)
    notes = models.TextField(_("Notes"), blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    class Meta:
        ordering = ["name"]
        verbose_name = _("Company")
        verbose_name_plural = _("Companies")
    def __str__(self):
        return self.name

class Location(models.Model):
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name="locations")
    name = models.CharField(_("Location name"), max_length=100)
    address = models.OneToOneField(Address, on_delete=models.CASCADE, related_name="location")
    is_headquarters = models.BooleanField(_("Headquarters"), default=False)
    latitude = models.DecimalField(_("Latitude"), max_digits=9, decimal_places=6, null=True, blank=True, validators=[MinValueValidator(-90), MaxValueValidator(90)])
    longitude = models.DecimalField(_("Longitude"), max_digits=9, decimal_places=6, null=True, blank=True, validators=[MinValueValidator(-180), MaxValueValidator(180)])
    class Meta:
        ordering = ["company", "name"]
        constraints = [models.UniqueConstraint(fields=["company"], condition=models.Q(is_headquarters=True), name="one_headquarters_per_company")]
        verbose_name = _("Location")
        verbose_name_plural = _("Locations")
    def __str__(self):
        return f"{self.company} - {self.name}"

class CompanyContact(models.Model):
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name="contact_links")
    contact = models.ForeignKey(Contact, on_delete=models.CASCADE, related_name="company_links")
    role = models.CharField(_("Role"), max_length=100, blank=True)
    is_primary = models.BooleanField(_("Primary contact"), default=False)
    class Meta:
        constraints = [models.UniqueConstraint(fields=["company", "contact"], name="unique_company_contact")]
        verbose_name = _("Company contact")
        verbose_name_plural = _("Company contacts")
    def __str__(self):
        return f"{self.contact} @ {self.company}"
