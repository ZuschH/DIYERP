from django.contrib.auth.decorators import login_required, permission_required
from django.db.models import Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from parties.models import Contact, ContactEmail, ContactPhone, ContactAddress
from .forms import ContactForm, ContactEmailForm, ContactPhoneForm, ContactAddressForm
from core.audit import record
from parties.sync import contact_payload
from parties.vcard import import_vcard
from .status import contact_is_employee, contact_status
from core.models import TenantMembership

def _active_tenant_location_id(request):
    tenant_id = request.session.get("tenant_location_id")
    membership = TenantMembership.objects.filter(user=request.user, location_id=tenant_id, active=True, location__is_tenant=True, location__address_type="business").first() if tenant_id else None
    return membership.location_id if membership else None

def _vcard_escape(value):
    return str(value or "").replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n").replace("\r", "")

def _fold_vcard_lines(lines, width=75):
    folded = []
    for line in lines:
        if len(line) <= width:
            folded.append(line)
            continue
        folded.append(line[:width])
        rest = line[width:]
        while rest:
            folded.append(" " + rest[:width - 1])
            rest = rest[width - 1:]
    return folded

@login_required
@permission_required("parties.view_contact", raise_exception=True)
def contact_list(request):
    query = request.GET.get("q", "").strip()
    name_order = request.GET.get("name_order", "first_last")
    direction = request.GET.get("direction", "asc")
    contacts = Contact.objects.all()
    if query:
        contacts = contacts.filter(Q(first_name__icontains=query) | Q(last_name__icontains=query) | Q(email_addresses__email__icontains=query) | Q(phone_numbers__phone__icontains=query)).distinct()
    order_fields = ["first_name", "last_name"] if name_order == "first_last" else ["last_name", "first_name"]
    if direction == "desc":
        order_fields = [f"-{field}" for field in order_fields]
    contacts = contacts.order_by(*order_fields)
    tenant_location_id = _active_tenant_location_id(request)
    for contact in contacts:
        contact.display_name = f"{contact.first_name} {contact.last_name}".strip() if name_order == "first_last" else f"{contact.last_name}, {contact.first_name}".strip(", ")
        contact.is_employee = contact_is_employee(contact, tenant_location_id)
        contact.status = contact_status(contact, tenant_location_id)
    return render(request, "contacts/list.html", {"contacts": contacts, "query": query, "name_order": name_order, "direction": direction})

@login_required
@permission_required("parties.view_contact", raise_exception=True)
def contact_detail(request, pk):
    contact = get_object_or_404(Contact.objects.prefetch_related("company_links__company", "location_links__location__company", "email_addresses", "phone_numbers", "contact_addresses__address", "contact_addresses__location__company"), pk=pk)
    for item in contact.email_addresses.all():
        item.edit_url = reverse("contacts:email-edit", args=[contact.pk, item.pk])
        item.delete_url = reverse("contacts:email-delete", args=[contact.pk, item.pk])
    for item in contact.phone_numbers.all():
        item.edit_url = reverse("contacts:phone-edit", args=[contact.pk, item.pk])
        item.delete_url = reverse("contacts:phone-delete", args=[contact.pk, item.pk])
    for item in contact.contact_addresses.all():
        item.edit_url = reverse("contacts:address-edit", args=[contact.pk, item.pk])
        item.delete_url = reverse("contacts:address-delete", args=[contact.pk, item.pk])
    tenant_location_id = _active_tenant_location_id(request)
    contact.status = contact_status(contact, tenant_location_id)
    emails = list(contact.email_addresses.all())
    phones = list(contact.phone_numbers.all())
    contact.email_status = "danger" if not emails else ""
    contact.phone_status = "danger" if not phones else ""
    is_employee = contact_is_employee(contact, tenant_location_id)
    contact.is_employee = is_employee
    contact.address_status = "warning" if is_employee and not contact.contact_addresses.exists() else ""
    return render(request, "contacts/detail.html", {"contact": contact})

