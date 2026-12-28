import hashlib
import json


def sync_hash(values):
    """Return a stable SHA-256 hash for a serializable synchronization payload."""
    payload = json.dumps(values, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def contact_payload(contact):
    emails = list(contact.email_addresses.all())
    phones = list(contact.phone_numbers.all())
    primary_email = next((item.email for item in emails if item.is_primary), emails[0].email if emails else "")
    primary_phone = next((item.phone for item in phones if item.is_primary), phones[0].phone if phones else "")
    return {
        "first_name": contact.first_name,
        "middle_name": contact.middle_name,
        "last_name": contact.last_name,
        "name_suffix": contact.name_suffix,
        "nickname": contact.nickname,
        "preferred_name": contact.preferred_name,
        "job_title": contact.job_title,
        "department": contact.department,
        "organization": contact.organization,
        "email": primary_email,
        "phone": primary_phone,
        "website": contact.website,
        "birthday": contact.birthday.isoformat() if contact.birthday else None,
    }


def channel_payload(channel):
    return {
        "type": channel.__class__.__name__,
        "label": channel.label,
        "is_primary": channel.is_primary,
        "value": getattr(channel, "email", None) or getattr(channel, "phone", None) or str(getattr(channel, "address", "")),
    }
