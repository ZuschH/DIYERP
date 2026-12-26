from django.contrib.auth.decorators import login_required, permission_required
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from parties.models import Company
from .forms import CompanyContactForm, CompanyForm, LocationForm, LocationContactForm
from parties.models import Location
from parties.models import Contact, LocationContact
from core.audit import record

@login_required
@permission_required("parties.view_company", raise_exception=True)
def company_list(request):
    query = request.GET.get("q", "").strip()
    companies = Company.objects.all()
    if query:
        companies = companies.filter(Q(name__icontains=query) | Q(notes__icontains=query))
    return render(request, "companies/list.html", {"companies": companies, "query": query})

@login_required
@permission_required("parties.view_company", raise_exception=True)
def company_detail(request, pk):
    company = get_object_or_404(Company.objects.prefetch_related("locations__address", "locations__contact_links__contact", "contact_links__contact"), pk=pk)
    return render(request, "companies/detail.html", {"company": company})

@login_required
@permission_required("parties.view_location", raise_exception=True)
def location_detail(request, pk):
    location = get_object_or_404(Location.objects.select_related("company", "address"), pk=pk)
    return render(request, "companies/location_detail.html", {"location": location})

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
    form = LocationForm(request.POST or None, request.FILES or None, company=company)
    if request.method == "POST" and form.is_valid():
        location = form.save(commit=False)
        location.company = company
        location.save()
        record(request.user, "create", location, f"Location created: {location.name} @ {company.name}")
        return redirect("companies:detail", pk=company.pk)
    return render(request, "companies/location_form.html", {"form": form, "company": company})

@login_required
@permission_required("parties.change_location", raise_exception=True)
def location_edit(request, company_pk, pk):
    company = get_object_or_404(Company, pk=company_pk)
    location = get_object_or_404(Location, pk=pk, company=company)
    form = LocationForm(request.POST or None, request.FILES or None, instance=location, company=company)
    if request.method == "POST" and form.is_valid():
        form.save()
        record(request.user, "update", location, f"Location updated: {location.name} @ {company.name}")
        return redirect("companies:detail", pk=company.pk)
    return render(request, "companies/location_form.html", {"form": form, "company": company, "location": location})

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
    form = CompanyContactForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        link = form.save(commit=False)
        link.company = company
        if link.is_primary:
            company.contact_links.filter(is_primary=True).update(is_primary=False)
        link.save()
        record(request.user, "create", link, f"Contact linked: {link.contact} @ {company.name}")
        return redirect("companies:detail", pk=company.pk)
    return render(request, "companies/contact_link_form.html", {"form": form, "company": company})

@login_required
@permission_required("parties.view_contact", raise_exception=True)
def contact_search(request):
    query = request.GET.get("q", "").strip()
    contacts = Contact.objects.all()
    if query:
        contacts = contacts.filter(Q(first_name__icontains=query) | Q(last_name__icontains=query) | Q(email__icontains=query))
    return JsonResponse({"results": [{"id": c.pk, "label": str(c), "email": c.email} for c in contacts.order_by("last_name", "first_name")[:20]]})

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
    form = CompanyContactForm(request.POST or None, instance=link)
    if request.method == "POST" and form.is_valid():
        if form.cleaned_data["is_primary"]:
            company.contact_links.exclude(pk=link.pk).filter(is_primary=True).update(is_primary=False)
        form.save()
        record(request.user, "update", link, f"Company contact updated: {link.contact} @ {company.name}")
        return redirect("companies:detail", pk=company.pk)
    return render(request, "companies/contact_link_form.html", {"form": form, "company": company, "link": link})
