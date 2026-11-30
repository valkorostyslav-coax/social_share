from django.contrib import admin
from django.db.models import Count, QuerySet
from django.http import HttpRequest

from apps.campaigns.models import Campaign, Signup


@admin.register(Campaign)
class CampaignAdmin(admin.ModelAdmin[Campaign]):
    list_display = ("title", "slug", "is_published", "signup_count", "updated_at")
    list_filter = ("is_published",)
    prepopulated_fields = {"slug": ("title",)}
    readonly_fields = ("created_at", "updated_at")
    fieldsets = (
        (None, {"fields": ("title", "slug", "is_published")}),
        ("Open Graph preview", {"fields": ("image", "tagline", "description")}),
        ("Share buttons", {"fields": ("share_text", "hashtags")}),
        ("Timestamps", {"fields": ("created_at", "updated_at")}),
    )

    def get_queryset(self, request: HttpRequest) -> QuerySet[Campaign]:
        return super().get_queryset(request).annotate(signup_total=Count("signups"))

    @admin.display(description="Sign-ups", ordering="signup_total")
    def signup_count(self, obj: Campaign) -> int:
        return getattr(obj, "signup_total", 0)


@admin.register(Signup)
class SignupAdmin(admin.ModelAdmin[Signup]):
    list_display = ("name", "email", "campaign", "created_at")
    list_filter = ("campaign",)
    search_fields = ("name", "email")
    list_select_related = ("campaign",)
