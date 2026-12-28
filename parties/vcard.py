def _label_from_parameters(parameters):
    preferred = {"HOME": "Home", "WORK": "Work", "CELL": "Cell", "MOBILE": "Cell", "OTHER": "Other"}
    found = []
    for parameter in parameters.split(";"):
        if parameter.upper().startswith("TYPE="):
            found.extend(value.strip().upper() for value in parameter[5:].split(","))
    for value in found:
        if value in preferred:
            return preferred[value]
    return found[0].capitalize() if found else ""

def _unescape(value):
    return value.replace("\\n", chr(10)).replace("\\;", ";").replace("\\,", ",").replace("\\\\", "\\")

def _country_code(value):
    value = (value or "").strip()
    if not value:
        return "DE"
    if len(value) == 2 and value.isalpha():
        return value.upper()
    names = {"GERMANY": "DE", "DEUTSCHLAND": "DE", "UNITED KINGDOM": "GB", "GREAT BRITAIN": "GB", "UNITED STATES": "US", "USA": "US", "FRANCE": "FR", "ITALY": "IT", "PORTUGAL": "PT", "JAPAN": "JP", "CHINA": "CN"}
    code = names.get(value.upper())
    if code:
        return code
    raise ValueError("The vCard contains an unsupported country value. Please use a two-letter country code and try again.")

def parse_vcard(text):
    values = {}
    emails = []
    phones = []
    addresses = []
    unfolded = []
    for raw_line in text.splitlines():
        if raw_line.startswith((" ", "	")) and unfolded:
            unfolded[-1] += raw_line[1:]
        else:
            unfolded.append(raw_line)
    for raw_line in unfolded:
        line = raw_line.strip()
        if not line or line in {"BEGIN:VCARD", "END:VCARD"}:
            continue
        key, separator, value = line.partition(":")
        if not separator:
            continue
        value = _unescape(value)
        name, _, params = key.partition(";")
        if name == "N":
            parts = value.split(";") + ["", "", "", "", ""]
            values.update({"last_name": parts[0], "first_name": parts[1], "middle_name": parts[2], "salutation": parts[3], "name_suffix": parts[4]})
        elif name == "FN":
            values["preferred_name"] = value
        elif name == "ORG":
            values["organization"] = value
        elif name == "TITLE":
            values["job_title"] = value
        elif name == "ROLE":
            values["job_title"] = value
        elif name == "NICKNAME":
            values["nickname"] = value
        elif name == "NOTE":
            values["notes"] = value
        elif name == "BDAY":
            values["birthday"] = value
        elif name == "UID":
            values["external_id"] = value
        elif name == "REV":
            values["external_updated_at"] = value
        elif name == "EMAIL":
            emails.append({"email": value, "label": _label_from_parameters(params)})
        elif name == "TEL":
            phones.append({"phone": value, "label": _label_from_parameters(params)})
        elif name == "ADR":
            parts = value.split(";") + ["", "", "", "", "", "", ""]
            addresses.append({"address_line1": parts[2], "address_line2": parts[1], "locality": parts[3], "administrative_area": parts[4], "postal_code": parts[5], "country_code": parts[6], "label": _label_from_parameters(params)})
    values["emails"] = emails
    values["phones"] = phones
    values["addresses"] = addresses
    return values
from datetime import date, datetime
from django.db import transaction
from .models import Address, Contact, ContactAddress, ContactEmail, ContactPhone



@transaction.atomic
def import_vcard(text):
    data = parse_vcard(text)
    external_id = data.get("external_id", "")
    if external_id and Contact.objects.filter(external_source="vcard", external_id=external_id).exists():
        raise ValueError("This vCard already exists as an imported contact. Please update the existing contact instead.")
    birthday = None
    if data.get("birthday"):
        birthday_value = data["birthday"].replace("-", "")
        if len(birthday_value) != 8 or not birthday_value.isdigit():
            raise ValueError("The vCard contains an invalid birthday. Please correct it and try again.")
        try:
            birthday = date(int(birthday_value[:4]), int(birthday_value[4:6]), int(birthday_value[6:]))
        except ValueError:
            raise ValueError("The vCard contains an invalid birthday. Please correct it and try again.")
    external_updated_at = None
    if data.get("external_updated_at"):
        try:
            external_updated_at = datetime.fromisoformat(data["external_updated_at"].replace("Z", "+00:00"))
        except ValueError:
            raise ValueError("The vCard contains an invalid revision timestamp. Please correct it and try again.")
    contact = Contact.objects.create(
        first_name=data.get("first_name", ""),
        salutation=data.get("salutation", ""),
        middle_name=data.get("middle_name", ""),
        last_name=data.get("last_name", ""),
        name_suffix=data.get("name_suffix", ""),
        preferred_name=data.get("preferred_name", ""),
        job_title=data.get("job_title", ""),
        nickname=data.get("nickname", ""),
        organization=data.get("organization", ""),
        notes=data.get("notes", ""),
        birthday=birthday,
        external_source="vcard",
        external_id=external_id,
        external_updated_at=external_updated_at,
    )
    for index, item in enumerate(data.get("emails", [])):
        ContactEmail.objects.create(contact=contact, email=item["email"], label=item.get("label", ""), is_primary=index == 0)
    for index, item in enumerate(data.get("phones", [])):
        ContactPhone.objects.create(contact=contact, phone=item["phone"], label=item.get("label", ""), is_primary=index == 0)
    for index, item in enumerate(data.get("addresses", [])):
        address = Address.objects.create(address_line1=item["address_line1"], address_line2=item.get("address_line2", ""), locality=item["locality"], administrative_area=item["administrative_area"], postal_code=item["postal_code"], country_code=_country_code(item["country_code"]))
        ContactAddress.objects.create(contact=contact, address=address, label=item.get("label", ""), is_primary=index == 0)
    return contact
