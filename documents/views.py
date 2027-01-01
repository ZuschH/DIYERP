from django.contrib.auth.decorators import login_required, permission_required
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from .forms import ManagedDocumentForm
from .models import ManagedDocument
from core.audit import record

@login_required
@permission_required("documents.view_manageddocument", raise_exception=True)
def document_list(request):
    documents = ManagedDocument.objects.select_related("article", "location").all()
    query = request.GET.get("q", "").strip()
    category = request.GET.get("category", "")
    status = request.GET.get("status", "")
    if query:
        documents = documents.filter(name__icontains=query)
    if category:
        documents = documents.filter(category=category)
    if status:
        documents = documents.filter(status=status)
    return render(request, "documents/list.html", {"documents": documents, "query": query, "category": category, "status": status, "categories": ManagedDocument.Category.choices, "statuses": ManagedDocument.Status.choices})

@login_required
@permission_required("documents.add_manageddocument", raise_exception=True)
def document_create(request):
    form = ManagedDocumentForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        document = form.save()
        record(request.user, "create", document, f"Document created: {document.name}")
        return redirect("documents:list")
    return render(request, "documents/form.html", {"form": form})

@login_required
@permission_required("documents.view_manageddocument", raise_exception=True)
def document_detail(request, pk):
    document = get_object_or_404(ManagedDocument.objects.select_related("article", "location", "approved_by"), pk=pk)
    return render(request, "documents/detail.html", {"document": document})

@login_required
@permission_required("documents.view_manageddocument", raise_exception=True)
def document_download(request, pk):
    document = get_object_or_404(ManagedDocument, pk=pk)
    try:
        return FileResponse(document.file.open("rb"), as_attachment=False, filename=document.file.name.rsplit("/", 1)[-1])
    except (FileNotFoundError, OSError):
        raise Http404("Document file not found")

@login_required
@permission_required("documents.change_manageddocument", raise_exception=True)
def document_edit(request, pk):
    document = get_object_or_404(ManagedDocument, pk=pk)
    form = ManagedDocumentForm(request.POST or None, request.FILES or None, instance=document)
    if request.method == "POST" and form.is_valid():
        form.save()
        record(request.user, "update", document, f"Document updated: {document.name}")
        return redirect("documents:detail", pk=document.pk)
    return render(request, "documents/form.html", {"form": form, "document": document})

@login_required
@permission_required("documents.delete_manageddocument", raise_exception=True)
def document_delete(request, pk):
    document = get_object_or_404(ManagedDocument, pk=pk)
    if request.method == "POST":
        record(request.user, "delete", document, f"Document deleted: {document.name}")
        document.delete()
        return redirect("documents:list")
    return render(request, "documents/delete.html", {"document": document})

@login_required
@permission_required("documents.change_manageddocument", raise_exception=True)
def document_approve(request, pk):
    document = ManagedDocument.objects.get(pk=pk)
    if request.method == "POST":
        document.status = ManagedDocument.Status.APPROVED
        document.approved_at = timezone.now()
        document.approved_by = request.user
        document.save(update_fields=["status", "approved_at", "approved_by", "updated_at"])
        record(request.user, "update", document, f"Document approved: {document.name}")
    return redirect("documents:list")
