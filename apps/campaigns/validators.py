from django.core.exceptions import ValidationError

from apps.social.share_links import parse_hashtags


def validate_hashtags(value: str) -> None:
    """Reject hashtags X would not accept (e.g. "Demo Day"), so the share page never fails on them."""
    try:
        parse_hashtags(value)
    except ValueError as error:
        raise ValidationError(str(error)) from error
