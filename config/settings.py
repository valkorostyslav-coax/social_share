"""Project settings. Everything environment-specific comes from environment variables."""

import os
from pathlib import Path

import django_stubs_ext

# Lets generic annotations such as admin.ModelAdmin[Campaign] work at runtime.
django_stubs_ext.monkeypatch()

BASE_DIR = Path(__file__).resolve().parent.parent


def env_bool(name: str, *, default: bool = False) -> bool:
    """Read a boolean environment variable ("1", "true", "yes" are truthy)."""
    return os.environ.get(name, str(default)).strip().lower() in {"1", "true", "yes"}


def env_list(name: str, default: str = "") -> list[str]:
    """Read a comma-separated environment variable into a list of non-empty items."""
    return [item.strip() for item in os.environ.get(name, default).split(",") if item.strip()]


SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "dev-only-insecure-key-change-me")
# DJANGO_DEBUG=0 when the dev server is exposed through a tunnel (no debug pages on the internet).
DEBUG = env_bool("DJANGO_DEBUG", default=True)

# localhost + ngrok / Cloudflare quick tunnels, so platform crawlers can fetch the page during verification.
ALLOWED_HOSTS: list[str] = [
    "localhost",
    "127.0.0.1",
    ".ngrok-free.app",
    ".ngrok-free.dev",
    ".ngrok.app",
    ".trycloudflare.com",
    *env_list("DJANGO_ALLOWED_HOSTS"),
]
CSRF_TRUSTED_ORIGINS: list[str] = env_list("DJANGO_CSRF_TRUSTED_ORIGINS")

# The tunnel terminates TLS and forwards plain HTTP with X-Forwarded-Proto: https. Trusting the header
# makes request.is_secure() true, so absolute URLs in OG tags come out as https://.
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "whitenoise.runserver_nostatic",
    "django.contrib.staticfiles",
    # Local apps
    "apps.social",
    "apps.campaigns",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    # Facebook's crawler requires gzip/deflate support.
    "django.middleware.gzip.GZipMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "apps.social.context_processors.social_settings",
            ],
        },
    },
]

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"
# Serve static files straight from STATICFILES_DIRS (no collectstatic needed).
WHITENOISE_USE_FINDERS = True
WHITENOISE_AUTOREFRESH = True

MEDIA_URL = "media/"
MEDIA_ROOT = BASE_DIR / "media"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# --- Social sharing / Open Graph -------------------------------------------------------------
# Public origin used for every absolute URL in OG tags and share links (e.g. "https://abc.trycloudflare.com").
# Crawlers cannot reach localhost, so when this is empty the request host is used instead.
SITE_URL = os.environ.get("SITE_URL", "").rstrip("/")
SITE_NAME = os.environ.get("SITE_NAME", "Social Share")
OG_LOCALE = os.environ.get("OG_LOCALE", "en_US")
# X/Twitter handle of the site, without "@" (twitter:site + "via" in the X intent). Optional.
TWITTER_SITE = os.environ.get("TWITTER_SITE", "").lstrip("@")
# Facebook App ID (fb:app_id). Optional — only needed for Facebook Insights; the debugger just warns.
FB_APP_ID = os.environ.get("FB_APP_ID", "")
