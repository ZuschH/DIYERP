from django.contrib.auth.decorators import login_required, permission_required
from django.db.models import Q
from django.shortcuts import get_object_or_404, render
from parties.models import Company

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
