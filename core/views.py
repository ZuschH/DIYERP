from django.contrib.auth.decorators import login_required, permission_required
from django.contrib.auth import views as auth_views
from django.conf import settings
from django.core.mail import EmailMessage, get_connection
from django.utils.translation import get_supported_language_variant
from django.contrib.admin.views.decorators import staff_member_required
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from pathlib import Path
from html import escape
import re
from urllib.parse import urlsplit, urlunsplit
from datetime import datetime
from types import SimpleNamespace
from django.conf import settings
from django.http import JsonResponse, HttpResponse, HttpResponseRedirect
from django.db import connection
from django.db.models import Q
from django.utils import timezone
from django.utils import translation
from django.utils.translation import gettext as _
from django.conf import settings
from .forms import LanguagePreferenceForm, TenantAuthenticationForm, TranslationReviewForm, TranslationSuggestionForm, UserForm
from .models import AuditLog, SystemConfiguration, TenantMembership, TranslationSuggestion, User
from parties.models import Location
from .audit import record
from .dashboard import OK_STATUS, combine_statuses, get_translation_review_status, status_css
from .modules import get_registered_modules, get_search_definitions
from .currency import get_reference_rate


@login_required
def currency_rate(request):
    tenant_id = request.session.get("tenant_location_id")
    tenant = TenantMembership.objects.filter(user=request.user, location_id=tenant_id, active=True, location__is_tenant=True).select_related("location").first()
    base = tenant.location.currency_code if tenant else "EUR"
    quote = (request.GET.get("quote") or "EUR").upper()
    try:
        result = get_reference_rate(base, quote)
        result["timezone"] = tenant.location.timezone if tenant else settings.TIME_ZONE
        return JsonResponse(result)
    except Exception:
        return JsonResponse({"base": base, "quote": quote, "error": "rate_unavailable"}, status=503)
from .translation_catalogs import reset_translation, write_translation


class TenantLoginView(auth_views.LoginView):
    form_class = TenantAuthenticationForm
    template_name = "registration/login.html"

    def form_valid(self, form):
        response = super().form_valid(form)
        tenant = form.cleaned_data.get("tenant")
        if tenant:
            self.request.session["tenant_location_id"] = tenant.location_id
        return response


def tenant_options(request):
    username = request.GET.get("username", "").strip()
    memberships = TenantMembership.objects.filter(user__username=username, user__is_active=True, active=True, location__is_tenant=True, location__address_type="business").select_related("location")
    return JsonResponse({"tenants": [{"id": membership.pk, "label": str(membership)} for membership in memberships]})


@login_required
def dashboard(request):
    visible_modules = []
    for module in get_registered_modules():
        if module.permission and request.user.has_perm(module.permission):
            visible_modules.append(module)
        elif module.key == "core" and request.user.is_staff:
            visible_modules.append(module)
    module_cards = []
    master_data_modules = []
    for module in visible_modules:
        if module.key == "customers":
            continue
        status = module.status_provider(request.user, tenant_location_id=request.session.get("tenant_location_id")) if module.key == "contacts" and module.status_provider else (module.status_provider(request.user) if module.status_provider else OK_STATUS)
        card = {"module": module, "status": status, "status_css": status_css(status), "animate": status.severity == 3}
        if module.key in {"core", "products", "contacts", "companies", "documents"}:
            master_data_modules.append(card)
        else:
            module_cards.append(card)
    if master_data_modules:
        master_status = combine_statuses([card["status"] for card in master_data_modules])
        module_cards.insert(0, {"module": SimpleNamespace(label=_("Master data"), source_label="Master data", description=_("Core master data and system functions"), source_description="Core master data and system functions", url_name="master-data"), "status": master_status, "status_css": status_css(master_status), "animate": master_status.severity == 3})
    overall_status = combine_statuses([card["status"] for card in module_cards])
    overall_source = next((card["status"].source_text for card in module_cards if card["status"].severity == overall_status.severity and card["status"].source_text), "")
    return render(request, "core/dashboard.html", {"modules": module_cards, "overall_status": overall_status, "overall_source": overall_source})


def root_redirect(request):
    requested = request.user.preferred_language if request.user.is_authenticated else request.COOKIES.get("django_language")
    requested = requested or request.META.get("HTTP_ACCEPT_LANGUAGE", "").split(",", 1)[0].split(";", 1)[0]
    try:
        language = get_supported_language_variant(requested)
    except LookupError:
        language = settings.LANGUAGE_CODE
    return redirect(f"/{language}/")


