from django.contrib.auth.decorators import login_required, permission_required
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from parties.models import Company
from .forms import CompanyContactForm, CompanyForm, LocationForm, LocationContactForm
from parties.models import Location
from parties.models import Contact, ContactAddress, LocationContact
from core.audit import record
from .status import StatusIssue, company_has_primary_contact, company_issues, location_issues, highest_priority

def _location_status(location):
    issue = highest_priority(location_issues(location))
    return issue.severity if issue else ""

def _location_missing_fields(location):
    primary = [("Primary contact", location.contact_links.filter(is_primary=True).exists())]
    commercial = [("Legal name", location.legal_name), ("Tax identifier", location.tax_identifier), ("Registration number", location.registration_number), ("Country code", location.address.country_code)]
    contact = [("Central phone", location.central_phone), ("Central email", location.central_email), ("Website", location.website_url), ("Address line 1", location.address.address_line1), ("Postal code", location.address.postal_code), ("Locality", location.address.locality)]
    return {
        "danger": [label for label, value in primary if not value],
        "warning": [label for label, value in commercial if not value],
        "info": [label for label, value in contact if not value],
    }

def _company_status(company):
    issue = highest_priority(company_issues(company))
    return issue.severity if issue else ""

@login_required
@permission_required("parties.view_company", raise_exception=True)
def company_list(request):
    query = request.GET.get("q", "").strip()
    companies = Company.objects.all()
    if query:
        companies = companies.filter(Q(name__icontains=query) | Q(notes__icontains=query))
    company_rows = []
    row_status = {}
    def add_location(location, depth, parent_key):
        key = f"location-{location.pk}"
        company_rows.append({"location": location, "depth": depth, "key": key, "parent_key": parent_key})
        row_status[key] = _location_status(location)
        for child_location in location.children.all():
            add_location(child_location, depth + 1, key)

    def add_company(company, depth=0):
        key = f"company-{company.pk}"
        parent_key = f"company-{company.parent_id}" if company.parent_id else ""
        company_rows.append({"company": company, "depth": depth, "key": key, "parent_key": parent_key})
        row_status[key] = "danger" if not company.locations.exists() or not company_has_primary_contact(company) else ""
        for location in company.locations.filter(parent__isnull=True):
            add_location(location, depth + 1, key)
        for child in company.children.all():
            add_company(child, depth + 1)
        descendants = [row_status.get(row["key"], "") for row in company_rows if row.get("parent_key", "").startswith(key)]
        priorities = {"": 0, "info": 1, "warning": 2, "danger": 3}
        highest = max([row_status[key], *descendants], key=lambda value: priorities[value])
        row_status[key] = highest
    roots = companies.filter(parent__isnull=True).prefetch_related("locations", "children")
    for root in roots:
        add_company(root)
    priorities = {"": 0, "info": 1, "warning": 2, "danger": 3}
    for row in reversed(company_rows):
        parent_key = row.get("parent_key")
        if parent_key and priorities[row_status.get(row["key"], "")] > priorities[row_status.get(parent_key, "")]:
            row_status[parent_key] = row_status[row["key"]]
    return render(request, "companies/list_flat.html", {"companies": companies, "company_rows": company_rows, "row_status": row_status, "query": query})

