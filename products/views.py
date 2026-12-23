from django.contrib.auth.decorators import login_required, permission_required
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from .forms import ProductForm
from .models import Product
from core.audit import record


@login_required
@permission_required("products.view_product", raise_exception=True)
def product_list(request):
    query = request.GET.get("q", "").strip()
    products = Product.objects.all()
    if query:
        products = products.filter(Q(sku__icontains=query) | Q(name__icontains=query))
    return render(request, "products/list.html", {"products": products, "query": query})


@login_required
@permission_required("products.add_product", raise_exception=True)
def product_create(request):
    form = ProductForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        product = form.save()
        record(request.user, "create", product, f"Product created: {product.sku} – {product.name}")
        return redirect("products:list")
    return render(request, "products/form.html", {"form": form})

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
    return render(request, "products/form.html", {"form": form, "product": product})

@login_required
@permission_required("products.delete_product", raise_exception=True)
def product_delete(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == "POST":
        record(request.user, "delete", product, f"Product deleted: {product.sku} – {product.name}")
        product.delete()
        return redirect("products:list")
    return render(request, "products/delete.html", {"product": product})

