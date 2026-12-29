from django.contrib.auth import views as auth_views
from django.urls import include, path
from . import forms, views

urlpatterns = [
    path("favicon.ico", views.favicon, name="favicon"),
    path("health/", views.health, name="health"),
    path("set-language/", views.set_language, name="set_language"),
    path("profile/", views.profile, name="profile"),
    path("search/", views.global_search, name="global-search"),
    path("system/", views.system_overview, name="system-overview"),
    path("system/tenants/", views.tenant_management, name="tenant-management"),
    path("system/configuration/", views.system_configuration, name="system-configuration"),
    path("master-data/", views.master_data, name="master-data"),
    path("system/docs/", views.documentation_list, name="documentation-list"),
    path("system/docs/<slug:name>/", views.documentation_detail, name="documentation-detail"),
    path("docs/", views.documentation_short_list, name="documentation-short-list"),
    path("docs", views.documentation_short_list, name="documentation-short-list-no-slash"),
    path("docs/<slug:name>/", views.documentation_short_detail, name="documentation-short-detail"),
    path("", views.dashboard, name="dashboard"),
    path("users/", views.user_list, name="user-list"),
    path("users/new/", views.user_create, name="user-create"),
    path("users/<int:pk>/edit/", views.user_edit, name="user-edit"),
    path("audit/", views.audit_list, name="audit-list"),
    path("translations/", views.translation_list, name="translation-list"),
    path("translations/<int:pk>/", views.translation_review, name="translation-review"),
    path("translations/<int:pk>/delete/", views.translation_delete, name="translation-delete"),
    path("translations/<int:pk>/reset/", views.translation_reset, name="translation-reset"),
    path("translations/suggestion/", views.translation_suggest, name="translation-suggest"),
    path("login/", views.TenantLoginView.as_view(), name="login"),
    path("login/tenants/", views.tenant_options, name="tenant-options"),
    path("password-reset/", auth_views.PasswordResetView.as_view(form_class=forms.ContactPasswordResetForm, template_name="registration/password_reset_form.html", email_template_name="registration/password_reset_email.txt"), name="password_reset"),
    path("password-reset/done/", auth_views.PasswordResetDoneView.as_view(template_name="registration/password_reset_done.html"), name="password_reset_done"),
    path("reset/<uidb64>/<token>/", auth_views.PasswordResetConfirmView.as_view(template_name="registration/password_reset_confirm.html"), name="password_reset_confirm"),
    path("reset/done/", auth_views.PasswordResetCompleteView.as_view(template_name="registration/password_reset_complete.html"), name="password_reset_complete"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
]

