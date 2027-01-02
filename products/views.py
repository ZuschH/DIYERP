from django.contrib import messages
from django.contrib.auth.decorators import login_required, permission_required
from django.db.models.deletion import ProtectedError
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from .forms import ArticleComponentForm, ArticleDocumentForm, ArticleForm, ArticleSupplierForm, ProductForm
from .models import Article, ArticleDocument, ArticleSupplier, Product
from core.audit import record


@login_required
@permission_required("products.view_product", raise_exception=True)
def product_list(request):
    query = request.GET.get("q", "").strip()
    products = Product.objects.select_related("article")
    if query:
        products = products.filter(Q(sku__icontains=query) | Q(name__icontains=query) | Q(article__number__icontains=query) | Q(article__name__icontains=query))
    return render(request, "products/list.html", {"products": products, "query": query})


@login_required
@permission_required("products.add_product", raise_exception=True)
def product_create(request):
    form = ProductForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        product = form.save()
        record(request.user, "create", product, f"Product created: {product.sku} – {product.name}")
        return redirect("products:list")
    return render(request, "products/form.html", {"form": form, "article_presets": {str(article.pk): {"name": article.name, "category": article.sales_category, "unit": article.sales_unit, "price": str(article.sales_price), "tax_rate": str(article.sales_tax_rate)} for article in Article.objects.filter(is_active=True)}})

@login_required
@permission_required("products.view_product", raise_exception=True)
def product_detail(request, pk):
    return render(request, "products/detail.html", {"product": get_object_or_404(Product, pk=pk)})

@login_required
@permission_required("products.change_product", raise_exception=True)
def product_edit(request, pk):
    product = get_object_or_404(Product, pk=pk)
    form = ProductForm(request.POST or None, instance=product)
    if request.method == "POST" and form.is_valid():
        product = form.save()
        record(request.user, "update", product, f"Product updated: {product.sku} – {product.name}")
        return redirect("products:detail", pk=product.pk)
    return render(request, "products/form.html", {"form": form, "product": product, "article_presets": {str(article.pk): {"name": article.name, "category": article.sales_category, "unit": article.sales_unit, "price": str(article.sales_price), "tax_rate": str(article.sales_tax_rate)} for article in Article.objects.filter(is_active=True)}})