@login_required
def master_data(request):
    cards = []
    for module in get_registered_modules():
        if module.key not in {"core", "products", "contacts", "companies", "documents"}:
            continue
        if module.permission and not request.user.has_perm(module.permission) and not (module.key == "core" and request.user.is_staff):
            continue
        status = module.status_provider(request.user, tenant_location_id=request.session.get("tenant_location_id")) if module.key == "contacts" and module.status_provider else (module.status_provider(request.user) if module.status_provider else OK_STATUS)
        cards.append({"module": module, "status": status, "status_css": status_css(status), "animate": status.severity == 3})
    return render(request, "core/master_data_v2.html", {"modules": cards})


def health(request):
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
        return JsonResponse({"status": "ok", "database": "ok"})
    except Exception:
        return JsonResponse({"status": "error", "database": "unavailable"}, status=503)


def favicon(request):
    svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="12" fill="#0b1628"/><path d="M16 45V19h8l8 13 8-13h8v26h-8V32l-8 12-8-12v13z" fill="#50d5ff"/></svg>'
    return HttpResponse(svg, content_type="image/svg+xml")


@login_required
def global_search(request):
    query = request.GET.get("q", "").strip()
    if len(query) < 2:
        return JsonResponse({"query": query, "results": []})
    results = []
    for definition in get_search_definitions():
        if definition.permission and not request.user.has_perm(definition.permission):
            continue
        filters = Q()
        for field in definition.search_fields:
            filters |= Q(**{f"{field}__icontains": query})
        if not filters:
            continue
        for obj in definition.model.objects.filter(filters).distinct()[:10]:
            title = str(getattr(obj, definition.title_field, ""))
            subtitle = " · ".join(str(getattr(obj, field, "")) for field in definition.subtitle_fields if getattr(obj, field, ""))
            tags = [str(getattr(obj, field, "")) for field in definition.tag_fields if getattr(obj, field, "")]
            results.append({"module": str(_(definition.module_label)), "title": title, "subtitle": subtitle, "tags": tags, "url": reverse(definition.url_name, args=[obj.pk])})
    return JsonResponse({"query": query, "results": results[:50]})


@login_required
def set_language(request):
    target = request.POST.get("next") or request.META.get("HTTP_REFERER", "/")
    if request.method == "POST":
        language = request.POST.get("language", "")
        if language in {code for code, _name in settings.LANGUAGES}:
            request.user.preferred_language = language
            request.user.save(update_fields=["preferred_language"])
            translation.activate(language)
            parsed = urlsplit(target)
            parts = parsed.path.strip("/").split("/") if parsed.path.strip("/") else []
            language_codes = {code for code, _name in settings.LANGUAGES}
            if parts and parts[0] in language_codes:
                parts.pop(0)
            localized_path = "/".join(parts)
            if language != settings.LANGUAGE_CODE:
                localized_path = f"{language}/{localized_path}" if localized_path else language
            target = urlunsplit((parsed.scheme, parsed.netloc, f"/{localized_path}/", parsed.query, parsed.fragment)) if parsed.scheme or parsed.netloc else f"/{localized_path}/"
    return HttpResponseRedirect(target or reverse("dashboard"))


@login_required
def profile(request):
    form = LanguagePreferenceForm(request.POST or None, instance=request.user)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        record(request.user, "update", user, f"Language preference changed: {user.preferred_language}")
        return redirect("profile")
    return render(request, "core/profile.html", {"form": form})


@login_required
@permission_required("parties.change_location", raise_exception=True)
def system_overview(request):
    translation_status = get_translation_review_status(request.user)
    return render(request, "core/system/overview.html", {"translation_status": translation_status, "translation_status_css": status_css(translation_status)})


@login_required
@permission_required("parties.change_location", raise_exception=True)
def tenant_management(request):
    if request.method == "POST":
        location = get_object_or_404(Location, pk=request.POST.get("location"), address_type="business")
        action = request.POST.get("action")
        if action == "toggle":
            location.is_tenant = not location.is_tenant
            location.save(update_fields=["is_tenant"])
            if not location.is_tenant:
                TenantMembership.objects.filter(location=location).update(active=False)
        elif action == "membership":
            user = get_object_or_404(User, pk=request.POST.get("user"))
            membership, _ = TenantMembership.objects.get_or_create(user=user, location=location)
            membership.active = request.POST.get("enabled") == "1"
            membership.save(update_fields=["active", "updated_at"])
        return redirect("tenant-management")
    locations = Location.objects.filter(address_type="business").select_related("company").prefetch_related("tenant_memberships__user")
    for location in locations:
        location.authorized_user_ids = {membership.user_id for membership in location.tenant_memberships.all() if membership.active}
    users = User.objects.filter(is_active=True).order_by("username")
    return render(request, "core/system/tenants.html", {"locations": locations, "users": users})