@login_required
@permission_required("parties.view_company", raise_exception=True)
def company_detail(request, pk):
    company = get_object_or_404(Company.objects.prefetch_related("locations__address", "locations__contact_links__contact", "contact_links__contact"), pk=pk)
    location_query = request.GET.get("location_q", "").strip()
    location_relation = request.GET.get("location_relation", "")
    contact_query = request.GET.get("contact_q", "").strip()
    contact_scope = request.GET.get("contact_scope", "")
    location_sort = request.GET.get("location_sort", "name")
    contact_sort = request.GET.get("contact_sort", "name")
    locations = company.locations.all()
    if location_query:
        locations = locations.filter(Q(name__icontains=location_query) | Q(legal_name__icontains=location_query) | Q(address__locality__icontains=location_query))
    if location_relation:
        locations = locations.filter(relation_type=location_relation)
    location_sort_fields = {"name": "name", "relation": "relation_type", "locality": "address__locality"}
    locations = locations.order_by(location_sort_fields.get(location_sort, "name"), "pk")
    for location in locations:
        location.status = _location_status(location)
    contact_rows = [{"contact": link.contact, "role": link.role, "is_primary": link.is_primary, "scope": company.name, "company_pk": company.pk, "edit_url": reverse("companies:contact-link-edit", args=[company.pk, link.pk]), "delete_url": reverse("companies:contact-link-delete", args=[company.pk, link.pk])} for link in company.contact_links.all()]
    for location in company.locations.all():
        for link in location.contact_links.all():
            contact_rows.append({"contact": link.contact, "role": link.role, "is_primary": link.is_primary, "scope": location.name, "location_pk": location.pk, "edit_url": reverse("companies:location-contact-edit", args=[location.pk, link.pk]), "delete_url": reverse("companies:location-contact-delete", args=[location.pk, link.pk])})
    if contact_query:
        contact_rows = [row for row in contact_rows if contact_query.lower() in str(row["contact"]).lower() or any(contact_query.lower() in item.email.lower() for item in row["contact"].email_addresses.all()) or any(contact_query.lower() in item.phone.lower() for item in row["contact"].phone_numbers.all()) or contact_query.lower() in row["scope"].lower()]
    if contact_scope == "company":
        contact_rows = [row for row in contact_rows if row.get("company_pk")]
    elif contact_scope == "location":
        contact_rows = [row for row in contact_rows if row.get("location_pk")]
    for row in contact_rows:
        row["display_name"] = f"{row['contact'].first_name} {row['contact'].last_name}".strip() if contact_sort != "last_first" else f"{row['contact'].last_name}, {row['contact'].first_name}".strip(", ")
    contact_rows.sort(key=lambda row: (row["display_name"].lower(), row["scope"].lower()) if contact_sort != "scope" else (row["scope"].lower(), row["display_name"].lower()))
    for location in locations:
        location.status = _location_status(location)
    company_issues_list = company_issues(company, location_create_url=reverse("companies:location-create", args=[company.pk]), contact_create_url=reverse("companies:contact-link-create", args=[company.pk]))
    company_missing_fields = [issue.message for issue in company_issues_list]
    company_issues_json = [{"severity": issue.severity, "code": issue.code, "message": issue.message, "target_url": issue.target_url} for issue in company_issues_list]
    return render(request, "companies/detail_flat.html", {"company": company, "locations": locations, "company_status": _company_status(company), "company_missing_fields": company_missing_fields, "company_issues": company_issues_json, "contact_rows": contact_rows, "contact_actions": [{"edit": row["edit_url"], "delete": row["delete_url"]} for row in contact_rows], "location_query": location_query, "location_relation": location_relation, "contact_query": contact_query, "contact_scope": contact_scope, "location_sort": location_sort, "contact_sort": contact_sort})

@login_required
@permission_required("parties.view_location", raise_exception=True)
def location_detail(request, pk):
    location = get_object_or_404(Location.objects.select_related("company", "address").prefetch_related("children", "contact_links__contact"), pk=pk)
    status = _location_status(location)
    issues = location_issues(location, contact_create_url=reverse("companies:location-contact-create", args=[location.pk]))
    issue = highest_priority(issues)
    if issue and issue.code != "location.primary_contact":
        issue = StatusIssue(issue.severity, issue.code, issue.message, reverse("companies:location-edit", args=[location.company.pk, location.pk]))
    return render(request, "companies/location_detail.html", {"location": location, "location_status": status, "location_missing_fields": _location_missing_fields(location).get(status, []), "missing_contacts": not location.contact_links.exists(), "status_issue": issue})

@login_required
@permission_required("parties.add_company", raise_exception=True)
def company_create(request):
    form = CompanyForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        company = form.save()
        record(request.user, "create", company, f"Company created: {company.name}")
        return redirect("companies:detail", pk=company.pk)
    return render(request, "companies/form.html", {"form": form})

@login_required
@permission_required("parties.change_company", raise_exception=True)
def company_edit(request, pk):
    company = get_object_or_404(Company, pk=pk)
    form = CompanyForm(request.POST or None, request.FILES or None, instance=company)
    if request.method == "POST" and form.is_valid():
        form.save()
        record(request.user, "update", company, f"Company updated: {company.name}")
        return redirect("companies:detail", pk=company.pk)
    return render(request, "companies/form.html", {"form": form, "company": company})

