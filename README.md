# brunchplz.com — static GitHub Pages build

BRUNCH, PLEASE! (Marion, Ohio) migrated off Squarespace.

- `python3 build.py` → writes `prod/` (deployed by `.github/workflows/pages.yml`).
- `optimize_images.py` → one-time download/optimization of every live photo into `assets/img/` (WebP + JPG/PNG).
- `verify.py <base-url>` → Playwright QA (console errors, broken images, horizontal overflow, live feeds) + 1440/390 screenshots in `verify/`.
- `source/` → captured live content (code blocks, page text, sitemap, product archive, routes).

## Launch switch
`LIVE_MODE = False` at the top of `build.py` = preview (noindex, no CNAME, served at /brunchplz/).
Flip to `True`, run `python3 build.py`, commit & push: adds `CNAME` (www.brunchplz.com), drops noindex,
adds sitemap.xml + robots.txt, enables GA4/TikTok/Meta pixels and the worker-first events feed.

## Live data (unchanged)
- Dates: `https://thesgtpepper.github.io/brunchplz-events/events.json` (Ticket Tailor, hourly) — checkout opens `tickets.brunchplz.com` in an overlay.
- Merch: `https://thesgtpepper.github.io/brunchplz-events/merch.json` → Ticket Tailor store (pickup at brunch).
- Forms: Jotform 263078066978069 (contact / sponsor / chat note), 263078966663069 (email + text list).
