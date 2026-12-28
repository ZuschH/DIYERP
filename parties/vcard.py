def parse_vcard(text):
    values = {}
    emails = []
    phones = []
    addresses = []
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line in {"BEGIN:VCARD", "END:VCARD"}:
            continue
        key, separator, value = line.partition(":")
        if not separator:
            continue
        name, _, params = key.partition(";")
        if name == "N":
            parts = value.split(";") + ["", "", "", ""]
            values.update({"last_name": parts[0], "first_name": parts[1], "middle_name": parts[2], "name_suffix": parts[3]})
        elif name == "FN":
            values["preferred_name"] = value
        elif name == "ORG":
            values["organization"] = value
        elif name == "TITLE":
            values["job_title"] = value
        elif name == "BDAY":
            values["birthday"] = value
        elif name == "EMAIL":
            emails.append({"email": value, "parameters": params})
        elif name == "TEL":
            phones.append({"phone": value, "parameters": params})
        elif name == "ADR":
            parts = value.split(";") + ["", "", "", "", "", "", ""]
            addresses.append({"address_line1": parts[2], "locality": parts[3], "administrative_area": parts[4], "postal_code": parts[5], "country_code": parts[6], "parameters": params})
    values["emails"] = emails
    values["phones"] = phones
    values["addresses"] = addresses
    return values
from datetime import date
from django.db import transaction
from .models import Address, Contact, ContactAddress, ContactEmail, ContactPhone



@transaction.atomic
def import_vcard(text):
    data = parse_vcard(text)
    birthday = None
    if data.get("birthday") and len(data["birthday"]) == 8:
        birthday = date(int(data["birthday"][:4]), int(data["birthday"][4:6]), int(data["birthday"][6:]))
    contact = Contact.objects.create(
        first_name=data.get("first_name", ""),
        middle_name=data.get("middle_name", ""),
        last_name=data.get("last_name", ""),
        name_suffix=data.get("name_suffix", ""),
        preferred_name=data.get("preferred_name", ""),
        job_title=data.get("job_title", ""),
        organization=data.get("organization", ""),
        birthday=birthday,
    )
    for index, item in enumerate(data.get("emails", [])):
        ContactEmail.objects.create(contact=contact, email=item["email"], label=item.get("parameters", ""), is_primary=index == 0)
    for index, item in enumerate(data.get("phones", [])):
        ContactPhone.objects.create(contact=contact, phone=item["phone"], label=item.get("parameters", ""), is_primary=index == 0)
    for index, item in enumerate(data.get("addresses", [])):
        address = Address.objects.create(address_line1=item["address_line1"], locality=item["locality"], administrative_area=item["administrative_area"], postal_code=item["postal_code"], country_code=item["country_code"] or "DE")
        ContactAddress.objects.create(contact=contact, address=address, label=item.get("parameters", ""), is_primary=index == 0)
    return contact
