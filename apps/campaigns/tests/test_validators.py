import pytest
from django.core.exceptions import ValidationError

from apps.campaigns.validators import validate_hashtags


@pytest.mark.parametrize("hashtags", ["", "demo", "demo, django", "#demo,#django"])
def test_valid_hashtags_pass(hashtags: str) -> None:
    validate_hashtags(hashtags)


@pytest.mark.parametrize("hashtags", ["Demo Day", "demo, two words"])
def test_hashtags_with_spaces_are_rejected(hashtags: str) -> None:
    # X rejects multi-word hashtags; catching them on save keeps the share page from failing.
    with pytest.raises(ValidationError, match="hashtag"):
        validate_hashtags(hashtags)
