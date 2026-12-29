from dataclasses import dataclass


@dataclass(frozen=True)
class StatusIssue:
    severity: str
    code: str
    message: str
    target_url: str = ""


def highest_priority(issues):
    priorities = {"": 0, "info": 1, "warning": 2, "danger": 3}
    return max(issues, key=lambda issue: priorities[issue.severity], default=None)


def company_has_primary_contact(company):
    return company.contact_links.filter(is_primary=True).exists() or company.locations.filter(contact_links__is_primary=True).exists()


def location_issues(location, *, contact_create_url=""):
    issues = []
    if location.address_type == "business" and not location.contact_links.filter(is_primary=True).exists():
        issues.append(StatusIssue("danger", "location.primary_contact", "Primary contact missing", contact_create_url))
    if location.address_type == "business" and not all([location.legal_name, location.tax_identifier, location.registration_number, location.address.country_code]):
        issues.append(StatusIssue("warning", "location.commercial_data", "Commercial data incomplete"))
    if location.address_type == "business" and not all([location.central_phone, location.central_email, location.website_url, location.address.address_line1, location.address.postal_code, location.address.locality]):
        issues.append(StatusIssue("info", "location.contact_data", "Contact or address data incomplete"))
    return issues


def company_issues(company, *, location_create_url="", contact_create_url=""):
    issues = []
    if not company.locations.exists():
        issues.append(StatusIssue("danger", "company.locations", "No location assigned", location_create_url))
    if not company_has_primary_contact(company):
        issues.append(StatusIssue("danger", "company.primary_contact", "Primary contact missing", contact_create_url))
    return issues