@login_required
@permission_required("parties.delete_company", raise_exception=True)
def company_delete(request, pk):
    company = get_object_or_404(Company, pk=pk)
    if request.method == "POST":
        record(request.user, "delete", company, f"Company deleted: {company.name}")
        company.delete()
        return redirect("companies:list")
    return render(request, "companies/delete.html", {"company": company})

@login_required
@permission_required("parties.add_location", raise_exception=True)
def location_create(request, company_pk):
    company = get_object_or_404(Company, pk=company_pk)
    form = LocationForm(request.POST or None, request.FILES or None, company=company, language=request.LANGUAGE_CODE)
    if request.method == "POST" and form.is_valid():
        location = form.save(commit=False)
        location.company = company
        location.save()
        record(request.user, "create", location, f"Location created: {location.name} @ {company.name}")
        return redirect("companies:detail", pk=company.pk)
    return render(request, "companies/location_form.html", {"form": form, "company": company})

@login_required
@permission_required("parties.add_location", raise_exception=True)
def private_location_create(request):
    contact = get_object_or_404(Contact, pk=request.GET.get("contact")) if request.GET.get("contact") else None
    form = LocationForm(request.POST or None, request.FILES or None, language=request.LANGUAGE_CODE)
    if request.method == "POST" and form.is_valid():
        location = form.save(commit=False)
        location.company = None
        location.address_type = "private"
        location.save()
        if contact:
            ContactAddress.objects.create(contact=contact, address=location.address, location=location, label="Private", is_primary=not contact.contact_addresses.filter(is_primary=True).exists())
        record(request.user, "create", location, f"Private location created: {location.name}")
        return redirect("contacts:detail", pk=contact.pk) if contact else redirect("contacts:list")
    return render(request, "companies/location_form.html", {"form": form, "company": None, "private_location": True})

@login_required
@permission_required("parties.change_location", raise_exception=True)
def private_location_edit(request, pk):
    location = get_object_or_404(Location, pk=pk, company__isnull=True, address_type="private")
    form = LocationForm(request.POST or None, request.FILES or None, instance=location, language=request.LANGUAGE_CODE)
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("contacts:list")
    return render(request, "companies/location_form.html", {"form": form, "company": None, "location": location, "private_location": True})

@login_required
@permission_required("parties.delete_location", raise_exception=True)
def private_location_delete(request, pk):
    location = get_object_or_404(Location, pk=pk, company__isnull=True, address_type="private")
    if request.method == "POST":
        location.delete()
        return redirect("contacts:list")
    return render(request, "companies/private_location_delete.html", {"location": location})

@login_required
@permission_required("parties.change_location", raise_exception=True)
def location_edit(request, company_pk, pk):
    company = get_object_or_404(Company, pk=company_pk)
    location = get_object_or_404(Location, pk=pk, company=company)
    form = LocationForm(request.POST or None, request.FILES or None, instance=location, company=company, language=request.LANGUAGE_CODE)
    if request.method == "POST" and form.is_valid():
        form.save()
        record(request.user, "update", location, f"Location updated: {location.name} @ {company.name}")
        return redirect("companies:detail", pk=company.pk)
    status = _location_status(location)
    return render(request, "companies/location_form.html", {"form": form, "company": company, "location": location, "location_status": status, "location_missing_fields": _location_missing_fields(location).get(status, [])})

@login_required
@permission_required("parties.delete_location", raise_exception=True)
def location_delete(request, company_pk, pk):
    company = get_object_or_404(Company, pk=company_pk)
    location = get_object_or_404(Location, pk=pk, company=company)
    if request.method == "POST":
        record(request.user, "delete", location, f"Location deleted: {location.name} @ {company.name}")
        location.delete()
        return redirect("companies:detail", pk=company.pk)
    return render(request, "companies/location_delete.html", {"company": company, "location": location})

@login_required
@permission_required("parties.add_locationcontact", raise_exception=True)
def location_contact_create(request, location_pk):
    location = get_object_or_404(Location.objects.select_related("company"), pk=location_pk)
    form = LocationContactForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        link = form.save(commit=False)
        link.location = location
        if link.is_primary:
            location.contact_links.filter(is_primary=True).update(is_primary=False)
        link.save()
        return redirect("companies:location-detail", pk=location.pk)
    return render(request, "companies/location_contact_form.html", {"form": form, "location": location})

