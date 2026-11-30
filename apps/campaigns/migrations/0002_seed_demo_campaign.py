from pathlib import Path

from django.core.files import File
from django.db import migrations

DEMO_SLUG = "demo-day"
DEMO_IMAGE = Path(__file__).resolve().parent.parent / "fixtures" / "demo-day-og.jpg"


def create_demo_campaign(apps, schema_editor):
    Campaign = apps.get_model("campaigns", "Campaign")
    campaign, created = Campaign.objects.get_or_create(
        slug=DEMO_SLUG,
        defaults={
            "title": "Demo Day: ship a feature people actually share",
            "tagline": "Sign up, then tell your friends — previews on Facebook, LinkedIn and X.",
            "description": (
                "An evening of 5-minute demos from developers who are leveling up their craft. "
                "Save your seat and bring a friend — it takes ten seconds."
            ),
            "share_text": "I just signed up for Demo Day — 5-minute demos from devs leveling up. Join me!",
            "hashtags": "DemoDay,Django",
        },
    )
    if created:
        with DEMO_IMAGE.open("rb") as image:
            campaign.image.save(DEMO_IMAGE.name, File(image))


def delete_demo_campaign(apps, schema_editor):
    apps.get_model("campaigns", "Campaign").objects.filter(slug=DEMO_SLUG).delete()


class Migration(migrations.Migration):
    dependencies = [("campaigns", "0001_initial")]

    operations = [migrations.RunPython(create_demo_campaign, delete_demo_campaign)]
