"""Shared pytest fixtures."""

from pathlib import Path
from typing import Any

import pytest


@pytest.fixture(autouse=True)
def _test_settings(settings: Any, tmp_path: Path) -> None:
    """Pin the settings the tests assert against, independent of the developer's environment."""
    settings.ALLOWED_HOSTS = ["testserver", "example.com"]
    settings.SITE_URL = "https://share.example.com"
    settings.TWITTER_SITE = "socialshare"
    settings.MEDIA_ROOT = tmp_path / "media"
