from django.urls import path
from . import views

app_name = "documents"
urlpatterns = [path("", views.document_list, name="list"), path("new/", views.document_create, name="create"), path("<int:pk>/", views.document_detail, name="detail"), path("<int:pk>/file/", views.document_download, name="download"), path("<int:pk>/edit/", views.document_edit, name="edit"), path("<int:pk>/delete/", views.document_delete, name="delete"), path("<int:pk>/approve/", views.document_approve, name="approve")]
