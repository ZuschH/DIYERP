from .modules import get_registered_modules
from django.conf import settings
from django.utils.translation import gettext as _
from django.core.exceptions import ObjectDoesNotExist


def navigation(request):
    modules = []
    if request.user.is_authenticated:
        for module in get_registered_modules():
            if module.key == "core" and request.user.is_staff:
                modules.append(module)
            elif module.permission and request.user.has_perm(module.permission):
                modules.append(module)
    selected = _("Dashboard")
    path = request.path_info.strip("/").split("/")
    if path and path[0] in {code for code, _name in settings.LANGUAGES}:
        path = path[1:]
    if path:
        for module in modules:
            if module.url_prefix and module.url_prefix.rstrip("/") == path[0]:
                selected = module.label
                break
        if path[0] == "products" and (len(path) == 1 or path[1] != "articles"):
            sales_module = next((module for module in modules if module.key == "sales"), None)
            if sales_module:
                selected = sales_module.label
        if path[0] in {"system", "users", "audit", "translations", "profile", "password-reset"}:
            selected = _("System")
    active_tenant = None
    if request.user.is_authenticated:
        tenant_id = request.session.get("tenant_location_id")
        if tenant_id:
            from .models import TenantMembership
            membership = TenantMembership.objects.filter(user=request.user, location_id=tenant_id, active=True, location__is_tenant=True, location__address_type="business").select_related("location", "location__company").first()
            if membership:
                active_tenant = membership.location
            else:
                request.session.pop("tenant_location_id", None)
    if active_tenant:
        selected = f"{selected} · {active_tenant.name}"
    return {"navigation_modules": modules, "selected_navigation_label": selected, "breadcrumb_items": _breadcrumbs(request), "active_tenant": active_tenant}


