from django.contrib.auth.decorators import login_required, permission_required
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from parties.models import Company
from .forms import CompanyForm

@login_required
@permission_required("parties.view_company", raise_exception=True)
def company_list(request):
    query = request.GET.get("q", "").strip()
    companies = Company.objects.all()
    if query:
        companies = companies.filter(Q(name__icontains=query) | Q(legal_name__icontains=query))
    return render(request, "companies/list.html", {"companies": companies, "query": query})

@login_required
@permission_required("parties.view_company", raise_exception=True)
def company_detail(request, pk):
    company = get_object_or_404(Company.objects.prefetch_related("locations__address", "contact_links__contact"), pk=pk)
    return render(request, "companies/detail.html", {"company": company})

@login_required
@permission_required("parties.add_company", raise_exception=True)
def company_create(request):
    form = CompanyForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        return redirect("companies:detail", pk=form.save().pk)
    return render(request, "companies/form.html", {"form": form})

@login_required
@permission_required("parties.change_company", raise_exception=True)
def company_edit(request, pk):
    company = get_object_or_404(Company, pk=pk)
    form = CompanyForm(request.POST or None, instance=company)
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("companies:detail", pk=company.pk)
    return render(request, "companies/form.html", {"form": form, "company": company})

@login_required
@permission_required("parties.delete_company", raise_exception=True)
def company_delete(request, pk):
    company = get_object_or_404(Company, pk=pk)
    if request.method == "POST":
        company.delete()
        return redirect("companies:list")
    return render(request, "companies/delete.html", {"company": company})
