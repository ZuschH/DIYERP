from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
import hashlib
from .models import ManagedDocument
from .forms import ManagedDocumentForm
from core.models import AuditLog

class ManagedDocumentTests(TestCase):
    def test_technical_extensions_are_detected(self):
        document = ManagedDocument(name="drawing", file="documents/library/example.dwg")
        document.save()
        self.assertEqual(document.category, ManagedDocument.Category.TECHNICAL)
        self.assertEqual(document.technical_type, ManagedDocument.TechnicalType.AUTOCAD_DWG)
        self.assertEqual(document.detected_extension, "dwg")

    def test_unknown_extensions_default_to_office(self):
        document = ManagedDocument(name="memo", file="documents/library/memo.pdf")
        document.save()
        self.assertEqual(document.category, ManagedDocument.Category.OFFICE)
        self.assertEqual(document.technical_type, "")

    def test_manual_classification_is_not_overwritten(self):
        document = ManagedDocument(name="office", file="documents/library/example.dwg", category=ManagedDocument.Category.OFFICE, technical_type="")
        document.save()
        self.assertEqual(document.category, ManagedDocument.Category.TECHNICAL)
        document.category = ManagedDocument.Category.OFFICE
        document.technical_type = ""
        document.save()
        self.assertEqual(document.category, ManagedDocument.Category.OFFICE)

    def test_uploaded_file_metadata_is_recorded(self):
        content = b"technical document"
        document = ManagedDocument(name="upload", file=SimpleUploadedFile("drawing.dxf", content, content_type="application/dxf"))
        document.save()
        self.assertEqual(document.mime_type, "application/dxf")
        self.assertEqual(document.file_size, len(content))
        self.assertEqual(document.checksum, hashlib.sha256(content).hexdigest())

    def test_document_audit_entries_can_be_recorded(self):
        document = ManagedDocument.objects.create(name="audited", file="documents/library/audited.pdf")
        AuditLog.objects.create(action="create", model_name="ManagedDocument", object_id=str(document.pk), summary="Document created")
        self.assertTrue(AuditLog.objects.filter(model_name="ManagedDocument", object_id=str(document.pk)).exists())

    def test_technical_form_requires_a_technical_type(self):
        form = ManagedDocumentForm(data={"name": "drawing", "version": "A", "category": "technical", "technical_type": "", "status": "draft", "article": "", "location": ""})
        self.assertFalse(form.is_valid())
        self.assertIn("technical_type", form.errors)
