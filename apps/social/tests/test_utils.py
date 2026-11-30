from django.test import RequestFactory, override_settings

from apps.social.utils import absolute_url


@override_settings(SITE_URL="https://public.example.com")
def test_absolute_url_prefers_configured_public_origin() -> None:
    request = RequestFactory().get("/c/demo-day/", HTTP_HOST="localhost:8000")

    assert absolute_url(request, "/c/demo-day/") == "https://public.example.com/c/demo-day/"


@override_settings(SITE_URL="")
def test_absolute_url_falls_back_to_request_host() -> None:
    request = RequestFactory().get("/", HTTP_HOST="example.com", secure=True)

    assert absolute_url(request, "/c/demo-day/") == "https://example.com/c/demo-day/"
