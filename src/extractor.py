import logging
from datetime import date
from typing import Any

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

logger = logging.getLogger(__name__)


def build_session() -> requests.Session:
    retry = Retry(
        total=5,
        connect=5,
        read=5,
        status=5,
        backoff_factor=1,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=frozenset({"GET"}),
        raise_on_status=False,
    )
    session = requests.Session()
    session.headers.update({"Accept": "application/json"})
    adapter = HTTPAdapter(max_retries=retry)
    session.mount("https://", adapter)
    session.mount("http://", adapter)
    return session


def fetch_exchange_rates(
    execution_date: date | str,
    base_currency: str = "USD",
    timeout: tuple[float, float] = (5.0, 30.0),
) -> dict[str, Any]:
    """Fetch one day's rates using the public Frankfurter API."""
    date_text = execution_date.isoformat() if isinstance(execution_date, date) else str(execution_date)
    url = f"https://api.frankfurter.dev/v1/{date_text}"
    params = {"from": base_currency.upper()}

    logger.info("Fetching FX data", extra={"url": url, "base": base_currency})
    try:
        with build_session() as session:
            response = session.get(url, params=params, timeout=timeout)
            response.raise_for_status()
            payload = response.json()
    except requests.Timeout as exc:
        logger.exception("Frankfurter API timeout")
        raise RuntimeError("Frankfurter API request timed out") from exc
    except requests.RequestException as exc:
        logger.exception("Frankfurter API request failed")
        raise RuntimeError("Unable to fetch FX rates") from exc

    if not isinstance(payload, dict):
        raise TypeError("Frankfurter API returned a non-object JSON payload")
    return payload
