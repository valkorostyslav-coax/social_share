"""Helpers shared by the share-link and Open Graph builders."""

from urllib.parse import urlsplit

from django.conf import settings
from django.http import HttpRequest


def absolute_url(request: HttpRequest, path: str) -> str:
    """Absolute URL for ``path``, built from ``settings.SITE_URL`` when it is set.

    A fixed public origin keeps og:url canonical whichever host (localhost, tunnel, proxy) served the request.
    """
    site_url: str = settings.SITE_URL
    if site_url:
        return f"{site_url}/{path.lstrip('/')}"
    return request.build_absolute_uri(path)


def require_absolute_url(url: str, what: str = "URL") -> str:
    """Return ``url`` unchanged if it is an absolute http(s) URL.

    Raises:
        ValueError: If ``url`` is relative or uses another scheme. Crawlers and share dialogs
            cannot resolve relative URLs.
    """
    parts = urlsplit(url)
    if parts.scheme not in {"http", "https"} or not parts.netloc:
        raise ValueError(f"{what} must be an absolute http(s) URL, got {url!r}")
    return url
