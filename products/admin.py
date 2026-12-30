from django.contrib import admin
from .models import Article, ArticleComponent, ArticleDocument, ArticleNumberSequence, Product


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("sku", "name", "product_type", "price", "stock_quantity", "is_active", "updated_at")
    search_fields = ("sku", "name")

@admin.register(Article)
class ArticleAdmin(admin.ModelAdmin):
    list_display = ("number", "name", "kind", "procurement_type", "lifecycle", "documentation_approved")
    list_filter = ("kind", "procurement_type", "lifecycle", "documentation_approved")
    search_fields = ("number", "name", "standard_reference")


@admin.register(ArticleNumberSequence)
class ArticleNumberSequenceAdmin(admin.ModelAdmin):
    list_display = ("key", "next_value")


@admin.register(ArticleComponent)
class ArticleComponentAdmin(admin.ModelAdmin):
    list_display = ("assembly", "component", "quantity", "position")


@admin.register(ArticleDocument)
class ArticleDocumentAdmin(admin.ModelAdmin):
    list_display = ("article", "document_type", "approved", "created_at")
    list_filter = ("document_type", "approved")
