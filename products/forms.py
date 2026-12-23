from django import forms
from .models import Product


class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = ["sku", "name", "product_type", "unit", "category", "description", "price", "stock_quantity", "minimum_stock", "tax_rate", "is_active"]
        widgets = {"description": forms.Textarea(attrs={"rows": 4})}