@login_required
@permission_required("parties.change_location", raise_exception=True)
def system_configuration(request):
    defaults = [
        ("database", "DB_ENGINE", False), ("database", "DB_NAME", False),
        ("database", "DB_HOST", False), ("database", "DB_PORT", False),
        ("smtp", "EMAIL_HOST", False), ("smtp", "EMAIL_PORT", False),
        ("smtp", "EMAIL_HOST_USER", False), ("smtp", "EMAIL_HOST_PASSWORD", True),
        ("smtp", "EMAIL_USE_TLS", False), ("smtp", "DEFAULT_FROM_EMAIL", False),
        ("storage", "MEDIA_ROOT", False), ("storage", "MEDIA_URL", False),
    ]
    known_values = {"DB_ENGINE": settings.DATABASES["default"].get("ENGINE", ""), "DB_NAME": str(settings.DATABASES["default"].get("NAME", "")), "DB_HOST": settings.DATABASES["default"].get("HOST", ""), "DB_PORT": str(settings.DATABASES["default"].get("PORT", "")), "EMAIL_HOST": settings.EMAIL_HOST, "EMAIL_PORT": str(settings.EMAIL_PORT), "EMAIL_HOST_USER": settings.EMAIL_HOST_USER, "EMAIL_USE_TLS": "true" if settings.EMAIL_USE_TLS else "false", "DEFAULT_FROM_EMAIL": settings.DEFAULT_FROM_EMAIL, "MEDIA_ROOT": str(settings.MEDIA_ROOT), "MEDIA_URL": settings.MEDIA_URL}
    for category, key, is_secret in defaults:
        configuration, _ = SystemConfiguration.objects.get_or_create(key=key, defaults={"category": category, "is_secret": is_secret})
        if not configuration.value and not configuration.is_secret and known_values.get(key):
            configuration.value = known_values[key]
            configuration.save(update_fields=["value", "updated_at"])
    configurations = list(SystemConfiguration.objects.all())
    choices = {"DB_ENGINE": [("django.db.backends.sqlite3", "SQLite"), ("django.db.backends.postgresql", "PostgreSQL"), ("django.db.backends.mysql", "MySQL")], "EMAIL_USE_TLS": [("true", "Enabled"), ("false", "Disabled")]}
    for configuration in configurations:
        configuration.select_choices = choices.get(configuration.key)
    status_message = ""
    if request.method == "POST":
        if request.POST.get("action") == "test_email":
            if request.user.email:
                try:
                    config_values = {item.key: item.value for item in configurations}
                    connection = get_connection(
                        backend=settings.EMAIL_BACKEND,
                        host=config_values.get("EMAIL_HOST") or settings.EMAIL_HOST,
                        port=int(config_values.get("EMAIL_PORT") or settings.EMAIL_PORT),
                        username=config_values.get("EMAIL_HOST_USER") or settings.EMAIL_HOST_USER,
                        password=next((item.value for item in configurations if item.key == "EMAIL_HOST_PASSWORD"), "") or settings.EMAIL_HOST_PASSWORD,
                        use_tls=(config_values.get("EMAIL_USE_TLS", "true").lower() == "true"),
                        fail_silently=False,
                    )
                    sender = config_values.get("DEFAULT_FROM_EMAIL") or settings.DEFAULT_FROM_EMAIL
                    EmailMessage("ERP test email", "This is a test email from the ERP system.", sender, [request.user.email], connection=connection).send()
                    status_message = f"Test email sent to {request.user.email}."
                except Exception as error:
                    status_message = f"Test email failed: {error}"
            else:
                status_message = "The signed-in user has no email address."
            return render(request, "core/system/configuration.html", {"configurations": configurations, "status_message": status_message})
        for configuration in configurations:
            value = request.POST.get(f"config_{configuration.pk}", "")
            if not configuration.is_secret or value:
                configuration.value = value
                configuration.save(update_fields=["value", "updated_at"])
        return redirect("system-configuration")
    return render(request, "core/system/configuration.html", {"configurations": configurations, "status_message": status_message})


