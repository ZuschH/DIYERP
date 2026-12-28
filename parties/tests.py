from django.test import SimpleTestCase
from .sync import sync_hash


class SyncHashTests(SimpleTestCase):
    def test_hash_is_stable_for_key_order(self):
        self.assertEqual(sync_hash({"email": "a@example.com", "label": "work"}), sync_hash({"label": "work", "email": "a@example.com"}))

    def test_hash_changes_when_payload_changes(self):
        self.assertNotEqual(sync_hash({"email": "a@example.com"}), sync_hash({"email": "b@example.com"}))
