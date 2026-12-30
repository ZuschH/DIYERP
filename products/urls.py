from django.urls import path
from . import views

app_name = "products"
urlpatterns = [
    path("", views.product_list, name="list"), path("new/", views.product_create, name="create"), path("<int:pk>/", views.product_detail, name="detail"), path("<int:pk>/edit/", views.product_edit, name="edit"), path("<int:pk>/delete/", views.product_delete, name="delete"),
    path("articles/", views.article_list, name="articles"), path("articles/new/", views.article_create, name="article-create"), path("articles/<int:pk>/", views.article_detail, name="article-detail"), path("articles/<int:pk>/edit/", views.article_edit, name="article-edit"), path("articles/<int:pk>/delete/", views.article_delete, name="article-delete"), path("articles/<int:pk>/release/", views.article_release, name="article-release"),
    path("articles/<int:pk>/documents/new/", views.article_document_create, name="article-document-create"), path("article-documents/<int:pk>/edit/", views.article_document_edit, name="article-document-edit"), path("article-documents/<int:pk>/approve/", views.article_document_approve, name="article-document-approve"), path("article-documents/<int:pk>/delete/", views.article_document_delete, name="article-document-delete"),
    path("articles/<int:pk>/suppliers/new/", views.article_supplier_create, name="article-supplier-create"), path("article-suppliers/<int:pk>/edit/", views.article_supplier_edit, name="article-supplier-edit"), path("article-suppliers/<int:pk>/delete/", views.article_supplier_delete, name="article-supplier-delete"),
    path("articles/<int:pk>/components/new/", views.article_component_create, name="article-component-create"), path("article-components/<int:pk>/edit/", views.article_component_edit, name="article-component-edit"), path("article-components/<int:pk>/delete/", views.article_component_delete, name="article-component-delete"),
]
