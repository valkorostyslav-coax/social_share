# Social sharing + Open Graph (Django)

A small Django app with a **sign-up → share** flow:

1. A visitor opens a campaign page, `/c/<slug>/`. This is **the page that gets shared**, and its `<head>` carries
   Open Graph and Twitter Card tags.
2. They sign up (name + e-mail) and land on `/c/<slug>/joined/`, which has **Share on Facebook / LinkedIn / X**
   buttons.
3. The platform opens its own share dialog, its crawler fetches the page's OG tags and renders a **preview card**.
   The card image (`og:image`) is the campaign's `image`, uploaded in the admin.

## Quick start

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python manage.py migrate          # also creates the sample campaign "demo-day" with a sample image
.venv/bin/python manage.py createsuperuser  # optional, for /admin/
.venv/bin/python manage.py runserver
```

Open http://localhost:8000/c/demo-day/. More campaigns can be added in `/admin/`.

### Configuration (environment variables)

| Variable | Purpose |
| --- | --- |
| `SITE_URL` | Public origin (`https://abc.trycloudflare.com`). **Every** absolute URL in OG tags and share links is built from it. When empty, the request host is used. |
| `SITE_NAME` | `og:site_name` and the site name in page titles. |
| `TWITTER_SITE` | Site handle without `@`: produces `twitter:site` and `via @…` in the X share link. Optional. |
| `FB_APP_ID` | `fb:app_id`. Optional. |
| `OG_LOCALE` | `og:locale`, defaults to `en_US`. |
| `DJANGO_DEBUG` | `0` turns debug mode off (do this whenever the dev server is exposed through a tunnel). |
| `DJANGO_ALLOWED_HOSTS`, `DJANGO_CSRF_TRUSTED_ORIGINS` | Extra hosts / origins, comma-separated. Only needed for hosts other than the built-in tunnel domains. |

## How it works

### Share links

Each platform has a public URL that opens its share dialog for the link you pass in. They are built in
[apps/social/share_links.py](apps/social/share_links.py).

| Platform | URL | Parameters |
| --- | --- | --- |
| Facebook | `https://www.facebook.com/sharer/sharer.php?u=<url>` | `u` |
| LinkedIn | `https://www.linkedin.com/sharing/share-offsite/?url=<url>` | `url` |
| X (Twitter) | `https://x.com/intent/tweet?url=…&text=…&hashtags=a,b&via=handle` | `url`, `text`, `hashtags`, `via` |

- Only X takes pre-filled text; on Facebook and LinkedIn the whole card comes from the OG tags.
- Parameter values are URL-encoded.
- The buttons are plain `<a target="_blank" rel="noopener noreferrer">` links and work without JavaScript.
  [static/js/share.js](static/js/share.js) only opens them in a centered popup.
- The shared link is always the campaign page (`og:url`), never the `/joined/` page and never a per-user URL.

### Open Graph and Twitter Card tags

[apps/social/opengraph.py](apps/social/opengraph.py) builds the tags from a `SocialMeta` object, and
[templates/social/_meta_tags.html](templates/social/_meta_tags.html) renders them on the server (crawlers do not run
JavaScript).

| Tag | Source |
| --- | --- |
| `og:title`, `og:description` | the campaign's title and description (an empty value raises `ValueError`) |
| `og:url` | the canonical absolute page URL, without a query string |
| `og:image` + `width` / `height` / `alt` | the campaign's `image`; dimensions are stored on upload |
| `og:type`, `og:site_name`, `og:locale` | `website`, `SITE_NAME`, `OG_LOCALE` |
| `twitter:card` | `summary_large_image` with an image, otherwise `summary` |
| `twitter:site`, `fb:app_id` | `TWITTER_SITE`, `FB_APP_ID` (left out when empty) |

X falls back to the `og:*` tags, so no separate `twitter:title/description/image` is emitted. An image of
1200×630 works on every platform. Replacing an image in the admin stores it under a new file name, so the image URL
changes and platform caches do not keep the old one.

## Trying the preview on a public URL

Platform crawlers cannot reach `localhost`, so expose the dev server through a tunnel and tell the app its public
address:

```bash
brew install cloudflared
cloudflared tunnel --url http://localhost:8000      # prints https://<words>.trycloudflare.com
DJANGO_DEBUG=0 SITE_URL=https://<words>.trycloudflare.com .venv/bin/python manage.py runserver
```

Open the campaign through the tunnel address, sign up and use the share buttons. The previews can be inspected with
the [Facebook Sharing Debugger](https://developers.facebook.com/tools/debug/) (**Scrape Again** refreshes its cache)
and the [LinkedIn Post Inspector](https://www.linkedin.com/post-inspector/). On X the card shows in the post composer.

Notes:

- Free ngrok shows an interstitial page to user agents containing `Mozilla`, which includes LinkedIn's crawler, so
  LinkedIn does not see the page through it. Use cloudflared.
- The Share button in a platform dialog really publishes the post.

## Project layout

```
config/settings.py    single settings module, configured via env vars
apps/social/          reusable toolkit (knows nothing about campaigns)
  share_links.py      share-dialog URLs for Facebook / LinkedIn / X
  opengraph.py        SocialMeta: OG + Twitter tags
  utils.py            absolute-URL helpers
apps/campaigns/       domain: Campaign, Signup, the sign-up → share flow
templates/social/     _meta_tags.html, _share_buttons.html
```

## Quality checks

```bash
.venv/bin/pytest
.venv/bin/ruff check . && .venv/bin/ruff format --check .
.venv/bin/mypy .                       # strict + django-stubs
.venv/bin/bandit -r apps config -c pyproject.toml
```

## Credits

Sample campaign image: [Business Meeting with Presentation](https://www.pexels.com/photo/business-meeting-with-presentation-18935245/) by Matheus Bertelli on Pexels (free to use under the Pexels License).
