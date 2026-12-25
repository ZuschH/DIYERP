from django.contrib.auth.decorators import login_required, permission_required
from django.db.models import Q
from django.shortcuts import get_object_or_404, render
from parties.models import Contact

@login_required
@permission_required("parties.view_contact", raise_exception=True)
def contact_list(request):
    query = request.GET.get("q", "").strip()
    contacts = Contact.objects.all()
    if query:
        contacts = contacts.filter(Q(first_name__icontains=query) | Q(last_name__icontains=query) | Q(email__icontains=query) | Q(phone__icontains=query))
    return render(request, "contacts/list.html", {"contacts": contacts, "query": query})

@login_required
@permission_required("parties.view_contact", raise_exception=True)
def contact_detail(request, pk):
    return render(request, "contacts/detail.html", {"contact": get_object_or_404(Contact, pk=pk)})
