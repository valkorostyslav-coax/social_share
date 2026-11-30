"""Open Graph + Twitter Card meta: the tags every platform's crawler reads to draw the preview card."""

from typing import Any

import pytest
from django.test import override_settings

from apps.social.opengraph import OgImage, SocialMeta

PAGE = "https://share.example.com/c/demo-day/"
IMAGE = OgImage(url="https://share.example.com/media/cover.png", alt="Demo Day", width=1200, height=630)


def _as_dict(meta) -> dict[str, str]:
    return {tag.key: tag.content for tag in meta.tags()}


def test_core_og_tags_are_emitted_as_property_attributes() -> None:
    meta = SocialMeta(title="Demo Day", description="Join us.", url=PAGE, image=IMAGE)

    tags = {tag.key: tag for tag in meta.tags()}
    for key, expected in {
        "og:title": "Demo Day",
        "og:description": "Join us.",
        "og:url": PAGE,
        "og:type": "website",
        "og:image": IMAGE.url,
    }.items():
        assert tags[key].attr == "property"
        assert tags[key].content == expected


def test_image_dimensions_type_and_alt_are_declared() -> None:
    # Width/height let Facebook render the image on the very first share, before it downloads it.
    tags = _as_dict(SocialMeta(title="T", description="D", url=PAGE, image=IMAGE))

    assert tags["og:image:width"] == "1200"
    assert tags["og:image:height"] == "630"
    assert tags["og:image:alt"] == "Demo Day"


@override_settings(SITE_NAME="Social Share", OG_LOCALE="uk_UA", FB_APP_ID="1234", TWITTER_SITE="socialshare")
def test_site_level_tags_come_from_settings() -> None:
    tags = _as_dict(SocialMeta(title="T", description="D", url=PAGE, image=IMAGE))

    assert tags["og:site_name"] == "Social Share"
    assert tags["og:locale"] == "uk_UA"
    assert tags["fb:app_id"] == "1234"
    assert tags["twitter:site"] == "@socialshare"


@override_settings(FB_APP_ID="", TWITTER_SITE="")
def test_optional_site_tags_are_omitted_when_not_configured() -> None:
    tags = _as_dict(SocialMeta(title="T", description="D", url=PAGE, image=IMAGE))

    assert "fb:app_id" not in tags
    assert "twitter:site" not in tags


def test_twitter_card_is_large_image_and_reuses_og_for_the_rest() -> None:
    # X falls back to og:title / og:description / og:image, so only twitter:card is mandatory.
    meta = SocialMeta(title="T", description="D", url=PAGE, image=IMAGE)
    tags = {tag.key: tag for tag in meta.tags()}

    assert tags["twitter:card"].attr == "name"
    assert tags["twitter:card"].content == "summary_large_image"
    assert tags["twitter:image:alt"].content == "Demo Day"
    assert "twitter:title" not in tags
    assert "twitter:description" not in tags
    assert "twitter:image" not in tags


def test_without_image_the_twitter_card_falls_back_to_summary() -> None:
    tags = _as_dict(SocialMeta(title="T", description="D", url=PAGE))

    assert tags["twitter:card"] == "summary"
    assert "og:image" not in tags


@pytest.mark.parametrize(("field", "value"), [("title", "  "), ("description", "")])
def test_empty_title_or_description_is_an_error(field: str, value: str) -> None:
    # A missing og:title / og:description makes platforms guess from page text — fail at build time.
    kwargs: dict[str, Any] = {"title": "T", "description": "D", "url": PAGE, field: value}

    with pytest.raises(ValueError, match=field):
        SocialMeta(**kwargs)


@pytest.mark.parametrize(
    ("url", "image_url"),
    [("/c/demo-day/", IMAGE.url), (PAGE, "/static/og.png")],
)
def test_relative_page_or_image_url_is_an_error(url: str, image_url: str) -> None:
    # Crawlers resolve nothing: og:url and og:image must be absolute.
    image = OgImage(url=image_url, alt="x")

    with pytest.raises(ValueError, match="absolute"):
        SocialMeta(title="T", description="D", url=url, image=image)


def test_unknown_image_dimensions_are_omitted() -> None:
    tags = _as_dict(SocialMeta(title="T", description="D", url=PAGE, image=OgImage(url=IMAGE.url, alt="x")))

    assert "og:image" in tags
    assert "og:image:width" not in tags
    assert "og:image:height" not in tags
