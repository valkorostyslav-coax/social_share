from dataclasses import dataclass

from django.conf import settings

from apps.social.utils import require_absolute_url


@dataclass(frozen=True, slots=True)
class OgImage:
    url: str
    alt: str
    width: int | None = None
    height: int | None = None


@dataclass(frozen=True, slots=True)
class MetaTag:
    key: str
    content: str

    @property
    def attr(self) -> str:
        """Twitter tags use ``name=``; Open Graph and Facebook tags use ``property=``."""
        return "name" if self.key.startswith("twitter:") else "property"


@dataclass(frozen=True, slots=True)
class SocialMeta:
    """Everything a crawler needs to draw a preview card for one page.

    Raises:
        ValueError: If the title or description is empty, or a URL is not absolute.
    """

    title: str
    description: str
    url: str
    image: OgImage | None = None

    def __post_init__(self) -> None:
        for field in ("title", "description"):
            if not getattr(self, field).strip():
                raise ValueError(f"og:{field} must not be empty")
        require_absolute_url(self.url, "og:url")
        if self.image is not None:
            require_absolute_url(self.image.url, "og:image")

    def tags(self) -> list[MetaTag]:
        """Meta tags in a stable order; site-level values come from settings and are left out when empty."""
        pairs = [
            ("og:type", "website"),
            ("og:site_name", settings.SITE_NAME),
            ("og:title", self.title),
            ("og:description", self.description),
            ("og:url", self.url),
            ("og:locale", settings.OG_LOCALE),
            ("fb:app_id", settings.FB_APP_ID),
            # X falls back to og:title / og:description / og:image, so the card type is the only tag it needs.
            ("twitter:card", "summary_large_image" if self.image else "summary"),
            ("twitter:site", f"@{settings.TWITTER_SITE}" if settings.TWITTER_SITE else ""),
        ]
        if self.image:
            pairs += [
                ("og:image", self.image.url),
                ("og:image:width", str(self.image.width or "")),
                ("og:image:height", str(self.image.height or "")),
                ("og:image:alt", self.image.alt),
                ("twitter:image:alt", self.image.alt),
            ]
        return [MetaTag(key, content) for key, content in pairs if content]
