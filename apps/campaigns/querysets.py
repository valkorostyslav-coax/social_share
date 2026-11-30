from typing import TYPE_CHECKING, Self

from django.db import models

if TYPE_CHECKING:
    from apps.campaigns.models import Campaign  # noqa: F401  (used in the string annotation below)


class CampaignQuerySet(models.QuerySet["Campaign"]):
    def published(self) -> Self:
        """Campaigns visible on the site."""
        return self.filter(is_published=True)
