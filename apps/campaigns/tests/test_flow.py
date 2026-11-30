"""The sign-up → share flow and the meta tags of the shared page."""

from html.parser import HTMLParser
from io import BytesIO
from urllib.parse import parse_qs, urlsplit

import pytest
from django.core.files.base import ContentFile
from django.test import Client
from django.urls import reverse
from PIL import Image

from apps.campaigns.models import Campaign, Signup

pytestmark = pytest.mark.django_db

CANONICAL = "https://share.example.com/c/test-day/"


class _HeadParser(HTMLParser):
    """Collects <meta>, <link rel=canonical> and share-button anchors from a rendered page."""

    def __init__(self) -> None:
        super().__init__()
        self.meta: dict[str, str] = {}
        self.canonical = ""
        self.share_anchors: list[dict[str, str]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = {key: value or "" for key, value in attrs}
        if tag == "meta" and "content" in values:
            key = values.get("property") or values.get("name")
            if key:
                self.meta[key] = values["content"]
        elif tag == "link" and values.get("rel") == "canonical":
            self.canonical = values["href"]
        elif tag == "a" and "data-share-platform" in values:
            self.share_anchors.append(values)


def _parse(content: bytes) -> _HeadParser:
    parser = _HeadParser()
    parser.feed(content.decode())
    return parser


def _png(name: str = "cover.png", size: tuple[int, int] = (1200, 630)) -> ContentFile[bytes]:
    buffer = BytesIO()
    Image.new("RGB", size, "navy").save(buffer, format="PNG")
    return ContentFile(buffer.getvalue(), name=name)


@pytest.fixture
def campaign() -> Campaign:
    return Campaign.objects.create(
        slug="test-day",
        title='Test "Day" <2026>',
        tagline="Ship it with friends",
        description="A day of demos. Sign up and bring a friend.",
        share_text="I just signed up for Test Day!",
        hashtags="demo, django",
        image=_png(),
    )


def _signup(client: Client, campaign: Campaign, email: str = "ada@example.com", name: str = "Ada"):
    return client.post(campaign.get_absolute_url(), {"name": name, "email": email})


# --- The shared page: Open Graph / Twitter Card --------------------------------------------


def test_landing_page_has_all_core_og_tags(client: Client, campaign: Campaign) -> None:
    response = client.get(campaign.get_absolute_url())

    assert response.status_code == 200
    meta = _parse(response.content).meta
    assert meta["og:title"] == 'Test "Day" <2026>'  # escaped in HTML, intact once parsed
    assert meta["og:description"] == "A day of demos. Sign up and bring a friend."
    assert meta["og:url"] == CANONICAL
    assert meta["og:type"] == "website"
    assert meta["og:image"].startswith("https://share.example.com/media/campaigns/cover")
    assert meta["og:image"].endswith(".png")
    assert meta["og:image:width"] == "1200"
    assert meta["og:image:height"] == "630"
    assert meta["twitter:card"] == "summary_large_image"
    assert meta["description"] == meta["og:description"]


def test_meta_content_is_html_escaped(client: Client, campaign: Campaign) -> None:
    response = client.get(campaign.get_absolute_url())

    assert b'content="Test &quot;Day&quot; &lt;2026&gt;"' in response.content
    assert b"<2026>" not in response.content.split(b"</head>")[0]


def test_og_url_is_canonical_even_when_visited_with_tracking_params(client: Client, campaign: Campaign) -> None:
    # Facebook aggregates shares on og:url, so it must not carry utm/ref/session params.
    response = client.get(campaign.get_absolute_url() + "?utm_source=facebook&fbclid=abc")

    parsed = _parse(response.content)
    assert parsed.meta["og:url"] == CANONICAL
    assert parsed.canonical == CANONICAL


def test_replacing_the_image_changes_the_og_image_url(client: Client, campaign: Campaign) -> None:
    # Facebook caches images by URL; storage renames a file that already exists, so a re-upload gets a new URL.
    before = _parse(client.get(campaign.get_absolute_url()).content).meta["og:image"]
    campaign.image = _png("cover.png")
    campaign.save()

    after = _parse(client.get(campaign.get_absolute_url()).content).meta["og:image"]

    assert before != after


def test_uploaded_image_is_served_as_media(client: Client, campaign: Campaign) -> None:
    response = client.get(campaign.image.url)

    assert response.status_code == 200
    assert response["Content-Type"] == "image/png"


def test_unpublished_campaign_is_not_found(client: Client, campaign: Campaign) -> None:
    campaign.is_published = False
    campaign.save()

    assert client.get(campaign.get_absolute_url()).status_code == 404


def test_home_lists_published_campaigns(client: Client, campaign: Campaign) -> None:
    response = client.get("/")

    assert response.status_code == 200
    assert campaign.get_absolute_url().encode() in response.content
    assert _parse(response.content).meta["og:url"] == "https://share.example.com/"


# --- Sign-up -------------------------------------------------------------------------------


def test_signup_creates_a_signup_and_redirects_to_the_share_step(client: Client, campaign: Campaign) -> None:
    response = _signup(client, campaign)

    assert response.status_code == 302
    assert response["Location"] == reverse("campaigns:joined", kwargs={"slug": campaign.slug})
    signup = Signup.objects.get()
    assert (signup.campaign, signup.name, signup.email) == (campaign, "Ada", "ada@example.com")


def test_signup_email_is_unique_per_campaign_case_insensitively(client: Client, campaign: Campaign) -> None:
    _signup(client, campaign, email="ada@example.com")

    response = _signup(Client(), campaign, email="ADA@Example.com")

    assert response.status_code == 200
    assert b"already signed up" in response.content
    assert Signup.objects.count() == 1


def test_invalid_signup_rerenders_the_form_with_errors(client: Client, campaign: Campaign) -> None:
    response = client.post(campaign.get_absolute_url(), {"name": "", "email": "not-an-email"})

    assert response.status_code == 200
    assert b"This field is required" in response.content
    assert Signup.objects.count() == 0


def test_share_step_requires_signing_up_first(client: Client, campaign: Campaign) -> None:
    response = client.get(reverse("campaigns:joined", kwargs={"slug": campaign.slug}))

    assert response.status_code == 302
    assert response["Location"] == campaign.get_absolute_url()


# --- Share buttons -------------------------------------------------------------------------


def test_share_step_shows_buttons_for_facebook_linkedin_and_x(client: Client, campaign: Campaign) -> None:
    _signup(client, campaign)

    response = client.get(reverse("campaigns:joined", kwargs={"slug": campaign.slug}))

    assert response.status_code == 200
    anchors = {anchor["data-share-platform"]: anchor for anchor in _parse(response.content).share_anchors}
    assert set(anchors) == {"facebook", "linkedin", "x"}

    facebook = urlsplit(anchors["facebook"]["href"])
    assert f"{facebook.netloc}{facebook.path}" == "www.facebook.com/sharer/sharer.php"
    assert parse_qs(facebook.query) == {"u": [CANONICAL]}

    linkedin = urlsplit(anchors["linkedin"]["href"])
    assert f"{linkedin.netloc}{linkedin.path}" == "www.linkedin.com/sharing/share-offsite/"
    assert parse_qs(linkedin.query) == {"url": [CANONICAL]}

    x = urlsplit(anchors["x"]["href"])
    assert f"{x.netloc}{x.path}" == "x.com/intent/tweet"
    assert parse_qs(x.query) == {
        "url": [CANONICAL],
        "text": ["I just signed up for Test Day!"],
        "hashtags": ["demo,django"],
        "via": ["socialshare"],
    }

    for anchor in anchors.values():
        assert anchor["target"] == "_blank"
        assert "noopener" in anchor["rel"]


def test_share_step_is_not_indexed_and_points_crawlers_to_the_campaign(client: Client, campaign: Campaign) -> None:
    # If someone shares the thank-you URL from the address bar, the card still shows the campaign.
    _signup(client, campaign)

    parsed = _parse(client.get(reverse("campaigns:joined", kwargs={"slug": campaign.slug})).content)

    assert parsed.meta["robots"] == "noindex"
    assert parsed.meta["og:url"] == CANONICAL
    assert parsed.canonical == CANONICAL


def test_landing_page_has_no_share_buttons_before_signing_up(client: Client, campaign: Campaign) -> None:
    assert _parse(client.get(campaign.get_absolute_url()).content).share_anchors == []


# --- HTTP methods --------------------------------------------------------------------------


def test_pages_only_accept_their_http_methods(client: Client, campaign: Campaign) -> None:
    detail = campaign.get_absolute_url()
    joined = reverse("campaigns:joined", kwargs={"slug": campaign.slug})

    assert client.head(detail).status_code == 200
    assert client.put(detail).status_code == 405
    assert client.post(joined).status_code == 405
    assert client.post("/").status_code == 405
