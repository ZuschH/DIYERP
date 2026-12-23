from django.contrib import admin
from django.urls import include, path
from django.conf.urls.i18n import i18n_patterns
from core.modules import get_registered_modules
from core import views as core_views

urlpatterns = [path("admin/", admin.site.urls), path("i18n/", include("django.conf.urls.i18n")), path("", include("core.urls"))]
module_urls = [path(module.url_prefix, include(module.urlconf)) for module in get_registered_modules() if module.url_prefix and module.urlconf]
localized_patterns = [path("", include("core.urls")), *module_urls]
urlpatterns += i18n_patterns(path("", include("core.urls")), prefix_default_language=False)
urlpatterns += module_urls
for language_code, _ in __import__("config.settings", fromlist=["LANGUAGES"]).LANGUAGES:
    if language_code != "en-us":
        urlpatterns.append(path(f"{language_code}/", include(localized_patterns)))