@login_required
@permission_required("parties.change_locationcontact", raise_exception=True)
def location_contact_edit(request, location_pk, pk):
    location = get_object_or_404(Location.objects.select_related("company"), pk=location_pk)
    link = get_object_or_404(LocationContact, pk=pk, location=location)
    form = LocationContactForm(request.POST or None, instance=link)
    if request.method == "POST" and form.is_valid():
        if form.cleaned_data["is_primary"]:
            location.contact_links.exclude(pk=link.pk).filter(is_primary=True).update(is_primary=False)
        form.save()
        return redirect("companies:location-detail", pk=location.pk)
    return render(request, "companies/location_contact_form.html", {"form": form, "location": location, "link": link})

@login_required
@permission_required("parties.delete_locationcontact", raise_exception=True)
def location_contact_delete(request, location_pk, pk):
    location = get_object_or_404(Location.objects.select_related("company"), pk=location_pk)
    link = get_object_or_404(LocationContact, pk=pk, location=location)
    if request.method == "POST":
        link.delete()
        return redirect("companies:location-detail", pk=location.pk)
    return render(request, "companies/location_contact_delete.html", {"location": location, "link": link})

@login_required
@permission_required("parties.add_companycontact", raise_exception=True)
def contact_link_create(request, company_pk):
    company = get_object_or_404(Company, pk=company_pk)
    form = CompanyContactForm(request.POST or None, company=company)
    if request.method == "POST" and form.is_valid():
        link = form.save(commit=False)
        link.company = company
        if link.is_primary:
            company.contact_links.filter(is_primary=True).update(is_primary=False)
        link.save()
        record(request.user, "create", link, f"Contact linked: {link.contact} @ {company.name}")
        return redirect("companies:detail", pk=company.pk)
    return render(request, "companies/contact_link_form.html", {"form": form, "company": company, "selected_contact": getattr(form.instance, "contact", None)})

@login_required
@permission_required("parties.view_contact", raise_exception=True)
def contact_search(request):
    query = request.GET.get("q", "").strip()
    contacts = Contact.objects.prefetch_related("email_addresses", "phone_numbers")
    if query:
        contacts = contacts.filter(Q(first_name__icontains=query) | Q(last_name__icontains=query) | Q(email_addresses__email__icontains=query) | Q(phone_numbers__phone__icontains=query)).distinct()
    results = []
    for contact in contacts.order_by("last_name", "first_name")[:20]:
        emails = list(contact.email_addresses.all())
        primary = next((item.email for item in emails if item.is_primary), emails[0].email if emails else "")
        results.append({"id": contact.pk, "label": str(contact), "email": primary})
    return JsonResponse({"results": results})

@login_required
@permission_required("parties.view_location", raise_exception=True)
def location_search(request):
    query = request.GET.get("q", "").strip()
    locations = Location.objects.select_related("company", "address").order_by("company__name", "name")
    if query:
        locations = locations.filter(Q(name__icontains=query) | Q(company__name__icontains=query) | Q(address__locality__icontains=query))
    results = [{"id": location.pk, "label": f"{location.company.name if location.company_id else 'Private'} · {location.name} ({location.get_address_type_display()})"} for location in locations[:20]]
    return JsonResponse({"results": results})

@login_required
@permission_required("parties.delete_companycontact", raise_exception=True)
def contact_link_delete(request, company_pk, pk):
    company = get_object_or_404(Company, pk=company_pk)
    link = get_object_or_404(company.contact_links, pk=pk)
    if request.method == "POST":
        record(request.user, "delete", link, f"Contact unlinked: {link.contact} @ {company.name}")
        link.delete()
        return redirect("companies:detail", pk=company.pk)
    return render(request, "companies/contact_link_delete.html", {"company": company, "link": link})

@login_required
@permission_required("parties.change_companycontact", raise_exception=True)
def contact_link_edit(request, company_pk, pk):
    company = get_object_or_404(Company, pk=company_pk)
    link = get_object_or_404(company.contact_links, pk=pk)
    form = CompanyContactForm(request.POST or None, instance=link, company=company)
    if request.method == "POST" and form.is_valid():
        if form.cleaned_data["is_primary"]:
            company.contact_links.exclude(pk=link.pk).filter(is_primary=True).update(is_primary=False)
        form.save()
        record(request.user, "update", link, f"Company contact updated: {link.contact} @ {company.name}")
        return redirect("companies:detail", pk=company.pk)
    return render(request, "companies/contact_link_form.html", {"form": form, "company": company, "link": link, "selected_contact": link.contact})
