from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils.translation import gettext_lazy as _
from .images import prepare_thumbnail

class Contact(models.Model):
    salutation = models.CharField(_("Salutation"), max_length=50, blank=True)
    first_name = models.CharField(_("First name"), max_length=100)
    middle_name = models.CharField(_("Middle name"), max_length=100, blank=True)
    last_name = models.CharField(_("Last name"), max_length=100)
    name_suffix = models.CharField(_("Name suffix"), max_length=50, blank=True)
    nickname = models.CharField(_("Nickname"), max_length=100, blank=True)
    preferred_name = models.CharField(_("Preferred display name"), max_length=200, blank=True)
    job_title = models.CharField(_("Job title"), max_length=150, blank=True)
    department = models.CharField(_("Department"), max_length=150, blank=True)
    organization = models.CharField(_("Organization"), max_length=200, blank=True)
    website = models.URLField(_("Website"), blank=True)
    birthday = models.DateField(_("Birthday"), null=True, blank=True)
    external_source = models.CharField(_("External source"), max_length=50, blank=True)
    external_id = models.CharField(_("External ID"), max_length=200, blank=True)
    external_updated_at = models.DateTimeField(_("External update time"), null=True, blank=True)
    sync_hash = models.CharField(_("Synchronization hash"), max_length=64, blank=True)
    last_synced_at = models.DateTimeField(_("Last synchronized"), null=True, blank=True)
    notes = models.TextField(_("Notes"), blank=True)
    thumbnail = models.ImageField(_("Thumbnail"), upload_to="thumbnails/contacts/", blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    class Meta:
        ordering = ["last_name", "first_name"]
        verbose_name = _("Contact")
        verbose_name_plural = _("Contacts")
    def __str__(self):
        return f"{self.first_name} {self.last_name}".strip()

    @property
    def email(self):
        channel = self.email_addresses.filter(is_primary=True).first() or self.email_addresses.first()
        return channel.email if channel else ""

    @property
    def phone(self):
        channel = self.phone_numbers.filter(is_primary=True).first() or self.phone_numbers.first()
        return channel.phone if channel else ""

    def save(self, *args, **kwargs):
        if self.thumbnail and not self.thumbnail._committed:
            self.thumbnail = prepare_thumbnail(self.thumbnail)
        super().save(*args, **kwargs)

class ContactEmail(models.Model):
    contact = models.ForeignKey(Contact, on_delete=models.CASCADE, related_name="email_addresses")
    email = models.EmailField(_("Email"))
    label = models.CharField(_("Label"), max_length=30, blank=True)
    is_primary = models.BooleanField(_("Primary"), default=False)
    external_source = models.CharField(_("External source"), max_length=50, blank=True)
    external_id = models.CharField(_("External ID"), max_length=200, blank=True)
    external_updated_at = models.DateTimeField(_("External update time"), null=True, blank=True)
    sync_hash = models.CharField(_("Synchronization hash"), max_length=64, blank=True)
    last_synced_at = models.DateTimeField(_("Last synchronized"), null=True, blank=True)
    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["contact", "email"], name="unique_contact_email"),
            models.UniqueConstraint(fields=["contact"], condition=models.Q(is_primary=True), name="one_primary_email_per_contact"),
        ]

class ContactPhone(models.Model):
    contact = models.ForeignKey(Contact, on_delete=models.CASCADE, related_name="phone_numbers")
    phone = models.CharField(_("Phone"), max_length=50)
    label = models.CharField(_("Label"), max_length=30, blank=True)
    is_primary = models.BooleanField(_("Primary"), default=False)
    external_source = models.CharField(_("External source"), max_length=50, blank=True)
    external_id = models.CharField(_("External ID"), max_length=200, blank=True)
    external_updated_at = models.DateTimeField(_("External update time"), null=True, blank=True)
    sync_hash = models.CharField(_("Synchronization hash"), max_length=64, blank=True)
    last_synced_at = models.DateTimeField(_("Last synchronized"), null=True, blank=True)
    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["contact", "phone"], name="unique_contact_phone"),
            models.UniqueConstraint(fields=["contact"], condition=models.Q(is_primary=True), name="one_primary_phone_per_contact"),
        ]

