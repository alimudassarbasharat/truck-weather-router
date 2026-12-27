import logging

import requests
from django.conf import settings
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from ..errors import ProviderError

logger = logging.getLogger(__name__)


def _build_session() -> requests.Session:
    session = requests.Session()
    retry = Retry(total=2, backoff_factor=0.5, status_forcelist=(429, 500, 502, 503, 504))
    session.mount("https://", HTTPAdapter(max_retries=retry))
    session.headers["User-Agent"] = settings.HTTP_USER_AGENT
    return session


_session = _build_session()


def get_json(url: str, params: dict, service: str):
    try:
        response = _session.get(url, params=params, timeout=settings.HTTP_TIMEOUT)
        logger.info("%s answered %s in %.1fs", service, response.status_code, response.elapsed.total_seconds())
        for attempt in getattr(response.raw.retries, "history", ()):
            logger.warning("%s needed a retry: %s %s", service, attempt.status, attempt.error)
        # OSRM answers "no route" with a 400 and a JSON code; callers handle that.
        if not (response.status_code == 400 and '"code"' in response.text):
            response.raise_for_status()
        return response.json()
    except (requests.RequestException, ValueError) as exc:
        raise ProviderError(f"The {service} service is not responding. Please try again in a minute.") from exc
