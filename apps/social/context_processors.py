"""Template context shared by every page."""

from django.conf import settings
from django.http import HttpRequest


def social_settings(request: HttpRequest) -> dict[str, str]:
    """Expose the site name used in titles and ``og:site_name``."""
    return {"site_name": settings.SITE_NAME}
