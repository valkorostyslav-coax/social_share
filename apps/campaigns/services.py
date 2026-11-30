"""Business logic for campaign sign-ups."""

from django.db import IntegrityError, transaction

from apps.campaigns.exceptions import AlreadySignedUpError
from apps.campaigns.models import Campaign, Signup


def register_signup(campaign: Campaign, *, name: str, email: str) -> Signup:
    """Register ``email`` for ``campaign``; e-mails are compared case-insensitively.

    Raises:
        AlreadySignedUpError: If the e-mail is already registered for this campaign.
    """
    try:
        with transaction.atomic():
            return Signup.objects.create(campaign=campaign, name=name.strip(), email=email.strip().lower())
    except IntegrityError as exc:
        raise AlreadySignedUpError(email) from exc
