import requests
import time
import logging

logger = logging.getLogger(__name__)

_cache: dict = {"rates": {}, "timestamp": 0}
_CACHE_TTL = 3600  # 1 hour


def _fetch_rates() -> dict:
    try:
        resp = requests.get("https://api.exchangerate-api.com/v4/latest/CNY", timeout=10)
        resp.raise_for_status()
        data = resp.json()
        return {k: 1.0 / v for k, v in data["rates"].items() if v != 0}
    except Exception:
        try:
            resp = requests.get("https://open.er-api.com/v6/latest/CNY", timeout=10)
            resp.raise_for_status()
            data = resp.json()
            return {k: 1.0 / v for k, v in data["rates"].items() if v != 0}
        except Exception as e:
            logger.warning(f"Currency fetch failed: {e}")
            return {}


def get_rates() -> dict:
    now = time.time()
    if now - _cache["timestamp"] > _CACHE_TTL or not _cache["rates"]:
        rates = _fetch_rates()
        if rates:
            _cache["rates"] = rates
            _cache["timestamp"] = now
    return _cache["rates"]


def convert_to_cny(amount: float, from_currency: str) -> float:
    if from_currency == "CNY":
        return round(amount, 2)
    rates = get_rates()
    rate = rates.get(from_currency)
    if rate is None:
        logger.warning(f"No rate for {from_currency}, returning original amount")
        return round(amount, 2)
    return round(amount * rate, 2)