def _breadcrumbs(request):
    path = request.path_info.strip("/")
    if not path:
        return []
    parts = path.split("/")
    language_codes = {code for code, _name in settings.LANGUAGES}
    prefix = ""
    if parts and parts[0] in language_codes:
        prefix = f"/{parts.pop(0)}"
    if not parts:
        return []
    module_segment = parts[0] if parts else ""
    labels = {"master-data": _("Master data"), "users": _("Users"), "new": _("New"), "edit": _("Edit"), "profile": _("Profile"), "audit": _("Audit"), "translations": _("Translations"), "suggestion": _("Suggestion"), "customers": _("Customers"), "products": _("Products"), "password-reset": _("Password reset"), "done": _("Done"), "login": _("Sign in"), "logout": _("Log out")}
    detail_label = None
    labels["delete"] = _("Delete")
    match = getattr(request, "resolver_match", None)
    if match and match.kwargs.get("pk"):
        try:
            if match.url_name in {"detail", "edit", "delete"} and module_segment == "products":
                from products.models import Product
                detail_label = str(Product.objects.get(pk=match.kwargs["pk"]))
            elif match.url_name in {"detail", "edit", "delete"} and module_segment == "customers":
                from customers.models import Customer
                detail_label = str(Customer.objects.get(pk=match.kwargs["pk"]))
            elif match.url_name == "user-edit":
                from .models import User
                detail_label = str(User.objects.get(pk=match.kwargs["pk"]))
        except ObjectDoesNotExist:
            detail_label = None
    # Companies use nested URL segments; build these breadcrumbs from the
    # actual records so collection segments never become dead links.
    if match and parts[0] == "companies":
        try:
            from parties.models import Company, Location
            location = None
            location_pk = match.kwargs.get("location_pk")
            if location_pk is None and match.url_name in {"location-detail", "location-edit", "location-delete"}:
                location_pk = match.kwargs.get("pk")
            if location_pk:
                location = Location.objects.select_related("company").get(pk=location_pk)
                company = location.company
            else:
                company = Company.objects.get(pk=match.kwargs.get("company_pk") or match.kwargs.get("pk"))
            items = [{"label": _("Dashboard"), "url": f"{prefix}/"}, {"label": _("Master data"), "url": f"{prefix}/master-data/"}, {"label": _("Companies"), "url": f"{prefix}/companies/"}]
            if company is not None:
                items.append({"label": company.name, "url": f"{prefix}/companies/{company.pk}/"})
            if location is None and match.kwargs.get("pk") and match.url_name.startswith("location-"):
                location = Location.objects.get(pk=match.kwargs["pk"], company=company)
            if location is not None:
                location_url = f"{prefix}/companies/locations/{location.pk}/"
                items.append({"label": location.name, "url": location_url})
            if match.url_name.endswith("-edit") or match.url_name.endswith("-create"):
                items.append({"label": labels.get("edit" if match.url_name.endswith("-edit") else "new"), "url": request.path_info, "current": True})
            else:
                items[-1]["current"] = True
            return items
        except (Company.DoesNotExist, Location.DoesNotExist, TypeError, ValueError):
            pass
    if match and parts[0] == "contacts" and (match.url_name in {"detail", "edit", "delete"} or match.url_name in {"email-create", "email-edit", "email-delete", "phone-create", "phone-edit", "phone-delete", "address-create", "address-edit", "address-delete"}):
        try:
            from parties.models import Contact
            contact = Contact.objects.get(pk=match.kwargs.get("contact_pk") or match.kwargs["pk"])
            items = [
                {"label": _("Dashboard"), "url": f"{prefix}/"},
                {"label": _("Master data"), "url": f"{prefix}/master-data/"},
                {"label": _("Contacts"), "url": f"{prefix}/contacts/"},
                {"label": str(contact), "url": f"{prefix}/contacts/{contact.pk}/"},
            ]
            channel_labels = {"email": _("Email addresses"), "phone": _("Phone numbers"), "address": _("Contact addresses")}
            if match.url_name not in {"detail"}:
                if match.url_name.startswith("email-"): items.append({"label": channel_labels["email"], "url": f"{prefix}/contacts/{contact.pk}/"})
                elif match.url_name.startswith("phone-"): items.append({"label": channel_labels["phone"], "url": f"{prefix}/contacts/{contact.pk}/"})
                elif match.url_name.startswith("address-"): items.append({"label": channel_labels["address"], "url": f"{prefix}/contacts/{contact.pk}/"})
                action = "edit" if match.url_name.endswith("-edit") else "delete" if match.url_name.endswith("-delete") else "new"
                items.append({"label": labels.get(action, action.title()), "url": request.path_info, "current": True})
            else:
                items[-1]["current"] = True
            return items
        except (Contact.DoesNotExist, KeyError, TypeError, ValueError):
            pass
    if match and match.url_name == "user-edit":
        try:
            from .models import User
            user = User.objects.get(pk=match.kwargs["pk"])
            return [
                {"label": _("Dashboard"), "url": f"{prefix}/"},
                {"label": _("Master data"), "url": f"{prefix}/master-data/"},
                {"label": _("System"), "url": f"{prefix}/system/"},
                {"label": _("Users"), "url": f"{prefix}/users/"},
                {"label": user.username, "url": f"{prefix}/users/", "current": False},
                {"label": labels["edit"], "url": request.path_info, "current": True},
            ]
        except (User.DoesNotExist, KeyError, TypeError, ValueError):
            pass
    if match and parts[0] == "products" and (match.url_name == "articles" or match.url_name.startswith("article-")):
        try:
            from products.models import Article, ArticleComponent, ArticleDocument
            items = [{"label": _("Dashboard"), "source_label": "Dashboard", "url": f"{prefix}/"}, {"label": _("Master data"), "source_label": "Master data", "url": f"{prefix}/master-data/"}, {"label": _("Articles"), "source_label": "Articles", "url": f"{prefix}/products/articles/"}]
            article = None
            if match.url_name in {"article-detail", "article-edit", "article-delete", "article-release", "article-document-create", "article-component-create"}:
                article = Article.objects.get(pk=match.kwargs["pk"])
            elif match.url_name.startswith("article-document-"):
                article = ArticleDocument.objects.select_related("article").get(pk=match.kwargs["pk"]).article
            elif match.url_name.startswith("article-component-"):
                article = ArticleComponent.objects.select_related("assembly").get(pk=match.kwargs["pk"]).assembly
            if article is not None:
                items.append({"label": str(article), "url": f"{prefix}/products/articles/{article.pk}/"})
            if match.url_name == "articles":
                items[-1]["current"] = True
            elif match.url_name == "article-detail":
                items[-1]["current"] = True
            else:
                action = "edit" if match.url_name.endswith("-edit") else "delete" if match.url_name.endswith("-delete") else "new" if match.url_name.endswith("-create") else "release"
                items.append({"label": labels.get(action, action.title()), "url": request.path_info, "current": True})
            return items
        except (Article.DoesNotExist, ArticleDocument.DoesNotExist, ArticleComponent.DoesNotExist, KeyError, TypeError, ValueError):
            pass
    items = [{"label": _("Dashboard"), "url": f"{prefix}/"}]
    system_categories = {"system", "users", "audit", "translations", "profile", "password-reset"}
    # Articles are handled by the dedicated branch above.  The old Products
    # area is now a sales workspace and must not inherit a Master data crumb.
    master_data_categories = system_categories | {"customers", "contacts", "companies", "documents"}
    if parts and parts[0] in master_data_categories:
        items.append({"label": _("Master data"), "url": f"{prefix}/master-data/"})
    if parts and parts[0] in system_categories:
        items.append({"label": _("System"), "url": f"{prefix}/system/"})
        if parts[0] == "system":
            parts = parts[1:]
    current = ""
    for part in parts:
        current += f"/{part}"
        label = detail_label if part.isdigit() and detail_label else labels.get(part, part.replace("-", " ").title())
        items.append({"label": label, "url": f"{prefix}{current}"})
    items[-1]["current"] = True
    return items
