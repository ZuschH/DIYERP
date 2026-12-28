from django.urls import path
from . import views

app_name = "contacts"
urlpatterns = [
    path("", views.contact_list, name="list"),
    path("new/", views.contact_create, name="create"),
    path("import-vcard/", views.contact_vcard_import, name="vcard-import"),
    path("<int:pk>/", views.contact_detail, name="detail"),
    path("<int:pk>/vcard/", views.contact_vcard, name="vcard"),
    path("<int:pk>/edit/", views.contact_edit, name="edit"),
    path("<int:pk>/delete/", views.contact_delete, name="delete"),
    path("<int:contact_pk>/emails/new/", views.email_create, name="email-create"),
    path("<int:contact_pk>/emails/<int:pk>/edit/", views.email_edit, name="email-edit"),
    path("<int:contact_pk>/emails/<int:pk>/delete/", views.email_delete, name="email-delete"),
    path("<int:contact_pk>/phones/new/", views.phone_create, name="phone-create"),
    path("<int:contact_pk>/phones/<int:pk>/edit/", views.phone_edit, name="phone-edit"),
    path("<int:contact_pk>/phones/<int:pk>/delete/", views.phone_delete, name="phone-delete"),
    path("<int:contact_pk>/addresses/new/", views.address_create, name="address-create"),
    path("<int:contact_pk>/addresses/<int:pk>/edit/", views.address_edit, name="address-edit"),
    path("<int:contact_pk>/addresses/<int:pk>/delete/", views.address_delete, name="address-delete"),
]