class ContactAddress(models.Model):
    contact = models.ForeignKey(Contact, on_delete=models.CASCADE, related_name="contact_addresses")
    address = models.OneToOneField("Address", on_delete=models.CASCADE, related_name="contact_address")
    location = models.ForeignKey("Location", on_delete=models.SET_NULL, null=True, blank=True, related_name="contact_addresses")
    label = models.CharField(_("Label"), max_length=30, blank=True)
    is_primary = models.BooleanField(_("Primary"), default=False)
    external_source = models.CharField(_("External source"), max_length=50, blank=True)
    external_id = models.CharField(_("External ID"), max_length=200, blank=True)
    external_updated_at = models.DateTimeField(_("External update time"), null=True, blank=True)
    sync_hash = models.CharField(_("Synchronization hash"), max_length=64, blank=True)
    last_synced_at = models.DateTimeField(_("Last synchronized"), null=True, blank=True)
    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["contact", "address"], name="unique_contact_address"),
            models.UniqueConstraint(fields=["contact"], condition=models.Q(is_primary=True), name="one_primary_address_per_contact"),
        ]

class Address(models.Model):
    address_line1 = models.CharField(_("Address line 1"), max_length=200, blank=True)
    address_line2 = models.CharField(_("Address line 2"), max_length=200, blank=True)
    postal_code = models.CharField(_("Postal code"), max_length=20)
    locality = models.CharField(_("Locality"), max_length=100, blank=True)
    administrative_area = models.CharField(_("Administrative area"), max_length=100, blank=True)
    country_code = models.CharField(_("Country code"), max_length=2, default="DE")
    class Meta:
        verbose_name = _("Address")
        verbose_name_plural = _("Addresses")
    def __str__(self):
        parts = [self.address_line1]
        if self.address_line2:
            parts.append(self.address_line2)
        parts.append(" ".join(part for part in (self.postal_code, self.locality) if part))
        if self.administrative_area:
            parts.append(self.administrative_area)
        parts.append(self.country_code)
        return ", ".join(parts)

