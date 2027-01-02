from django import forms
from parties.models import Location
from .models import Article, ArticleComponent, ArticleDocument, ArticleSupplier, Product


class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = ["sku", "article", "name", "product_type", "unit", "category", "description", "price", "stock_quantity", "minimum_stock", "tax_rate", "is_active"]
        widgets = {"description": forms.Textarea(attrs={"rows": 4})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.is_bound or not self.instance.article_id:
            return
        article = self.instance.article
        if not self.initial.get("name"):
            self.initial["name"] = article.name
        if not self.initial.get("category"):
            self.initial["category"] = article.sales_category
        if not self.initial.get("unit"):
            self.initial["unit"] = article.sales_unit
        if not self.initial.get("price"):
            self.initial["price"] = article.sales_price
        if not self.initial.get("tax_rate"):
            self.initial["tax_rate"] = article.sales_tax_rate


class ArticleForm(forms.ModelForm):
    class Meta:
        model = Article
        fields = ["revision", "name", "thumbnail", "kind", "procurement_type", "parent", "description", "sales_category", "sales_unit", "sales_price", "sales_tax_rate", "standard_reference", "technical_documentation", "design_documentation", "documentation_approved", "lifecycle", "is_active"]
        widgets = {"description": forms.Textarea(attrs={"rows": 4})}

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user
        self.fields["revision"].required = False
        for field_name in ("sales_category", "sales_unit", "sales_price", "sales_tax_rate"):
            self.fields[field_name].required = False
        self.fields.pop("parent", None)
        self.fields["thumbnail"].widget = forms.FileInput(attrs={"accept": "image/*"})
        self.fields["procurement_type"].help_text = "Determines whether an active supplier, rework capability, or manufacturing capability is required."

    def save(self, commit=True):
        article = super().save(commit=False)
        if self.data.get("thumbnail-clear"):
            article.thumbnail.delete(save=False)
            article.thumbnail = ""
        if commit:
            article.save()
        return article

    def clean_lifecycle(self):
        lifecycle = self.cleaned_data["lifecycle"]
        if lifecycle == Article.Lifecycle.RELEASED and (not self.user or not self.user.has_perm("products.release_article")):
            raise forms.ValidationError("Only an authorized user can release an article.")
        return lifecycle


class ArticleComponentForm(forms.ModelForm):
    class Meta:
        model = ArticleComponent
        fields = ["component", "quantity", "position"]

    def __init__(self, *args, assembly=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["component"].queryset = Article.objects.exclude(pk=getattr(assembly, "pk", None)).order_by("number")
        self.fields["component"].widget.attrs["data-no-translate"] = "1"


class ArticleDocumentForm(forms.ModelForm):
    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        if not user or not user.has_perm("products.approve_articledocument"):
            self.fields.pop("approved", None)
        self.fields["file"].widget.attrs["data-no-translate"] = "1"

    class Meta:
        model = ArticleDocument
        fields = ["document_type", "file", "approved"]


class ArticleSupplierForm(forms.ModelForm):
    supplier = forms.ModelChoiceField(queryset=Location.objects.filter(is_supplier=True).order_by("name"), label="Supplier")
    authorized_tenants = forms.ModelMultipleChoiceField(queryset=Location.objects.filter(is_tenant=True, address_type="business").order_by("name"), required=False, label="Authorized tenants")

    class Meta:
        model = ArticleSupplier
        fields = ["supplier", "supplier_article_number", "is_preferred", "is_active", "authorized_tenants"]

