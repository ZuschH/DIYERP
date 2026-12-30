from django import forms
from .models import Article, ArticleComponent, Product


class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = ["sku", "name", "product_type", "unit", "category", "description", "price", "stock_quantity", "minimum_stock", "tax_rate", "is_active"]
        widgets = {"description": forms.Textarea(attrs={"rows": 4})}


class ArticleForm(forms.ModelForm):
    class Meta:
        model = Article
        fields = ["name", "kind", "procurement_type", "parent", "description", "standard_reference", "technical_documentation", "design_documentation", "documentation_approved", "lifecycle", "is_active"]
        widgets = {"description": forms.Textarea(attrs={"rows": 4})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["parent"].queryset = Article.objects.filter(kind=Article.Kind.ASSEMBLY).exclude(pk=self.instance.pk)


class ArticleComponentForm(forms.ModelForm):
    class Meta:
        model = ArticleComponent
        fields = ["component", "quantity", "position"]

    def __init__(self, *args, assembly=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["component"].queryset = Article.objects.exclude(pk=getattr(assembly, "pk", None)).order_by("number")

