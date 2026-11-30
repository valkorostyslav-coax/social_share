from django.db import models
from django.urls import reverse

from apps.campaigns.querysets import CampaignQuerySet
from apps.campaigns.validators import validate_hashtags
from apps.social.share_links import parse_hashtags


class Campaign(models.Model):
    """A sign-up page people are asked to share. Its fields feed the Open Graph preview card."""

    slug = models.SlugField(unique=True, max_length=80)
    title = models.CharField(
        max_length=120, help_text="og:title and the page headline. Keep it short: previews cut long titles."
    )
    tagline = models.CharField(
        max_length=160, help_text="Short line shown above the headline and in the image alt text."
    )
    image = models.ImageField(
        upload_to="campaigns/",
        width_field="image_width",
        height_field="image_height",
        help_text="og:image, shown in the preview card. Use 1200x630 (1.91:1), PNG or JPEG, under 5 MB.",
    )
    image_width = models.PositiveIntegerField(null=True, editable=False)
    image_height = models.PositiveIntegerField(null=True, editable=False)
    description = models.TextField(
        help_text="og:description: 1-2 sentences, at least 100 chars (LinkedIn warns below that). Long text is cut.",
    )
    share_text = models.CharField(
        max_length=200,
        help_text="Pre-filled post text. Only X supports it; Facebook/LinkedIn use the OG tags.",
    )
    hashtags = models.CharField(
        max_length=120,
        blank=True,
        validators=[validate_hashtags],
        help_text="Comma-separated single words, without '#'. X only.",
    )
    is_published = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = CampaignQuerySet.as_manager()

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return self.title

    def get_absolute_url(self) -> str:
        return reverse("campaigns:detail", kwargs={"slug": self.slug})

    @property
    def hashtag_list(self) -> list[str]:
        """Hashtags without "#", ready for the X intent."""
        return parse_hashtags(self.hashtags)


class Signup(models.Model):
    campaign = models.ForeignKey(Campaign, on_delete=models.CASCADE, related_name="signups")
    name = models.CharField(max_length=80)
    email = models.EmailField(help_text="Stored lower-cased; unique per campaign.")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(fields=["campaign", "email"], name="unique_signup_email_per_campaign"),
        ]

    def __str__(self) -> str:
        return f"{self.name} → {self.campaign}"
