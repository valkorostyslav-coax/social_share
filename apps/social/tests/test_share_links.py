"""Share-link builders must open each platform's real share dialog with the right URL and text."""

from urllib.parse import parse_qs, urlsplit

import pytest

from apps.social.share_links import (
    build_share_links,
    facebook_share_url,
    linkedin_share_url,
    parse_hashtags,
    x_share_url,
)

PAGE = "https://share.example.com/c/demo-day/"


def _query(url: str) -> dict[str, list[str]]:
    return parse_qs(urlsplit(url).query)


def test_facebook_uses_sharer_with_u_param() -> None:
    url = facebook_share_url(PAGE)

    assert url.startswith("https://www.facebook.com/sharer/sharer.php?")
    assert _query(url) == {"u": [PAGE]}


def test_linkedin_uses_share_offsite_with_url_param() -> None:
    url = linkedin_share_url(PAGE)

    assert url.startswith("https://www.linkedin.com/sharing/share-offsite/?")
    assert _query(url) == {"url": [PAGE]}


def test_x_intent_carries_url_text_hashtags_and_via() -> None:
    url = x_share_url(PAGE, text="Join me at Demo Day!", hashtags=["demo", "django"], via="@socialshare")

    assert url.startswith("https://x.com/intent/tweet?")
    assert _query(url) == {
        "url": [PAGE],
        "text": ["Join me at Demo Day!"],
        "hashtags": ["demo,django"],
        "via": ["socialshare"],
    }


def test_x_intent_omits_empty_optional_params() -> None:
    assert _query(x_share_url(PAGE)) == {"url": [PAGE]}


def test_query_values_are_percent_encoded() -> None:
    page = "https://share.example.com/c/demo/?a=1&b=two words"

    url = x_share_url(page, text="Ready & set?")

    assert "&b=" not in url  # the inner "&" must not leak into the outer query string
    assert _query(url) == {"url": [page], "text": ["Ready & set?"]}


def test_x_intent_ignores_blank_text() -> None:
    assert _query(x_share_url(PAGE, text="   ")) == {"url": [PAGE]}


@pytest.mark.parametrize("page", ["/c/demo-day/", "localhost:8000/c/", "ftp://example.com/file", ""])
def test_relative_or_non_http_urls_are_rejected(page: str) -> None:
    # A share dialog opened with a relative URL shares nothing useful — fail loudly instead.
    with pytest.raises(ValueError, match="absolute"):
        facebook_share_url(page)


def test_build_share_links_returns_the_three_platforms_in_order() -> None:
    links = build_share_links(PAGE, text="Join me", hashtags=["demo"], via="socialshare")

    assert [link.platform for link in links] == ["facebook", "linkedin", "x"]
    assert [link.label for link in links] == ["Facebook", "LinkedIn", "X (Twitter)"]
    assert links[0].url == facebook_share_url(PAGE)
    assert links[1].url == linkedin_share_url(PAGE)
    assert links[2].url == x_share_url(PAGE, text="Join me", hashtags=["demo"], via="socialshare")


def test_parse_hashtags_splits_a_comma_separated_string() -> None:
    assert parse_hashtags(" #demo, django ,") == ["demo", "django"]
    assert parse_hashtags("") == []


@pytest.mark.parametrize("raw", ["Demo Day", "demo, two words", "#"])
def test_parse_hashtags_rejects_invalid_hashtags(raw: str) -> None:
    with pytest.raises(ValueError, match="hashtag"):
        parse_hashtags(raw)
