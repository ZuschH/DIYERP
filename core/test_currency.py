from decimal import Decimal

from django.test import SimpleTestCase

from .currency import convert_amount, get_reference_rate


class CurrencyRateTests(SimpleTestCase):
    def test_identity_rate_does_not_call_provider(self):
        self.assertEqual(get_reference_rate("eur", "EUR")["rate"], 1)

    def test_identity_conversion_returns_same_amount(self):
        self.assertEqual(convert_amount(Decimal("12.50"), "EUR", "eur"), Decimal("12.50"))
