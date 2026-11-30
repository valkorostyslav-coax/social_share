from collections.abc import Sequence
from dataclasses import dataclass
from urllib.parse import urlencode

from apps.social.utils import require_absolute_url

FACEBOOK_SHARER_URL = "https://www.facebook.com/sharer/sharer.php"
LINKEDIN_SHARE_URL = "https://www.linkedin.com/sharing/share-offsite/"
X_INTENT_URL = "https://x.com/intent/tweet"


@dataclass(frozen=True, slots=True)
class ShareLink:
    platform: str
    label: str
    url: str


def parse_hashtags(raw: str) -> list[str]:
    """Split a comma-separated string such as "#demo, django" into hashtags without "#".

    Raises:
        ValueError: If a hashtag is empty or contains whitespace.
    """
    tags = []
    for part in filter(str.strip, raw.split(",")):
        tag = part.strip().lstrip("#")
        if not tag or any(char.isspace() for char in tag):
            raise ValueError(f"Invalid hashtag {part.strip()!r}: must be a single word")
        tags.append(tag)
    return tags


def facebook_share_url(url: str) -> str:
    """Facebook share dialog for ``url``.

    Raises:
        ValueError: If ``url`` is not an absolute http(s) URL.
    """
    return f"{FACEBOOK_SHARER_URL}?{urlencode({'u': require_absolute_url(url)})}"


def linkedin_share_url(url: str) -> str:
    """LinkedIn share dialog for ``url``.

    Raises:
        ValueError: If ``url`` is not an absolute http(s) URL.
    """
    return f"{LINKEDIN_SHARE_URL}?{urlencode({'url': require_absolute_url(url)})}"


def x_share_url(url: str, text: str = "", hashtags: Sequence[str] = (), via: str = "") -> str:
    """X post composer pre-filled with ``text``, the link, ``hashtags`` (without "#") and "via @handle".

    X counts all of these against its 280-character limit and asks the user to shorten an over-long post.

    Raises:
        ValueError: If ``url`` is not an absolute http(s) URL.
    """
    params = {
        "url": require_absolute_url(url),
        "text": text.strip(),
        "hashtags": ",".join(hashtags),
        "via": via.lstrip("@"),
    }
    return f"{X_INTENT_URL}?{urlencode({key: value for key, value in params.items() if value})}"


def build_share_links(url: str, text: str = "", hashtags: Sequence[str] = (), via: str = "") -> list[ShareLink]:
    """Share buttons for ``url`` in display order: Facebook, LinkedIn, X."""
    return [
        ShareLink("facebook", "Facebook", facebook_share_url(url)),
        ShareLink("linkedin", "LinkedIn", linkedin_share_url(url)),
        ShareLink("x", "X (Twitter)", x_share_url(url, text=text, hashtags=hashtags, via=via)),
    ]