def _documentation_files():
    docs_dir = Path(settings.BASE_DIR) / "docs"
    return sorted(docs_dir.glob("*.md"))


@login_required
def documentation_list(request):
    documents = []
    for path in _documentation_files():
        lines = [line.strip() for line in path.read_text(encoding="utf-8").splitlines()]
        summary = next((line for line in lines if line and not line.startswith("#") and not line.startswith("``")), "")
        documents.append({"name": path.stem.lower(), "title": _(path.stem.replace("_", " ").replace("-", " ").title()), "summary": _(summary), "updated_at": datetime.fromtimestamp(path.stat().st_mtime)})
    return render(request, "core/system/documentation_list.html", {"documents": documents})


@login_required
def documentation_detail(request, name):
    document = next((path for path in _documentation_files() if path.stem.casefold() == name.casefold()), None)
    if document is None:
        from django.http import Http404
        raise Http404
    document_title = document.stem.replace("_", " ").replace("-", " ").title()
    return render(request, "core/system/documentation_detail.html", {"document_title": _(document_title), "document_html": _render_markdown(document.read_text(encoding="utf-8"))})


@login_required
def documentation_short_list(request):
    return redirect("documentation-list")


@login_required
def documentation_short_detail(request, name):
    return redirect("documentation-detail", name=name)


def _render_markdown(source):
    output, in_code, list_tag = [], False, None

    def translated_element(tag, text):
        source_text = text.strip()
        key = "ui.doc.{}.".format(tag) + re.sub(r"[^a-z0-9]+", "-", source_text.lower()).strip("-")[:100]
        rendered_text = _(source_text)
        inline_code = re.findall(r"`([^`]+)`", source_text)
        if inline_code:
            rendered_text = re.sub(
                r"`([^`]+)`",
                lambda match, values=iter(inline_code): f"`{next(values, match.group(1))}`",
                rendered_text,
            )
        inline_link = re.fullmatch(r"\[([^]]+)\]\(([^)]+)\)", source_text)
        content = (f'<a href="{escape(inline_link.group(2))}">{escape(_(inline_link.group(1)))}</a>' if inline_link else escape(rendered_text))
        return (
            f'<{tag} data-i18n-key="{escape(key)}" '
            f'data-i18n-source="{escape(source_text)}">{content}</{tag}>'
        )

    for line in source.splitlines():
        if line.startswith("```"):
            if list_tag:
                output.append(f"</{list_tag}>"); list_tag = None
            output.append("</code></pre>" if in_code else "<pre><code>"); in_code = not in_code
        elif in_code: output.append(escape(line) + "\n")
        elif line.startswith("- ") or re.match(r"^\d+\. ", line):
            current_tag = "ul" if line.startswith("- ") else "ol"
            if list_tag != current_tag:
                if list_tag: output.append(f"</{list_tag}>")
                output.append(f"<{current_tag}>"); list_tag = current_tag
            item_text = line[2:] if current_tag == "ul" else re.sub(r"^\d+\. ", "", line)
            output.append(translated_element("li", item_text))
        elif line.startswith("# ") or line.startswith("## ") or line.strip():
            if list_tag:
                output.append(f"</{list_tag}>"); list_tag = None
            if line.startswith("# "): output.append(translated_element("h1", line[2:]))
            elif line.startswith("## "): output.append(translated_element("h2", line[3:]))
            elif line.startswith("### "): output.append(translated_element("h3", line[4:]))
            elif line.strip(): output.append(translated_element("p", line))
    if list_tag: output.append(f"</{list_tag}>")
    if in_code: output.append("</code></pre>")
    return "\n".join(output)


@staff_member_required
def user_list(request):
    users = User.objects.select_related("contact").prefetch_related("groups").order_by("username")
    for user in users:
        user.display_email = user.email or (user.contact.email if user.contact else "")
    return render(request, "core/users/list.html", {"users": users})


@staff_member_required
def user_create(request):
    form = UserForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        record(request.user, "create", user, f"User created: {user.username}")
        return redirect("user-list")
    return render(request, "core/users/form.html", {"form": form})


