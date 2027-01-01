from pathlib import Path
import hashlib
from django.db import models
from django.utils.translation import gettext_lazy as _

class ManagedDocument(models.Model):
    class Status(models.TextChoices):
        DRAFT = "draft", _("Draft")
        IN_REVIEW = "in_review", _("In review")
        APPROVED = "approved", _("Approved")
        OBSOLETE = "obsolete", _("Obsolete")

    class Category(models.TextChoices):
        TECHNICAL = "technical", _("Technical document")
        OFFICE = "office", _("Office document")

    class TechnicalType(models.TextChoices):
        INVENTOR_PART = "inventor_part", _("Autodesk Inventor part")
        INVENTOR_ASSEMBLY = "inventor_assembly", _("Autodesk Inventor assembly")
        INVENTOR_DRAWING = "inventor_drawing", _("Autodesk Inventor drawing")
        SOLIDWORKS_PART = "solidworks_part", _("SolidWorks part")
        SOLIDWORKS_ASSEMBLY = "solidworks_assembly", _("SolidWorks assembly")
        SOLIDWORKS_DRAWING = "solidworks_drawing", _("SolidWorks drawing")
        EPLAN = "eplan", _("EPLAN file")
        AUTOCAD_DWG = "autocad_dwg", _("AutoCAD DWG")
        STEP = "step", _("STEP")
        DXF = "dxf", _("DXF")

    name = models.CharField(max_length=255)
    article = models.ForeignKey("products.Article", null=True, blank=True, on_delete=models.SET_NULL, related_name="managed_documents")
    location = models.ForeignKey("parties.Location", null=True, blank=True, on_delete=models.SET_NULL, related_name="managed_documents")
    version = models.CharField(max_length=40, default="A")
    description = models.TextField(blank=True)
    file = models.FileField(upload_to="documents/library/")
    mime_type = models.CharField(max_length=100, blank=True)
    file_size = models.PositiveBigIntegerField(default=0)
    checksum = models.CharField(max_length=64, blank=True)
    category = models.CharField(max_length=20, choices=Category.choices, default=Category.OFFICE)
    technical_type = models.CharField(max_length=30, choices=TechnicalType.choices, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.DRAFT)
    approved_at = models.DateTimeField(null=True, blank=True)
    approved_by = models.ForeignKey("core.User", null=True, blank=True, on_delete=models.SET_NULL, related_name="approved_documents")
    detected_extension = models.CharField(max_length=20, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at", "name"]

    def detect_type(self):
        extension = Path(self.file.name or "").suffix.lower().lstrip(".")
        self.detected_extension = extension
        mapping = {"dwg": self.TechnicalType.AUTOCAD_DWG, "dxf": self.TechnicalType.DXF, "step": self.TechnicalType.STEP, "stp": self.TechnicalType.STEP, "eplan": self.TechnicalType.EPLAN, "ipt": self.TechnicalType.INVENTOR_PART, "iam": self.TechnicalType.INVENTOR_ASSEMBLY, "idw": self.TechnicalType.INVENTOR_DRAWING, "sldprt": self.TechnicalType.SOLIDWORKS_PART, "sldasm": self.TechnicalType.SOLIDWORKS_ASSEMBLY, "slddrw": self.TechnicalType.SOLIDWORKS_DRAWING}
        detected_type = mapping.get(extension, "")
        if not self.pk and not self.technical_type and detected_type:
            self.technical_type = detected_type
        if not self.pk and self.category == self.Category.OFFICE and detected_type:
            self.category = self.Category.TECHNICAL

    def save(self, *args, **kwargs):
        self.detect_type()
        if self.file:
            try:
                uploaded_content_type = getattr(getattr(self.file, "_file", None), "content_type", "")
                self.file_size = getattr(self.file, "size", self.file_size or 0)
                self.mime_type = uploaded_content_type or getattr(self.file, "content_type", self.mime_type)
                if hasattr(self.file, "open") and not getattr(self.file, "_committed", True):
                    digest = hashlib.sha256()
                    for chunk in self.file.chunks():
                        digest.update(chunk)
                    self.checksum = digest.hexdigest()
            except (OSError, IOError, FileNotFoundError):
                pass
        super().save(*args, **kwargs)
