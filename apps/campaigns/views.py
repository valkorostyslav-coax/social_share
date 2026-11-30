from typing import Any

from django.conf import settings
from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect
from django.urls import reverse
from django.views.generic import DetailView, ListView
from django.views.generic.edit import FormMixin

from apps.campaigns.exceptions import AlreadySignedUpError
from apps.campaigns.forms import SignupForm
from apps.campaigns.mixins import SocialMetaMixin
from apps.campaigns.models import Campaign, Signup
from apps.campaigns.services import register_signup
from apps.social.opengraph import SocialMeta
from apps.social.share_links import ShareLink, build_share_links
from apps.social.utils import absolute_url

# Session key holding {campaign slug: visitor name} for the campaigns this visitor signed up for.
JOINED_SESSION_KEY = "joined_campaigns"


class CampaignListView(ListView[Campaign]):
    """Home page: the published campaigns."""

    template_name = "campaigns/home.html"
    context_object_name = "campaigns"
    queryset = Campaign.objects.published()

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        context = super().get_context_data(**kwargs)
        context["social_meta"] = SocialMeta(
            title=f"{settings.SITE_NAME} — sign up and share",
            description=(
                "Pick a campaign, sign up in seconds and share it with rich previews on Facebook, LinkedIn and X."
            ),
            url=absolute_url(self.request, "/"),
        )
        return context


class CampaignDetailView(SocialMetaMixin, FormMixin[SignupForm], DetailView[Campaign]):
    """The shared page: landing + sign-up form. A successful sign-up redirects to the share step."""

    template_name = "campaigns/detail.html"
    form_class = SignupForm

    def post(self, request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponse:
        self.object = self.get_object()
        form = self.get_form()
        return self.form_valid(form) if form.is_valid() else self.form_invalid(form)

    def form_valid(self, form: SignupForm) -> HttpResponse:
        try:
            signup = register_signup(self.object, name=form.cleaned_data["name"], email=form.cleaned_data["email"])
        except AlreadySignedUpError:
            form.add_error("email", "This e-mail has already signed up for this campaign.")
            return self.form_invalid(form)
        self.remember_signup(signup)
        return super().form_valid(form)

    def get_success_url(self) -> str:
        return reverse("campaigns:joined", kwargs={"slug": self.object.slug})

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        context = super().get_context_data(**kwargs)
        context["signup_count"] = self.object.signups.count()
        return context

    def remember_signup(self, signup: Signup) -> None:
        """Store the visitor's name in the session so the share step can greet them."""
        joined = self.request.session.get(JOINED_SESSION_KEY, {})
        joined[signup.campaign.slug] = signup.name
        self.request.session[JOINED_SESSION_KEY] = joined


class CampaignJoinedView(SocialMetaMixin, DetailView[Campaign]):
    """Thank-you page with the share buttons. Not indexed; its OG tags point at the campaign page."""

    template_name = "campaigns/joined.html"

    def get(self, request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponse:
        self.object = self.get_object()
        name = self.get_signed_up_name()
        if name is None:
            return redirect(self.object)
        return self.render_to_response(self.get_context_data(name=name))

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        context = super().get_context_data(**kwargs)
        context.update(
            share_links=self.get_share_links(context["social_meta"].url),
            share_url=context["social_meta"].url,
        )
        return context

    def get_share_links(self, url: str) -> list[ShareLink]:
        """Share buttons for ``url``, pre-filled with the campaign's text and hashtags for X."""
        campaign = self.object
        return build_share_links(
            url, text=campaign.share_text, hashtags=campaign.hashtag_list, via=settings.TWITTER_SITE
        )

    def get_signed_up_name(self) -> str | None:
        """Name the visitor signed up with for this campaign, or None if they have not signed up."""
        name: str | None = self.request.session.get(JOINED_SESSION_KEY, {}).get(self.object.slug)
        return name
