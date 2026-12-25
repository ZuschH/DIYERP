from django.contrib import admin
from .models import Address, Company, CompanyContact, Contact, Location

admin.site.register([Contact, Address, Company, Location, CompanyContact])