class Company(models.Model):
    name = models.CharField(_("Company name"), max_length=200, unique=True)
    parent = models.ForeignKey("self", on_delete=models.SET_NULL, null=True, blank=True, related_name="children", verbose_name=_("Parent company"))
    notes = models.TextField(_("Notes"), blank=True)
    thumbnail = models.ImageField(_("Thumbnail"), upload_to="thumbnails/companies/", blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    class Meta:
        ordering = ["name"]
        verbose_name = _("Company")
        verbose_name_plural = _("Companies")
    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if self.thumbnail and not self.thumbnail._committed:
            self.thumbnail = prepare_thumbnail(self.thumbnail)
        super().save(*args, **kwargs)

class Location(models.Model):
    TIMEZONE_CHOICES = [(zone, zone) for zone in ("Europe/Berlin", "Europe/London", "Europe/Zurich", "Europe/Vienna", "Europe/Zagreb", "Europe/Budapest", "Europe/Istanbul", "Asia/Tehran", "America/Costa_Rica", "America/New_York", "America/Los_Angeles", "Asia/Tokyo", "Asia/Shanghai")]
    CURRENCY_CHOICES = [("EUR", "EUR — Euro"), ("CHF", "CHF — Swiss franc"), ("GBP", "GBP — Pound sterling"), ("USD", "USD — US dollar"), ("CAD", "CAD — Canadian dollar"), ("JPY", "JPY — Yen"), ("CNY", "CNY — Yuan"), ("TRY", "TRY — Turkish lira"), ("IRR", "IRR — Iranian rial")]
    RELATION_TYPES = [("branch", _("Branch")), ("site", _("Site")), ("office", _("Office")), ("other", _("Other"))]
    ADDRESS_TYPES = [("business", _("Business")), ("private", _("Private"))]
    company = models.ForeignKey(Company, on_delete=models.SET_NULL, null=True, blank=True, related_name="locations")
    parent = models.ForeignKey("self", on_delete=models.SET_NULL, null=True, blank=True, related_name="children", verbose_name=_("Parent location"))
    relation_type = models.CharField(_("Relation type"), max_length=20, choices=RELATION_TYPES, default="site")
    address_type = models.CharField(_("Address type"), max_length=20, choices=ADDRESS_TYPES, default="business")
    name = models.CharField(_("Location name"), max_length=100)
    legal_name = models.CharField(_("Legal name"), max_length=200, blank=True)
    tax_identifier = models.CharField(_("Tax identifier"), max_length=100, blank=True)
    tax_identifier_type = models.CharField(_("Tax identifier type"), max_length=100, blank=True)
    registration_number = models.CharField(_("Registration number"), max_length=100, blank=True)
    central_phone = models.CharField(_("Central phone"), max_length=50, blank=True)
    central_fax = models.CharField(_("Central fax"), max_length=50, blank=True)
    central_email = models.EmailField(_("Central email"), blank=True)
    website_url = models.URLField(_("Website"), blank=True)
    thumbnail = models.ImageField(_("Thumbnail"), upload_to="thumbnails/locations/", blank=True)
    is_customer = models.BooleanField(_("Customer"), default=False)
    is_supplier = models.BooleanField(_("Supplier"), default=False)
    is_tenant = models.BooleanField(_("Tenant"), default=False)
    currency_code = models.CharField(_("Currency"), max_length=3, choices=CURRENCY_CHOICES, default="EUR")
    timezone = models.CharField(_("Time zone"), max_length=64, choices=TIMEZONE_CHOICES, default="Europe/Berlin")

    @property
    def currency_symbol(self):
        return {"EUR": "€", "CHF": "CHF", "GBP": "£", "USD": "$", "CAD": "CA$", "JPY": "¥", "CNY": "¥", "TRY": "₺", "IRR": "﷼"}.get(self.currency_code, self.currency_code)
    can_manufacture = models.BooleanField(_("Can manufacture"), default=False)
    can_rework = models.BooleanField(_("Can rework purchased parts"), default=False)
    address = models.OneToOneField(Address, on_delete=models.CASCADE, related_name="location")
    latitude = models.DecimalField(_("Latitude"), max_digits=9, decimal_places=6, null=True, blank=True, validators=[MinValueValidator(-90), MaxValueValidator(90)])
    longitude = models.DecimalField(_("Longitude"), max_digits=9, decimal_places=6, null=True, blank=True, validators=[MinValueValidator(-180), MaxValueValidator(180)])
    class Meta:
        ordering = ["company", "name"]
        verbose_name = _("Location")
        verbose_name_plural = _("Locations")
    def __str__(self):
        return f"{self.company} - {self.name}" if self.company_id else self.name

    def save(self, *args, **kwargs):
        if self.thumbnail and not self.thumbnail._committed:
            self.thumbnail = prepare_thumbnail(self.thumbnail)
        super().save(*args, **kwargs)

class CompanyContact(models.Model):
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name="contact_links")
    contact = models.ForeignKey(Contact, on_delete=models.CASCADE, related_name="company_links")
    role = models.CharField(_("Role"), max_length=100, blank=True)
    is_primary = models.BooleanField(_("Primary contact"), default=False)
    class Meta:
        constraints = [models.UniqueConstraint(fields=["company", "contact"], name="unique_company_contact"), models.UniqueConstraint(fields=["company"], condition=models.Q(is_primary=True), name="one_primary_contact_per_company")]
        verbose_name = _("Company contact")
        verbose_name_plural = _("Company contacts")
    def __str__(self):
        return f"{self.contact} @ {self.company}"

class OrganizationUnit(models.Model):
    UNIT_TYPES = [("company", _("Company")), ("location", _("Location"))]
    unit_type = models.CharField(_("Unit type"), max_length=20, choices=UNIT_TYPES)
    name = models.CharField(_("Name"), max_length=200)
    parent = models.ForeignKey("self", on_delete=models.SET_NULL, null=True, blank=True, related_name="children", verbose_name=_("Parent unit"))
    company = models.OneToOneField(Company, on_delete=models.CASCADE, null=True, blank=True, related_name="organization_unit")
    location = models.OneToOneField(Location, on_delete=models.CASCADE, null=True, blank=True, related_name="organization_unit")
    class Meta:
        ordering = ["name"]
        verbose_name = _("Organization unit")
        verbose_name_plural = _("Organization units")
    def __str__(self):
        return f"{self.get_unit_type_display()} · {self.name}"

class LocationContact(models.Model):
    location = models.ForeignKey(Location, on_delete=models.CASCADE, related_name="contact_links")
    contact = models.ForeignKey(Contact, on_delete=models.CASCADE, related_name="location_links")
    role = models.CharField(_("Role"), max_length=100, blank=True)
    is_primary = models.BooleanField(_("Primary contact"), default=False)
    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["location", "contact"], name="unique_location_contact"),
            models.UniqueConstraint(fields=["location"], condition=models.Q(is_primary=True), name="one_primary_contact_per_location"),
        ]
        verbose_name = _("Location contact")
        verbose_name_plural = _("Location contacts")
    def __str__(self):
        return f"{self.contact} @ {self.location}"
