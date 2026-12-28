from django.urls import path
from . import views

app_name = "companies"
urlpatterns = [
    path("", views.company_list, name="list"),
    path("new/", views.company_create, name="create"),
    path("locations/private/new/", views.private_location_create, name="private-location-create"),
    path("locations/private/<int:pk>/edit/", views.private_location_edit, name="private-location-edit"),
    path("locations/private/<int:pk>/delete/", views.private_location_delete, name="private-location-delete"),
    path("locations/<int:pk>/", views.location_detail, name="location-detail"),
    path("<int:pk>/", views.company_detail, name="detail"),
    path("<int:pk>/edit/", views.company_edit, name="edit"),
    path("<int:pk>/delete/", views.company_delete, name="delete"),
    path("<int:company_pk>/locations/new/", views.location_create, name="location-create"),
    path("<int:company_pk>/locations/<int:pk>/edit/", views.location_edit, name="location-edit"),
    path("<int:company_pk>/locations/<int:pk>/delete/", views.location_delete, name="location-delete"),
    path("locations/<int:location_pk>/contacts/new/", views.location_contact_create, name="location-contact-create"),
    path("locations/<int:location_pk>/contacts/<int:pk>/edit/", views.location_contact_edit, name="location-contact-edit"),
    path("locations/<int:location_pk>/contacts/<int:pk>/delete/", views.location_contact_delete, name="location-contact-delete"),
    path("<int:company_pk>/contacts/new/", views.contact_link_create, name="contact-link-create"),
    path("contacts/search/", views.contact_search, name="contact-search"),
    path("locations/search/", views.location_search, name="location-search"),
    path("<int:company_pk>/contacts/<int:pk>/edit/", views.contact_link_edit, name="contact-link-edit"),
    path("<int:company_pk>/contacts/<int:pk>/delete/", views.contact_link_delete, name="contact-link-delete"),
]
