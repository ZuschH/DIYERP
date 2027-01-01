from django.contrib.auth.decorators import login_required, permission_required
from django.shortcuts import redirect, render
from django.utils import timezone
from .forms import ManagedDocumentForm
from .models import ManagedDocument

@login_required
@permission_required("documents.view_manageddocument", raise_exception=True)
def document_list(request):
    return render(request, "documents/list.html", {"documents": ManagedDocument.objects.all()})

@login_required
@permission_required("documents.add_manageddocument", raise_exception=True)
def document_create(request):
    form = ManagedDocumentForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("documents:list")
    return render(request, "documents/form.html", {"form": form})

@login_required
@permission_required("documents.change_manageddocument", raise_exception=True)
def document_approve(request, pk):
    document = ManagedDocument.objects.get(pk=pk)
    if request.method == "POST":
        document.status = ManagedDocument.Status.APPROVED
        document.approved_at = timezone.now()
        document.approved_by = request.user
        document.save(update_fields=["status", "approved_at", "approved_by", "updated_at"])
    return redirect("documents:list")
