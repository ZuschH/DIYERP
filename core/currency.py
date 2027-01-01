"""Reference exchange-rate access with a provider-neutral interface."""

import json
from datetime import timedelta
from urllib.request import urlopen

from django.core.cache import cache


DEFAULT_PROVIDER_URL = "https://api.frankfurter.dev/v2/rate"
RATE_CACHE_TTL = int(timedelta(hours=12).total_seconds())


def get_reference_rate(base: str, quote: str, *, provider_url: str = DEFAULT_PROVIDER_URL) -> dict:
    base = base.upper()
    quote = quote.upper()
    if base == quote:
        return {"base": base, "quote": quote, "rate": 1, "date": None, "source": "identity"}

    key = f"currency-rate:{provider_url}:{base}:{quote}"
    cached = cache.get(key)
    if cached:
        return cached

    url = f"{provider_url.rstrip('/')}/{base}/{quote}"
    with urlopen(url, timeout=5) as response:
        payload = json.loads(response.read().decode("utf-8"))
    result = {
        "base": payload.get("base", base),
        "quote": payload.get("quote", quote),
        "rate": payload["rate"],
        "date": payload.get("date"),
        "source": provider_url,
    }
    cache.set(key, result, RATE_CACHE_TTL)
    return result


def convert_amount(amount, base: str, quote: str, **kwargs):
    from decimal import Decimal

    rate = Decimal(str(get_reference_rate(base, quote, **kwargs)["rate"]))
    return Decimal(str(amount)) * rate