@login_required
@permission_required("products.delete_product", raise_exception=True)
def product_delete(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == "POST":
        record(request.user, "delete", product, f"Product deleted: {product.sku} – {product.name}")
        product.delete()
        return redirect("products:list")
    return render(request, "products/delete.html", {"product": product})


@login_required
@permission_required("products.view_article", raise_exception=True)
def article_list(request):
    query = request.GET.get("q", "").strip()
    kind = request.GET.get("kind", "").strip()
    lifecycle = request.GET.get("lifecycle", "").strip()
    articles = Article.objects.select_related("parent").prefetch_related("suppliers__authorized_tenants")
    if query:
        articles = articles.filter(Q(number__icontains=query) | Q(name__icontains=query))
    if kind:
        articles = articles.filter(kind=kind)
    if lifecycle:
        articles = articles.filter(lifecycle=lifecycle)
    from core.models import TenantMembership
    membership = TenantMembership.objects.filter(user=request.user, location_id=request.session.get("tenant_location_id"), active=True, location__is_tenant=True, location__address_type="business").select_related("location").first()
    tenant = membership.location if membership else None
    for article in articles:
        article.tenant_supply_status_value = article.tenant_supply_status(tenant) if tenant else None
    return render(request, "products/article_list.html", {"articles": articles, "query": query, "kind": kind, "lifecycle": lifecycle, "kind_choices": Article.Kind.choices, "lifecycle_choices": Article.Lifecycle.choices, "active_tenant": tenant})


@login_required
@permission_required("products.add_article", raise_exception=True)
def article_create(request):
    form = ArticleForm(request.POST or None, request.FILES or None, user=request.user)
    if request.method == "POST" and form.is_valid():
        article = form.save()
        record(request.user, "create", article, f"Article created: {article.number} – {article.name}")
        return redirect("products:article-detail", pk=article.pk)
    return render(request, "products/article_form.html", {"form": form})


@login_required
@permission_required("products.view_article", raise_exception=True)
def article_detail(request, pk):
    article = get_object_or_404(Article.objects.prefetch_related("bill_of_materials__component", "suppliers__authorized_tenants"), pk=pk)
    tenant = None
    tenant_id = request.session.get("tenant_location_id")
    if tenant_id:
        from core.models import TenantMembership
        membership = TenantMembership.objects.filter(user=request.user, location_id=tenant_id, active=True, location__is_tenant=True, location__address_type="business").select_related("location").first()
        tenant = membership.location if membership else None
    return render(request, "products/article_detail.html", {"article": article, "active_tenant": tenant, "tenant_supply_status": article.tenant_supply_status(tenant)})


@login_required
@permission_required("products.change_article", raise_exception=True)
def article_edit(request, pk):
    article = get_object_or_404(Article, pk=pk)
    form = ArticleForm(request.POST or None, request.FILES or None, instance=article, user=request.user)
    if request.method == "POST" and form.is_valid():
        if article.lifecycle == Article.Lifecycle.RELEASED and form.changed_data and form.cleaned_data.get("lifecycle") == Article.Lifecycle.RELEASED:
            form.add_error(None, "Released articles must be moved back to review before they can be changed.")
        else:
            article = form.save()
            record(request.user, "update", article, f"Article updated: {article.number} – {article.name}")
            return redirect("products:article-detail", pk=article.pk)
    return render(request, "products/article_form.html", {"form": form, "article": article})


@login_required
@permission_required("products.delete_article", raise_exception=True)
def article_delete(request, pk):
    article = get_object_or_404(Article, pk=pk)
    if article.lifecycle == Article.Lifecycle.RELEASED:
        messages.error(request, "Released articles cannot be deleted.")
        return redirect("products:article-detail", pk=article.pk)
    if article.bill_of_materials.exists() or article.children.exists():
        messages.error(request, "Articles used in a hierarchy or bill of materials cannot be deleted; deactivate them instead.")
        return redirect("products:article-detail", pk=article.pk)
    if request.method == "POST":
        record(request.user, "delete", article, f"Article deleted: {article.number} – {article.name}")
        try:
            article.delete()
        except ProtectedError:
            messages.error(request, "This article is still referenced and cannot be deleted; deactivate it instead.")
            return redirect("products:article-detail", pk=article.pk)
        return redirect("products:articles")
    return render(request, "products/article_delete.html", {"article": article})


@login_required
@permission_required("products.add_articledocument", raise_exception=True)
def article_document_create(request, pk):
    article = get_object_or_404(Article, pk=pk)
    form = ArticleDocumentForm(request.POST or None, request.FILES or None, user=request.user)
    if request.method == "POST" and form.is_valid():
        document = form.save(commit=False)
        document.article = article
        document.save()
        record(request.user, "create", document, f"Document added to {article.number}: {document.file.name}")
        return redirect("products:article-detail", pk=article.pk)
    return render(request, "products/article_document_form.html", {"form": form, "article": article})


@login_required
@permission_required("products.change_articledocument", raise_exception=True)
def article_document_edit(request, pk):
    document = get_object_or_404(ArticleDocument.objects.select_related("article"), pk=pk)
    article = document.article
    old_file = document.file.name
    form = ArticleDocumentForm(request.POST or None, request.FILES or None, instance=document, user=request.user)
    if request.method == "POST" and form.is_valid():
        document = form.save(commit=False)
        if document.file.name != old_file:
            document.approved = False
        document.save()
        record(request.user, "update", document, f"Document updated on {article.number}: {document.file.name}")
        return redirect("products:article-detail", pk=article.pk)
    return render(request, "products/article_document_form.html", {"form": form, "article": article, "document": document})


@login_required
@permission_required("products.approve_articledocument", raise_exception=True)
def article_document_approve(request, pk):
    document = get_object_or_404(ArticleDocument.objects.select_related("article"), pk=pk)
    if request.method == "POST":
        document.approved = True
        document.save(update_fields=["approved"])
        record(request.user, "update", document, f"Document approved: {document.file.name}")
    return redirect("products:article-detail", pk=document.article.pk)


@login_required
@permission_required("products.delete_articledocument", raise_exception=True)
def article_document_delete(request, pk):
    document = get_object_or_404(ArticleDocument.objects.select_related("article"), pk=pk)
    article = document.article
    if request.method == "POST":
        record(request.user, "delete", document, f"Document removed from {article.number}: {document.file.name}")
        document.delete()
        return redirect("products:article-detail", pk=article.pk)
    return render(request, "products/article_document_delete.html", {"document": document, "article": article})


@login_required
@permission_required("products.add_articlesupplier", raise_exception=True)
def article_supplier_create(request, pk):
    article = get_object_or_404(Article, pk=pk)
    form = ArticleSupplierForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        relation = form.save(commit=False)
        relation.article = article
        relation.full_clean()
        relation.save()
        record(request.user, "create", relation, f"Supplier added to {article.number}: {relation.supplier.name}")
        return redirect("products:article-detail", pk=article.pk)
    return render(request, "products/article_supplier_form.html", {"form": form, "article": article})


@login_required
@permission_required("products.change_articlesupplier", raise_exception=True)
def article_supplier_edit(request, pk):
    relation = get_object_or_404(ArticleSupplier.objects.select_related("article"), pk=pk)
    form = ArticleSupplierForm(request.POST or None, instance=relation)
    if request.method == "POST" and form.is_valid():
        relation = form.save(commit=False)
        relation.full_clean()
        relation.save()
        record(request.user, "update", relation, f"Supplier updated on {relation.article.number}: {relation.supplier.name}")
        return redirect("products:article-detail", pk=relation.article.pk)
    return render(request, "products/article_supplier_form.html", {"form": form, "article": relation.article, "relation": relation})


@login_required
@permission_required("products.delete_articlesupplier", raise_exception=True)
def article_supplier_delete(request, pk):
    relation = get_object_or_404(ArticleSupplier.objects.select_related("article", "supplier"), pk=pk)
    if request.method == "POST":
        article = relation.article
        record(request.user, "delete", relation, f"Supplier removed from {article.number}: {relation.supplier.name}")
        relation.delete()
        return redirect("products:article-detail", pk=article.pk)
    return render(request, "products/article_supplier_delete.html", {"relation": relation})


@login_required
@permission_required("products.release_article", raise_exception=True)
def article_release(request, pk):
    article = get_object_or_404(Article, pk=pk)
    if request.method != "POST":
        return redirect("products:article-detail", pk=article.pk)
    if not article.documentation_complete:
        messages.error(request, "The article cannot be released until its documentation is complete.")
        return redirect("products:article-detail", pk=article.pk)
    if article.kind == Article.Kind.ASSEMBLY and (not article.bill_of_materials.exists() or not all(line.component.is_ready_for_use for line in article.bill_of_materials.select_related("component"))):
        messages.error(request, "The article cannot be released until all components are ready for use.")
        return redirect("products:article-detail", pk=article.pk)
    article.lifecycle = Article.Lifecycle.RELEASED
    article.save(update_fields=["lifecycle", "updated_at"])
    record(request.user, "update", article, f"Article released: {article.number}")
    messages.success(request, "Article released.")
    return redirect("products:article-detail", pk=article.pk)


@login_required
@permission_required("products.add_articlecomponent", raise_exception=True)
def article_component_create(request, pk):
    assembly = get_object_or_404(Article, pk=pk, kind=Article.Kind.ASSEMBLY)
    if assembly.lifecycle == Article.Lifecycle.RELEASED:
        messages.error(request, "Released assemblies must be moved back to review before changing the bill of materials.")
        return redirect("products:article-detail", pk=assembly.pk)
    form = ArticleComponentForm(request.POST or None, assembly=assembly)
    if request.method == "POST" and form.is_valid():
        component = form.save(commit=False)
        component.assembly = assembly
        component.full_clean()
        component.save()
        record(request.user, "create", component, f"Component added to {assembly.number}: {component.component.number}")
        return redirect("products:article-detail", pk=assembly.pk)
    return render(request, "products/article_component_form.html", {"form": form, "assembly": assembly})


@login_required
@permission_required("products.change_articlecomponent", raise_exception=True)
def article_component_edit(request, pk):
    line = get_object_or_404(ArticleComponent.objects.select_related("assembly"), pk=pk)
    if line.assembly.lifecycle == Article.Lifecycle.RELEASED:
        messages.error(request, "Released assemblies must be moved back to review before changing the bill of materials.")
        return redirect("products:article-detail", pk=line.assembly.pk)
    form = ArticleComponentForm(request.POST or None, instance=line, assembly=line.assembly)
    if request.method == "POST" and form.is_valid():
        line = form.save(commit=False)
        line.full_clean()
        line.save()
        record(request.user, "update", line, f"Component updated in {line.assembly.number}: {line.component.number}")
        return redirect("products:article-detail", pk=line.assembly.pk)
    return render(request, "products/article_component_form.html", {"form": form, "assembly": line.assembly, "line": line})


@login_required
@permission_required("products.delete_articlecomponent", raise_exception=True)
def article_component_delete(request, pk):
    line = get_object_or_404(ArticleComponent.objects.select_related("assembly", "component"), pk=pk)
    assembly = line.assembly
    if assembly.lifecycle == Article.Lifecycle.RELEASED:
        messages.error(request, "Released assemblies must be moved back to review before changing the bill of materials.")
        return redirect("products:article-detail", pk=assembly.pk)
    if request.method == "POST":
        record(request.user, "delete", line, f"Component removed from {assembly.number}: {line.component.number}")
        line.delete()
        return redirect("products:article-detail", pk=assembly.pk)
    return render(request, "products/article_component_delete.html", {"line": line, "assembly": assembly})