@login_required
@permission_required("parties.view_contact", raise_exception=True)
def contact_vcard(request, pk):
    contact = get_object_or_404(Contact.objects.prefetch_related("email_addresses", "phone_numbers", "contact_addresses__address"), pk=pk)
    data = contact_payload(contact)
    lines = [
        "BEGIN:VCARD", "VERSION:3.0",
        f"UID:{_vcard_escape(contact.external_id or f'erp-contact-{contact.pk}')}",
        f"REV:{contact.updated_at.isoformat()}",
        f"N:{_vcard_escape(data['last_name'])};{_vcard_escape(data['first_name'])};{_vcard_escape(data['middle_name'])};{_vcard_escape(contact.salutation)};{_vcard_escape(data['name_suffix'])}",
        f"FN:{_vcard_escape(data['preferred_name'] or str(contact))}",
    ]
    if data["organization"]:
        lines.append(f"ORG:{_vcard_escape(data['organization'])}")
    if data["job_title"]:
        lines.append(f"TITLE:{_vcard_escape(data['job_title'])}")
    if contact.nickname:
        lines.append(f"NICKNAME:{_vcard_escape(contact.nickname)}")
    if contact.notes:
        lines.append(f"NOTE:{_vcard_escape(contact.notes)}")
    emails = list(contact.email_addresses.all())
    phones = list(contact.phone_numbers.all())
    for item in emails:
        label = _vcard_escape(item.label or "internet")
        lines.append(f"EMAIL;TYPE={label}{';PREF=1' if item.is_primary else ''}:{_vcard_escape(item.email)}")
    for item in phones:
        label = _vcard_escape(item.label or "voice")
        lines.append(f"TEL;TYPE={label}{';PREF=1' if item.is_primary else ''}:{_vcard_escape(item.phone)}")
    for item in contact.contact_addresses.all():
        address = item.address
        adr = ";".join(_vcard_escape(value) for value in ["", address.address_line2, address.address_line1, address.locality, address.administrative_area, address.postal_code, address.country_code])
        lines.append(f"ADR;TYPE={_vcard_escape(item.label or 'other')}{';PREF=1' if item.is_primary else ''}:{adr}")
    if data["website"]:
        lines.append(f"URL:{data['website']}")
    if data["birthday"]:
        lines.append(f"BDAY:{data['birthday'].replace('-', '')}")
    lines += ["END:VCARD", ""]
    response = HttpResponse("\r\n".join(_fold_vcard_lines(lines)), content_type="text/vcard; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="{contact.pk}.vcf"'
    return response

@login_required
@permission_required("parties.add_contact", raise_exception=True)
def contact_vcard_import(request):
    if request.method == "POST" and request.FILES.get("vcard"):
        try:
            raw_vcard = request.FILES["vcard"].read()
            contact = import_vcard(raw_vcard.decode("utf-8-sig"))
        except (UnicodeDecodeError, ValueError) as error:
            if isinstance(error, UnicodeDecodeError):
                error = ValueError("The vCard could not be read as UTF-8. Please export it again and retry.")
            return render(request, "contacts/vcard_import.html", {"import_error": str(error)})
        return redirect("contacts:detail", pk=contact.pk)
    return render(request, "contacts/vcard_import.html")

@login_required
@permission_required("parties.add_contact", raise_exception=True)
def contact_create(request):
    form = ContactForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        contact = form.save()
        record(request.user, "create", contact, f"Contact created: {contact}")
        return redirect("contacts:detail", pk=contact.pk)
    return render(request, "contacts/form.html", {"form": form})

@login_required
@permission_required("parties.change_contact", raise_exception=True)
def contact_edit(request, pk):
    contact = get_object_or_404(Contact, pk=pk)
    form = ContactForm(request.POST or None, request.FILES or None, instance=contact)
    if request.method == "POST" and form.is_valid():
        form.save()
        record(request.user, "update", contact, f"Contact updated: {contact}")
        return redirect("contacts:detail", pk=contact.pk)
    return render(request, "contacts/form.html", {"form": form, "contact": contact})

@login_required
@permission_required("parties.delete_contact", raise_exception=True)
def contact_delete(request, pk):
    contact = get_object_or_404(Contact, pk=pk)
    if request.method == "POST":
        record(request.user, "delete", contact, f"Contact deleted: {contact}")
        contact.delete()
        return redirect("contacts:list")
    return render(request, "contacts/delete.html", {"contact": contact})

@login_required
@permission_required("parties.add_contactemail", raise_exception=True)
def email_create(request, contact_pk):
    contact = get_object_or_404(Contact, pk=contact_pk)
    form = ContactEmailForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        item = form.save(commit=False)
        item.contact = contact
        if item.is_primary:
            contact.email_addresses.filter(is_primary=True).update(is_primary=False)
        item.save()
        return redirect("contacts:detail", pk=contact.pk)
    return render(request, "contacts/channel_form.html", {"form": form, "contact": contact, "title": "Add email address"})

@login_required
@permission_required("parties.change_contactemail", raise_exception=True)
def email_edit(request, contact_pk, pk):
    contact = get_object_or_404(Contact, pk=contact_pk)
    item = get_object_or_404(ContactEmail, pk=pk, contact=contact)
    form = ContactEmailForm(request.POST or None, instance=item)
    if request.method == "POST" and form.is_valid():
        if form.cleaned_data["is_primary"]:
            contact.email_addresses.exclude(pk=item.pk).filter(is_primary=True).update(is_primary=False)
        form.save()
        return redirect("contacts:detail", pk=contact.pk)
    return render(request, "contacts/channel_form.html", {"form": form, "contact": contact, "title": "Edit email address"})

def _channel_create(request, contact_pk, form_class, relation, title):
    contact = get_object_or_404(Contact, pk=contact_pk)
    form = form_class(request.POST or None)
    if request.method == "POST" and form.is_valid():
        item = form.save(commit=False)
        item.contact = contact
        relation.filter(is_primary=True).update(is_primary=False) if item.is_primary else None
        item.save()
        return redirect("contacts:detail", pk=contact.pk)
    return render(request, "contacts/channel_form.html", {"form": form, "contact": contact, "title": title})

@login_required
@permission_required("parties.add_contactphone", raise_exception=True)
def phone_create(request, contact_pk):
    contact = get_object_or_404(Contact, pk=contact_pk)
    return _channel_create(request, contact_pk, ContactPhoneForm, contact.phone_numbers, "Add phone number")

@login_required
@permission_required("parties.add_contactaddress", raise_exception=True)
def address_create(request, contact_pk):
    contact = get_object_or_404(Contact, pk=contact_pk)
    form = ContactAddressForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        location = form.cleaned_data["location"]
        if ContactAddress.objects.filter(address=location.address).exclude(contact=contact).exists():
            form.add_error("location", "This location is already assigned as an address to another contact.")
        else:
            item = form.save(commit=False)
            item.contact = contact
            item.address = location.address
            if item.is_primary:
                contact.contact_addresses.filter(is_primary=True).update(is_primary=False)
            item.save()
            return redirect("contacts:detail", pk=contact.pk)
    return render(request, "contacts/channel_form.html", {"form": form, "contact": contact, "title": "Add contact address"})

@login_required
@permission_required("parties.change_contactphone", raise_exception=True)
def phone_edit(request, contact_pk, pk):
    contact = get_object_or_404(Contact, pk=contact_pk)
    item = get_object_or_404(ContactPhone, pk=pk, contact=contact)
    form = ContactPhoneForm(request.POST or None, instance=item)
    if request.method == "POST" and form.is_valid():
        if form.cleaned_data["is_primary"]:
            contact.phone_numbers.exclude(pk=item.pk).filter(is_primary=True).update(is_primary=False)
        form.save()
        return redirect("contacts:detail", pk=contact.pk)
    return render(request, "contacts/channel_form.html", {"form": form, "contact": contact, "title": "Edit phone number"})

@login_required
@permission_required("parties.change_contactaddress", raise_exception=True)
def address_edit(request, contact_pk, pk):
    contact = get_object_or_404(Contact, pk=contact_pk)
    item = get_object_or_404(ContactAddress, pk=pk, contact=contact)
    form = ContactAddressForm(request.POST or None, instance=item)
    if request.method == "POST" and form.is_valid():
        location = form.cleaned_data["location"]
        if ContactAddress.objects.filter(address=location.address).exclude(pk=item.pk).exists():
            form.add_error("location", "This location is already assigned as an address to another contact.")
            return render(request, "contacts/channel_form.html", {"form": form, "contact": contact, "title": "Edit contact address"})
        if form.cleaned_data["is_primary"]:
            contact.contact_addresses.exclude(pk=item.pk).filter(is_primary=True).update(is_primary=False)
        item = form.save(commit=False)
        item.address = location.address
        item.save()
        return redirect("contacts:detail", pk=contact.pk)
    return render(request, "contacts/channel_form.html", {"form": form, "contact": contact, "title": "Edit contact address"})

def _channel_delete(request, contact_pk, pk, model):
    contact = get_object_or_404(Contact, pk=contact_pk)
    item = get_object_or_404(model, pk=pk, contact=contact)
    if request.method == "POST":
        item.delete()
        return redirect("contacts:detail", pk=contact.pk)
    return render(request, "contacts/channel_delete.html", {"contact": contact, "item": item})

@login_required
@permission_required("parties.delete_contactemail", raise_exception=True)
def email_delete(request, contact_pk, pk):
    return _channel_delete(request, contact_pk, pk, ContactEmail)

@login_required
@permission_required("parties.delete_contactphone", raise_exception=True)
def phone_delete(request, contact_pk, pk):
    return _channel_delete(request, contact_pk, pk, ContactPhone)

@login_required
@permission_required("parties.delete_contactaddress", raise_exception=True)
def address_delete(request, contact_pk, pk):
    return _channel_delete(request, contact_pk, pk, ContactAddress)
