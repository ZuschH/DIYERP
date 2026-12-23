from django.contrib import admin
from .models import Product


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("sku", "name", "product_type", "price", "stock_quantity", "is_active", "updated_at")
    search_fields = ("sku", "name")

