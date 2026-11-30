import pytest
from django.core.exceptions import ValidationError

from apps.campaigns.models import Campaign


def _campaign(hashtags: str = "") -> Campaign:
    return Campaign(slug="day", title="Day", tagline="t", description="d", share_text="s", hashtags=hashtags)


def test_hashtags_field_rejects_multi_word_hashtags() -> None:
    with pytest.raises(ValidationError) as error:
        _campaign("Demo Day").clean_fields()

    assert "hashtags" in error.value.message_dict


def test_hashtag_list_strips_hash_signs() -> None:
    assert _campaign(" #demo, django ,").hashtag_list == ["demo", "django"]


@pytest.mark.django_db
def test_published_excludes_unpublished_campaigns() -> None:
    Campaign.objects.create(slug="visible", title="A", tagline="t", description="d", share_text="s")
    Campaign.objects.create(slug="hidden", title="B", tagline="t", description="d", share_text="s", is_published=False)

    slugs = set(Campaign.objects.published().values_list("slug", flat=True))

    assert "visible" in slugs
    assert "hidden" not in slugs
