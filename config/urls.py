from django.contrib import admin
from django.urls import include, path
from django.conf.urls.i18n import i18n_patterns
from core.modules import get_registered_modules


urlpatterns = [
    path("admin/", admin.site.urls),
    path("i18n/", include("django.conf.urls.i18n")),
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