@staff_member_required
def user_edit(request, pk):
    user = get_object_or_404(User, pk=pk)
    form = UserForm(request.POST or None, instance=user)
    if request.method == "POST" and form.is_valid():
        if user.pk == request.user.pk and not form.cleaned_data["is_active"]:
            form.add_error("is_active", "The currently signed-in user cannot deactivate their own account.")
        else:
            user = form.save()
            record(request.user, "update", user, f"User updated: {user.username}")
            return redirect("user-list")
    return render(request, "core/users/form.html", {"form": form, "edited_user": user})

@staff_member_required
def audit_list(request):
    query = request.GET.get("q", "").strip()
    action = request.GET.get("action", "")
    entries = AuditLog.objects.select_related("actor")
    if query:
        from django.db.models import Q
        entries = entries.filter(Q(summary__icontains=query) | Q(model_name__icontains=query) | Q(object_id__icontains=query))
    if action in {"create", "update", "delete"}:
        entries = entries.filter(action=action)
    from django.core.paginator import Paginator
    page = Paginator(entries, 50).get_page(request.GET.get("page"))
    return render(request, "core/audit/list.html", {"entries": page, "page_obj": page, "query": query, "action": action})


@login_required
@permission_required("core.view_translationsuggestion", raise_exception=True)
def translation_list(request):
    show_all = request.session.get("translation_review_show_all", False)
    if "show_all" in request.GET:
        show_all = request.GET.get("show_all") == "1"
        request.session["translation_review_show_all"] = show_all
    suggestions = TranslationSuggestion.objects.select_related("submitted_by")
    if not show_all:
        suggestions = suggestions.filter(status="pending")
    return render(request, "core/translations/list.html", {"suggestions": suggestions, "show_all": show_all})


@login_required
@permission_required("core.change_translationsuggestion", raise_exception=True)
def translation_review(request, pk):
    suggestion = get_object_or_404(TranslationSuggestion, pk=pk)
    form = TranslationReviewForm(request.POST or None, instance=suggestion)
    if request.method == "POST" and form.is_valid():
        suggestion = form.save(commit=False)
        suggestion.status = "approved" if request.POST.get("decision") == "approve" else "rejected"
        suggestion.reviewed_by = request.user
        suggestion.reviewed_at = timezone.now()
        suggestion.save()
        if suggestion.status == "approved":
            write_translation(
                suggestion.source_language,
                suggestion.target_language,
                suggestion.source_text,
                suggestion.reviewed_text or suggestion.suggested_text,
                suggestion.context_key,
            )
        record(request.user, "update", suggestion, f"Translation {suggestion.status}: {suggestion.context_key or suggestion.target_language}")
        return redirect("translation-list")
    return render(request, "core/translations/review.html", {"suggestion": suggestion, "form": form})


@login_required
def translation_delete(request, pk):
    if not request.user.is_superuser:
        raise PermissionDenied
    if request.method != "POST":
        return redirect("translation-list")
    suggestion = get_object_or_404(TranslationSuggestion, pk=pk)
    label = suggestion.context_key or suggestion.target_language
    record(request.user, "delete", suggestion, f"Translation suggestion deleted: {label}")
    suggestion.delete()
    return redirect("translation-list")


@login_required
def translation_reset(request, pk):
    if not request.user.is_superuser:
        raise PermissionDenied
    if request.method != "POST":
        return redirect("translation-list")
    suggestion = get_object_or_404(TranslationSuggestion, pk=pk, status="approved")
    reset_translation(suggestion.source_language, suggestion.target_language, suggestion.source_text)
    record(request.user, "update", suggestion, f"Translation reset to English: {suggestion.context_key or suggestion.target_language}")
    return redirect("translation-list")


@login_required
@permission_required("core.add_translationsuggestion", raise_exception=True)
def translation_suggest(request):
    initial = {
        "context_key": request.GET.get("key", ""),
        "source_text": request.GET.get("text", ""),
        "source_language": request.GET.get("source", "en-us"),
        "target_language": request.GET.get("target", ""),
    }
    source_text = initial["source_text"].lower()
    if "contact(s) missing phone or email" in source_text or "companies issues found" in source_text:
        return redirect("dashboard")
    form = TranslationSuggestionForm(request.POST or None, initial=initial)
    if request.method == "POST" and form.is_valid():
        suggestion = form.save(commit=False)
        suggestion.submitted_by = request.user
        suggestion.save()
        record(request.user, "create", suggestion, f"Translation suggestion: {suggestion.context_key}")
        return redirect("translation-list")
    return render(request, "core/translations/suggest.html", {"form": form})

