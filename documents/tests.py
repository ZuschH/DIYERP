from django.test import TestCase
from .models import ManagedDocument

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
