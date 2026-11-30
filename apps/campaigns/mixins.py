from typing import Any

from django.http import HttpRequest
from django.views.generic.detail import SingleObjectMixin

from apps.campaigns.models import Campaign
from apps.social.opengraph import OgImage, SocialMeta
from apps.social.utils import absolute_url


class PublishedCampaignMixin(SingleObjectMixin[Campaign]):
    """Looks the campaign up by slug among published campaigns only; anything else is a 404."""

    # Set by View.setup() and DetailView.get(); declared so the type checker knows them in the mixins.
    object: Campaign
    request: HttpRequest

    queryset = Campaign.objects.published()


class SocialMetaMixin(PublishedCampaignMixin):
    """Adds the campaign's preview-card meta (``social_meta``) to the template context."""

    def get_social_meta(self) -> SocialMeta:
        """OG meta for the campaign. ``og:url`` is the canonical page URL, without a query string."""
        campaign = self.object
        return SocialMeta(
            title=campaign.title,
            description=campaign.description,
            url=absolute_url(self.request, campaign.get_absolute_url()),
            image=OgImage(
                url=absolute_url(self.request, campaign.image.url),
                alt=f"{campaign.title} — {campaign.tagline}",
                width=campaign.image_width,
                height=campaign.image_height,
            ),
        )

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        context = super().get_context_data(**kwargs)
        context["social_meta"] = self.get_social_meta()
        return context
