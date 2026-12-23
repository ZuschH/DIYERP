from django.contrib.auth.decorators import login_required, permission_required
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from .forms import CustomerForm
from .models import Customer
from core.audit import record


@login_required
@permission_required("customers.view_customer", raise_exception=True)
def customer_list(request):
    query = request.GET.get("q", "").strip()
    customers = Customer.objects.all()
    if query:
        customers = customers.filter(Q(company_name__icontains=query) | Q(contact_name__icontains=query) | Q(email__icontains=query))
    return render(request, "customers/list.html", {"customers": customers, "query": query})


@login_required
@permission_required("customers.add_customer", raise_exception=True)
def customer_create(request):
    form = CustomerForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        customer = form.save()
        record(request.user, "create", customer, f"Kunde angelegt: {customer.company_name}")
        return redirect("customers:list")
    return render(request, "customers/form.html", {"form": form})

@login_required
@permission_required("customers.view_customer", raise_exception=True)
def customer_detail(request, pk):
    return render(request, "customers/detail.html", {"customer": get_object_or_404(Customer, pk=pk)})

@login_required
@permission_required("customers.change_customer", raise_exception=True)
def customer_edit(request, pk):
    customer = get_object_or_404(Customer, pk=pk)
    form = CustomerForm(request.POST or None, instance=customer)
    if request.method == "POST" and form.is_valid():
        customer = form.save()
        record(request.user, "update", customer, f"Customer updated: {customer.company_name}")
        return redirect("customers:detail", pk=customer.pk)
    return render(request, "customers/form.html", {"form": form, "customer": customer})

@login_required
@permission_required("customers.delete_customer", raise_exception=True)
def customer_delete(request, pk):
    customer = get_object_or_404(Customer, pk=pk)
    if request.method == "POST":
        record(request.user, "delete", customer, f"Customer deleted: {customer.company_name}")
        customer.delete()
        return redirect("customers:list")
    return render(request, "customers/delete.html", {"customer": customer})

