from django.contrib import admin
from django.urls import include, path
from django.conf.urls.i18n import i18n_patterns
from core.modules import get_registered_modules
from core import views as core_views


urlpatterns = [
    path("", core_views.root_redirect, name="root-redirect"),
    path("admin/", admin.site.urls),
    path("i18n/", include("django.conf.urls.i18n")),
    path("search/", core_views.global_search, name="global-search-root"),
    path("favicon.ico", core_views.favicon, name="favicon-root"),
    path("currency-rate/", core_views.currency_rate, name="currency-rate-root"),
]

module_urls = [
    path(module.url_prefix, include(module.urlconf))
    for module in get_registered_modules()
    if module.url_prefix and module.urlconf
]

urlpatterns += i18n_patterns(
    path("", include("core.urls")),
    *module_urls,
    prefix_default_language=False,
)
