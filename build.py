#!/usr/bin/env python3
"""Static GitHub Pages build for brunchplz.com (BRUNCH, PLEASE!).

    python3 build.py          -> writes prod/

LAUNCH SWITCH: flip LIVE_MODE to True on DNS cutover day. That one line:
  * writes prod/CNAME = www.brunchplz.com and serves from the domain root (BASE = '')
  * removes <meta name="robots" content="noindex, nofollow">
  * writes sitemap.xml + robots.txt (Allow + Sitemap)
  * turns on GA4 / TikTok / Meta pixels and the worker-first events feed
"""
LIVE_MODE = False   # <- the 1-line switch. Keep False until Alex green-lights DNS.

import html, json, os, re, shutil
from bs4 import BeautifulSoup

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, 'source')
OUT = os.path.join(HERE, 'prod')
DOMAIN = 'www.brunchplz.com'
SITE_URL = 'https://' + DOMAIN if LIVE_MODE else 'https://thesgtpepper.github.io/brunchplz'
BASE = '' if LIVE_MODE else '/brunchplz'
YEAR = 2026

EVENTS_FEED = 'https://thesgtpepper.github.io/brunchplz-events/events.json'
WORKER_FEED = 'https://brunchplz-chat.brunchplz.workers.dev/events.json'  # allow-listed for www.brunchplz.com only
MERCH_FEED = 'https://thesgtpepper.github.io/brunchplz-events/merch.json'
STORE = 'https://tickets.brunchplz.com/events/brickyardonmain/store'
NOTE_FORM = '263078066978069'   # Jotform "send us a note" (same form as the homepage contact section)
PROOF = '15,000+ guests from 47 states and 5 countries'
EMAIL, PHONE, PHONE_TEL = 'hello@brunchplz.com', '740-661-0042', '+17406610042'
ADDRESS = '320 W. Center St., Marion, OH 43302'
MAPS = 'https://www.google.com/maps/search/?api=1&query=Bucci%27s+Italian+Scratch+Kitchen+Marion+OH'
SOCIAL = [('Instagram', 'https://www.instagram.com/brunch.plz/'),
          ('TikTok', 'https://www.tiktok.com/@brunchplz'),
          ('Facebook', 'https://www.facebook.com/p/Brunch-Please-61586986749348/')]
FAMILY = [("Bucci's Italian", 'https://www.buccisitalian.com'),
          ('SANTA, PLEASE!', 'https://www.santaplz.com'),
          ('The Brunch House', 'https://www.staybrunch.com'),
          ('Passenger & Rail Co.', 'https://www.passengerandrail.com/'),
          ('The Brickyard on Main', 'https://brickyardonmain.com/'),
          ('Urban501', 'https://urban501.com/')]
NAV = [('Tickets', '/tickets/'), ('Menu', '/menu/'), ('Merch', '/shop/'), ('FAQ', '/faqs/'),
       ('Sponsor', '/contact-6/'), ('Contact', '/contact/')]

IMG = json.load(open(os.path.join(SRC, 'image_sizes.json')))
RAWMAP = json.load(open(os.path.join(SRC, 'raw_map.json')))
# live Squarespace / brunchplz-events URL (no query) -> local asset name
HASH2NAME = {'ede49fe9be': 'logo.png', 'e5960a1c7a': 'hero-crowd.jpg', '447b165d28': 'santa-please-cover.jpg',
             '5e905e8bf3': 'christmas-bar-rendering.jpg', 'e042d49207': 'buccis-dining.jpg',
             '16e3d00e79': 'brunch-house.jpg', '1394bc211a': 'logo-614now.png', '912c4165a7': 'logo-heritage-ohio.png'}
URL2LOCAL = {RAWMAP[h]['url']: n for h, n in HASH2NAME.items()}
for n in ['abc', 'fox', 'co-100']:
    URL2LOCAL['https://thesgtpepper.github.io/brunchplz-events/assets/logos/%s.svg' % n] = 'logo-%s.svg' % n


# ---------------------------------------------------------------- GEO/AEO (Dec 13, 2026)
import datetime, urllib.request
AI_BOTS = ['OAI-SearchBot', 'ChatGPT-User', 'GPTBot', 'PerplexityBot', 'Perplexity-User', 'ClaudeBot', 'Claude-SearchBot',
           'Claude-User', 'Google-Extended', 'Applebot', 'Applebot-Extended', 'Bingbot', 'Amazonbot']
PROD_URL = 'https://www.brunchplz.com'   # facts in llms.txt / @id always point at the real domain
ADDR_LD = {"@type": "PostalAddress", "streetAddress": "320 W. Center St.", "addressLocality": "Marion",
           "addressRegion": "OH", "postalCode": "43302", "addressCountry": "US"}
VENUE_LD = {"@type": "Place", "name": "Bucci’s Italian Scratch Kitchen", "address": ADDR_LD, "url": "https://www.buccisitalian.com/"}
ORG_LD = {"@context": "https://schema.org", "@type": "Organization", "@id": PROD_URL + "/#org", "name": "BRUNCH, PLEASE!",
          "url": PROD_URL + "/", "logo": SITE_URL + "/assets/img/logo.png", "email": EMAIL, "telephone": PHONE,
          "description": "A ticketed, mimosa-fueled throwback singalong brunch at Bucci’s in Marion, Ohio, every Saturday and Sunday at 10 AM. From the team behind BRUNCH, PLEASE!: " + PROOF + ".",
          "address": ADDR_LD, "sameAs": [x[1] for x in SOCIAL]}
CACHE = os.path.join(SRC, 'events_cache.json')


def upcoming_events():
    """Ticket Tailor feed (brunchplz-events/events.json) -> upcoming BRUNCH, PLEASE! dates, rendered at build time."""
    data = None
    try:
        data = json.load(urllib.request.urlopen(EVENTS_FEED, timeout=20))
        json.dump(data, open(CACHE, 'w'), indent=1)
    except Exception as e:
        print('events feed unavailable (%s); using cache' % e)
        if os.path.exists(CACHE):
            data = json.load(open(CACHE))
    today = datetime.date.today().isoformat()
    evs = [e for e in (data or {}).get('events', []) if e.get('date', '') >= today and e.get('start_iso')]
    return sorted(evs, key=lambda e: e['start_iso'])


def event_ld(e):
    start = e['start_iso']; end = start[:11] + '14:00:00' + start[19:]
    d = {"@context": "https://schema.org", "@type": "Event", "name": e.get('name') or 'BRUNCH, PLEASE!',
         "startDate": start, "endDate": end, "eventStatus": "https://schema.org/EventScheduled",
         "eventAttendanceMode": "https://schema.org/OfflineEventAttendanceMode", "location": VENUE_LD,
         "image": [SITE_URL + '/assets/img/pink-banner.jpg'],
         "description": "Mimosa-fueled throwback singalong brunch at Bucci’s in Marion, Ohio. Doors at 10 AM, wraps at 2 PM. Ticket covers admission and entertainment; food and drinks are purchased at brunch.",
         "organizer": {"@type": "Organization", "@id": PROD_URL + "/#org", "name": "BRUNCH, PLEASE!", "url": PROD_URL + "/"}}
    if e.get('url'):
        o = {"@type": "Offer", "url": e['url'], "priceCurrency": "USD",
             "availability": "https://schema.org/SoldOut" if e.get('sold_out') else "https://schema.org/InStock"}
        if e.get('from_price') is not None: o["price"] = "%.2f" % float(e['from_price'])
        d["offers"] = o
    return d


def dates_html(evs):
    if not evs:
        return ''
    li = ''.join('<li><a href="%s" target="_blank" rel="noopener">%s · 10 AM–2 PM</a><span>%s</span></li>' % (
        esc(e.get('url') or u('/tickets/')), esc(e.get('label', e['date']).replace(' 10:00 AM', '')),
        'Sold out · join the waitlist' if e.get('sold_out') else ('Tickets from $%.0f' % e['from_price'] if e.get('from_price') else 'Tickets available'))
        for e in evs)
    return ('<section class="bpx-sec bpx-upd" aria-labelledby="upd-h"><div class="bpx-w"><p class="bpx-kick">Upcoming dates</p>'
            '<h2 id="upd-h">Every Saturday &amp; Sunday <em>at 10 AM</em></h2><ul class="bpx-dates">%s</ul>'
            '<p class="bpx-note">At Bucci’s, 320 W. Center St., Marion, OH 43302. New dates drop often, so <a href="%s">join the list</a> for first dibs.</p></div></section>'
            '<style>.bpx-dates{list-style:none;margin:18px 0;padding:0;display:grid;gap:10px}.bpx-dates li{display:flex;flex-wrap:wrap;justify-content:space-between;gap:8px;padding:14px 18px;border-radius:14px;background:rgba(255,31,142,.08);font-weight:600}.bpx-dates a{text-decoration:underline}</style>'
            % (li, u('/list/')))


def llms_txt(evs):
    dl = '\n'.join('- %s, 10 AM–2 PM: %s (%s)' % (e.get('label', e['date']).replace(' 10:00 AM', ''), 'sold out' if e.get('sold_out') else 'tickets available', e.get('url', '')) for e in evs[:12])
    return f"""# BRUNCH, PLEASE!

> A ticketed, mimosa-fueled throwback singalong brunch at Bucci’s Italian Scratch Kitchen in downtown Marion, Ohio, every Saturday and Sunday at 10 AM. From the team behind BRUNCH, PLEASE!: {PROOF}.

## Essentials
- Where: Bucci’s Italian Scratch Kitchen, {ADDRESS}, USA (free on-site parking; wheelchair ramps and ADA restrooms)
- When: Saturdays and Sundays; doors open at 10 AM, wraps up at 2 PM
- Tickets: {PROD_URL}/tickets/ (all sales final; tickets are transferable). Food and drinks are purchased at brunch.
- Seating: tables are assigned; buy your group's tickets under one name to sit together
- Age: marketed as 21+ (email for exceptions)
- Contact: {EMAIL} · {PHONE}

## Upcoming dates (as of the last site build)
{dl or '- See ' + PROD_URL + '/tickets/'}

## Key pages
- [Tickets]({PROD_URL}/tickets/)
- [Menu]({PROD_URL}/menu/)
- [FAQs]({PROD_URL}/faqs/)
- [Plan your visit]({PROD_URL}/plan-your-visit/)
- [Join the list]({PROD_URL}/list/)

## Sister brands (same team, Marion, Ohio)
- [Bucci’s Italian Scratch Kitchen](https://www.buccisitalian.com/): scratch-made Italian restaurant, home of BRUNCH, PLEASE!
- [The Brunch House](https://www.staybrunch.com/): rooms a 30-second walk from brunch; book direct at https://book.staybrunch.com/
- [Passenger & Rail Co.](https://www.passengerandrail.com/): music, spirits and games in the 1928 trolley station
- [SANTA, PLEASE!](https://www.santaplz.com/): kids’ Christmas mission. Sundays through Dec 20, 2026 at 3 PM and 5 PM, plus Monday, Dec 21, 2026 at 4 PM and 6 PM
- [The Brickyard on Main](https://brickyardonmain.com/) and [Urban501](https://urban501.com/): wedding and event venues
"""


def robots_txt():
    if not LIVE_MODE:
        return 'User-agent: *\nDisallow: /\n'
    return ('User-agent: *\nAllow: /\n\n# AI search and assistant crawlers: welcome\n' + ''.join('User-agent: %s\n' % b for b in AI_BOTS)
            + 'Allow: /\n\nSitemap: %s/sitemap.xml\n' % SITE_URL)


def u(path):
    """Root-relative internal URL -> base-prefixed URL."""
    return BASE + path


def esc(s):
    return html.escape(s, quote=True)


def pic(name, alt, cls='', lazy=True, sizes=None, prio=False, ext='jpg'):
    """<picture> with WebP + JPG/PNG fallback, intrinsic size to prevent layout shift."""
    w, h = IMG[name]
    a = ' class="%s"' % cls if cls else ''
    load = ' loading="lazy"' if lazy else ''
    fp = ' fetchpriority="high"' if prio else ''
    return ('<picture><source type="image/webp" srcset="{b}.webp"><img src="{b}.{e}" alt="{alt}" width="{w}" height="{h}"'
            ' decoding="async"{load}{fp}{a}></picture>').format(b=u('/assets/img/' + name), e=ext, alt=esc(alt), w=w, h=h,
                                                                 load=load, fp=fp, a=a)


def localize(s):
    """Swap every Squarespace-CDN / remote asset URL for the local optimized copy, base-prefix internal links."""
    def rep(m):
        url = html.unescape(m.group(0))
        base = url.split('?')[0]
        if base in URL2LOCAL:
            n = URL2LOCAL[base]
            if n.endswith('.svg'):
                return '/assets/img/' + n          # BASE is added by the internal-link pass below
            stem, ext = n.rsplit('.', 1)
            return '/assets/img/%s.webp' % stem + '" onerror="this.onerror=null;this.src=\'' + u('/assets/img/' + n) + '\''
        return m.group(0)
    s = re.sub(r'https://(?:images|video)\.squarespace-cdn\.com/[^"\'\s)]+|https://thesgtpepper\.github\.io/brunchplz-events/assets/[^"\'\s)]+', rep, s)
    # internal root-relative links (but not protocol-relative //)
    s = re.sub(r'(href|src|action)="/(?!/)', lambda m: '%s="%s/' % (m.group(1), BASE), s)
    s = s.replace("href=\"" + BASE + "/#bpzh-dates\"", 'href="' + u('/tickets/') + '"')
    # nicer canonical slugs with trailing slash (avoids the GitHub Pages 301 hop)
    for slug in ['tickets', 'menu', 'shop', 'faqs', 'list', 'privacy-policy', 'contact', 'contact-6']:
        s = s.replace('href="%s/%s"' % (BASE, slug), 'href="%s/%s/"' % (BASE, slug))
    s = re.sub(r'<link href="https://fonts\.googleapis\.com/css2[^>]*>', '', s)   # fonts load once in <head>
    s = s.replace('<link href="https://fonts.googleapis.com" rel="preconnect"/>', '')
    if not LIVE_MODE:   # the chat worker only allows www.brunchplz.com, so preview reads the GitHub feed directly
        s = s.replace("var FEED='%s'" % WORKER_FEED, "var FEED='%s'" % EVENTS_FEED)
    return s


def block(name):
    return open(os.path.join(SRC, 'blocks', name)).read()


# ---------------------------------------------------------------- shared chrome
def head(title, desc, path, og='pink-banner', extra=''):
    robots = '' if LIVE_MODE else '<meta name="robots" content="noindex, nofollow">\n'
    w, h = IMG[og]
    ld = {"@context": "https://schema.org", "@type": "EntertainmentBusiness", "name": "BRUNCH, PLEASE!",
          "url": "https://www.brunchplz.com/", "email": EMAIL, "telephone": PHONE,
          "image": SITE_URL + '/assets/img/pink-banner.jpg',
          "address": {"@type": "PostalAddress", "streetAddress": "320 W. Center St.", "addressLocality": "Marion",
                      "addressRegion": "OH", "postalCode": "43302", "addressCountry": "US"},
          "sameAs": [s[1] for s in SOCIAL]}
    analytics = ''
    if LIVE_MODE:
        analytics = '''<script async src="https://www.googletagmanager.com/gtag/js?id=G-3HJL2YDLGH"></script>
<script>window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push(arguments)}gtag('js',new Date());gtag('config','G-3HJL2YDLGH');</script>
<script>!function(w,d,t){w.TiktokAnalyticsObject=t;var ttq=w[t]=w[t]||[];ttq.methods=["page","track","identify","instances","debug","on","off","once","ready","alias","group","enableCookie","disableCookie","holdConsent","revokeConsent","grantConsent"],ttq.setAndDefer=function(t,e){t[e]=function(){t.push([e].concat(Array.prototype.slice.call(arguments,0)))}};for(var i=0;i<ttq.methods.length;i++)ttq.setAndDefer(ttq,ttq.methods[i]);ttq.instance=function(t){for(var e=ttq._i[t]||[],n=0;n<ttq.methods.length;n++)ttq.setAndDefer(e,ttq.methods[n]);return e},ttq.load=function(e,n){var r="https://analytics.tiktok.com/i18n/pixel/events.js",o=n&&n.partner;ttq._i=ttq._i||{},ttq._i[e]=[],ttq._i[e]._u=r,ttq._t=ttq._t||{},ttq._t[e]=+new Date,ttq._o=ttq._o||{},ttq._o[e]=n||{};n=document.createElement("script");n.type="text/javascript",n.async=!0,n.src=r+"?sdkid="+e+"&lib="+t;e=document.getElementsByTagName("script")[0];e.parentNode.insertBefore(n,e)};ttq.load('D24GHGRC77UCI3DBNBPG');ttq.page()}(window,document,'ttq');</script>
<script>!function(f,b,e,v,n,t,s){if(f.fbq)return;n=f.fbq=function(){n.callMethod?n.callMethod.apply(n,arguments):n.queue.push(arguments)};if(!f._fbq)f._fbq=n;n.push=n;n.loaded=!0;n.version='2.0';n.queue=[];t=b.createElement(e);t.async=!0;t.src=v;s=b.getElementsByTagName(e)[0];s.parentNode.insertBefore(t,s)}(window,document,'script','https://connect.facebook.net/en_US/fbevents.js');fbq('init','2120034735157635');fbq('track','PageView');</script>
'''
    return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
{robots}<link rel="canonical" href="{SITE_URL}{path}">
<meta name="theme-color" content="#ff1f8e">
<meta property="og:type" content="website">
<meta property="og:site_name" content="BRUNCH, PLEASE!">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{SITE_URL}{path}">
<meta property="og:image" content="{SITE_URL}/assets/img/{og}.jpg">
<meta property="og:image:width" content="{w}"><meta property="og:image:height" content="{h}">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" type="image/png" sizes="32x32" href="{u('/assets/img/favicon-32.png')}">
<link rel="apple-touch-icon" href="{u('/assets/img/apple-touch-icon.png')}">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Anton&family=Inter:wght@400;500;600;700;800&display=swap">
<link rel="preconnect" href="https://thesgtpepper.github.io" crossorigin>
<link rel="stylesheet" href="{u('/assets/site.css')}?v={CSSV}">
<script type="application/ld+json">{json.dumps(ld)}</script>
{extra}{analytics}</head>
'''


def header(path):
    links = ''.join('<a href="%s"%s>%s</a>' % (u(p), ' aria-current="page"' if path == p else '', t) for t, p in NAV)
    dl = ''.join('<a href="%s"%s>%s</a>' % (u(p), ' aria-current="page"' if path == p else '', t) for t, p in
                 [('Home', '/')] + NAV + [('Photos', '/photo-gallery/'), ('Plan your visit', '/plan-your-visit/'),
                                          ('Join the list', '/list/')])
    soc = ''.join('<a href="%s" target="_blank" rel="noopener">%s</a>' % (h, t) for t, h in SOCIAL)
    return f'''<a class="bpx-skip" href="#main">Skip to content</a>
<header class="bpx-nav" id="bpx-nav">
<a class="bpx-logo" href="{u('/')}" aria-label="BRUNCH, PLEASE! home">{pic('logo', 'BRUNCH, PLEASE!', lazy=False, ext='png')}</a>
<nav class="bpx-links" aria-label="Main">{links}</nav>
<div class="bpx-nr"><a class="bpx-pill" href="{u('/tickets/')}">Get tickets</a>
<button class="bpx-burger" type="button" aria-expanded="false" aria-controls="bpx-drawer" aria-label="Open menu"><span></span><span></span><span></span></button></div>
</header>
<div class="bpx-drawer" id="bpx-drawer" hidden><nav aria-label="Mobile">{dl}</nav><div class="bpx-dsoc">{soc}</div>
<a class="bpx-pill bpx-dcta" href="{u('/tickets/')}">Get tickets</a></div>
'''


def footer():
    soc = ''.join('<a href="%s" target="_blank" rel="noopener">%s</a>' % (h, t) for t, h in SOCIAL)
    fam = ''.join('<a href="%s" target="_blank" rel="noopener">%s</a>' % (h, t) for t, h in FAMILY)
    exp = ''.join('<a href="%s">%s</a>' % (u(p), t) for t, p in
                  [('Tickets', '/tickets/'), ('Menu', '/menu/'), ('Merch', '/shop/'), ('FAQs', '/faqs/'),
                   ('Photos', '/photo-gallery/'), ('Plan your visit', '/plan-your-visit/'),
                   ('Building tour', '/building-tour/'), ('Join the list', '/list/'), ('Sponsor', '/contact-6/'),
                   ('Contact', '/contact/')])
    chat = localize(block('chat_widget.html'))
    return f'''<footer class="bpx-ft">
<div class="bpx-ftg">
<div class="bpx-fb"><a class="bpx-flogo" href="{u('/')}">BRUNCH,<br><em>PLEASE!</em></a>
<p class="bpx-proof">{PROOF}.</p>
<a class="bpx-pill" href="{u('/tickets/')}">Get tickets</a></div>
<div><h3>Visit</h3><p>BRUNCH, PLEASE! at Bucci’s<br><a href="{MAPS}" target="_blank" rel="noopener">{ADDRESS}</a></p>
<p>Doors open at 10 AM · we wrap up at 2.</p>
<p><a href="mailto:{EMAIL}">{EMAIL}</a><br><a href="tel:{PHONE_TEL}">{PHONE}</a></p></div>
<div><h3>Explore</h3><div class="bpx-fl">{exp}</div></div>
<div><h3>Follow</h3><div class="bpx-fl">{soc}</div><h3 class="bpx-fam">The family</h3><div class="bpx-fl">{fam}</div></div>
</div>
<div class="bpx-fbot"><span>© {YEAR} BRUNCH, PLEASE! · Marion, Ohio</span><a href="{u('/privacy-policy/')}">Privacy Policy</a></div>
</footer>
<script>window.BPZ_CHAT_ENDPOINT="https://brunchplz-chat.brunchplz.workers.dev";window.BPZ_NOTE_ACTION="https://submit.jotform.com/submit/{NOTE_FORM}";</script>
{chat}
<script src="{u('/assets/site.js')}?v={CSSV}" defer></script>
'''


SC = '<' + '/script>'


def page(path, title, desc, body, og='pink-banner', extra_head='', body_cls='', extra_ld=()):
    extra_head += ''.join('<script type="application/ld+json">' + json.dumps(x, ensure_ascii=False) + SC + '\n' for x in extra_ld)
    out = head(title, desc, path, og, extra_head) + '<body class="%s">\n' % body_cls + header(path) + \
        '<main id="main">\n' + body + '\n</main>\n' + footer() + '</body>\n</html>\n'
    assert 'scream-sing' not in out.lower() and 'world famous' not in out.lower(), path
    d = os.path.join(OUT, path.strip('/'))
    os.makedirs(d, exist_ok=True)
    open(os.path.join(d, 'index.html'), 'w').write(out)
    PAGES.append(path)


def redirect(slug, to):
    d = os.path.join(OUT, slug.strip('/'))
    os.makedirs(d, exist_ok=True)
    tgt = u(to)
    robots = '' if LIVE_MODE else '<meta name="robots" content="noindex, nofollow">'
    open(os.path.join(d, 'index.html'), 'w').write(
        f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Redirecting… BRUNCH, PLEASE!</title>{robots}'
        f'<link rel="canonical" href="{SITE_URL}{to}"><meta http-equiv="refresh" content="0; url={tgt}">'
        f'<script>location.replace("{tgt}"+location.hash)</script></head><body><p>Moved to <a href="{tgt}">{SITE_URL}{to}</a>.</p></body></html>\n')
    REDIRECTS.append((slug, to))


def note_form(fid, prefix='', button='Send'):
    pre = ' data-prefix="%s"' % esc(prefix) if prefix else ''
    return f'''<iframe name="{fid}-sink" title="" aria-hidden="true" hidden></iframe>
<form class="bpx-form" action="https://submit.jotform.com/submit/{NOTE_FORM}" method="post" target="{fid}-sink" accept-charset="utf-8"{pre}>
<input type="hidden" name="formID" value="{NOTE_FORM}">
<div class="bpx-r2"><label>First name*<input name="q2_q2_fullname0[first]" required autocomplete="given-name"></label>
<label>Last name*<input name="q2_q2_fullname0[last]" required autocomplete="family-name"></label></div>
<div class="bpx-r2"><label>Email*<input type="email" name="q3_q3_email1" required autocomplete="email"></label>
<label>Phone <span>(optional)</span><input type="tel" name="q4_q4_phone2[full]" autocomplete="tel"></label></div>
<label>Message*<textarea name="q5_q5_textarea3" rows="5" required></textarea></label>
<input type="text" name="website" class="bpx-hp" tabindex="-1" autocomplete="off" aria-hidden="true">
<button class="bpx-pill" type="submit">{button}</button>
<p class="bpx-ok" hidden>Thanks! We got your message and will get back to you soon.</p></form>'''


def page_hero(kicker, h1, sub='', img=None, alt='', cta=None):
    bg = '<div class="bpx-phbg">%s</div>' % pic(img, alt, lazy=False, prio=True) if img else ''
    c = ''.join('<a class="bpx-pill%s" href="%s">%s</a>' % (' bpx-ghost' if i else '', h, t) for i, (t, h) in enumerate(cta or []))
    return f'''<section class="bpx-ph{' bpx-ph-img' if img else ''}">{bg}<div class="bpx-phin">
<p class="bpx-kick">{kicker}</p><h1>{h1}</h1>{'<p class="bpx-sub">%s</p>' % sub if sub else ''}{'<div class="bpx-ctas">%s</div>' % c if c else ''}</div></section>'''


# ---------------------------------------------------------------- pages
def build_home():
    soup = BeautifulSoup(localize(block('blk_root.html')), 'html.parser')
    root = soup.find(id='bpzh')
    root.find('nav').decompose()           # replaced by the shared site header
    root.find('div', class_='ft').decompose()  # replaced by the shared site footer
    hero = root.find('header', class_='hero')
    hero.name = 'section'
    himg = hero.find('img', attrs={'data-media': 'HERO_POSTER'})
    himg['alt'] = 'A packed room at BRUNCH, PLEASE! singing along with hands in the air'
    himg['fetchpriority'] = 'high'
    himg['width'], himg['height'] = IMG['hero-crowd']
    # Real-photo strip (from the live Photo Gallery) between the reviews and the FAQ
    picks = [3, 9, 14, 21, 6, 27, 18, 33]
    tiles = ''.join('<a href="%s" class="bpx-st">%s</a>' % (u('/photo-gallery/'), pic('gallery-%02d-sm' % i, 'BRUNCH, PLEASE! guests singing and dancing')) for i in picks)
    strip = BeautifulSoup(f'''<section class="bpx-strip" aria-label="Photos"><div class="bpx-stw"><p class="eyebrow">Proof it happens</p>
<h2 class="d">Ten AM. <em>Hands up.</em></h2></div><div class="bpx-stg">{tiles}</div>
<div class="bpx-stw"><a class="pill pink" href="{u('/photo-gallery/')}">See the photo gallery</a></div></section>''', 'html.parser')
    root.find('section', id='bpzh-faq').insert_before(strip)
    faq = root.find('section', id='bpzh-faq')
    body = str(soup)
    body = body.replace('Sundays, Nov 29 – Dec 20 · 3 PM &amp; 5 PM · $25 per person · under 2 free', 'Sundays through Dec 20 · 3 PM &amp; 5 PM · New date: Mon, Dec 21 · 4 PM &amp; 6 PM · $25 per person · under 2 free')
    body = body.replace('slightly tipsy adults scream-singing.', 'slightly tipsy adults belting out every word.')
    page('/', 'BRUNCH, PLEASE! | Sing-along brunch in Marion, Ohio',
         'Mimosas, avocado toast and a full-room throwback singalong from Beyoncé to Blink-182. ' + PROOF + '. Grab your crew and book a table in Marion, Ohio!',
         body, extra_head=f'<link rel="preload" as="image" href="{u("/assets/img/hero-crowd.webp")}" type="image/webp" fetchpriority="high">\n',
         body_cls='home', extra_ld=[ORG_LD] + [event_ld(e) for e in EVENTS[:6]])


def build_tickets():
    blk = localize(block('blk_tickets.html'))
    tips = f'''<section class="bpx-sec bpx-tips"><div class="bpx-w"><p class="bpx-kick">Read me</p><h2>Tips, tricks <em>&amp; definitions</em></h2>
<div class="bpx-cards4">
<div class="bpx-card"><h3>Coming with a large group?</h3><p>Make sure all tickets are purchased under the same name so we can seat you together.</p></div>
<div class="bpx-card"><h3>How’s the Party Room seating?</h3><p>Want to see what the Party Room is? <a href="{u('/building-tour/')}">Take the building tour</a> and look around.</p></div>
<div class="bpx-card"><h3>What does “Waitlist” mean?</h3><p>Waitlist = Sold Out. If additional tickets become available, we’ll email everyone on the waitlist.</p></div>
<div class="bpx-card"><h3>Keep missing tickets?</h3><p><a href="{u('/list/')}">Join our email &amp; text list</a> and be the first to know when new dates drop.</p></div>
</div><p class="bpx-note">Questions about tickets? Check the <a href="{u('/faqs/')}">FAQs</a> or email <a href="mailto:{EMAIL}">{EMAIL}</a>.</p></div></section>'''
    page('/tickets/', 'Brunch Tickets | BRUNCH, PLEASE!',
         'Pick your date and grab tickets for BRUNCH, PLEASE! in Marion, Ohio. Dates sell out weeks ahead.',
         dates_html(EVENTS) + '<div class="bpx-wrap-light">' + blk + '</div>' + tips, extra_ld=[event_ld(e) for e in EVENTS])


def build_menu():
    blk = localize(block('blk_menu.html'))
    band = '<div class="bpx-band">%s</div>' % pic('food-spread', 'Brunch spread at Bucci’s: french toast bake, pancakes, eggs and mimosas', lazy=False, prio=True)
    page('/menu/', 'Brunch Menu | BRUNCH, PLEASE!',
         'The BRUNCH, PLEASE! menu at Bucci’s Italian Scratch Kitchen: brunch plates, pizza, sides, mimosas, cocktails and zero-proof drinks. Food and drinks are ordered at brunch.',
         band + blk, og='food-spread')


def build_list():
    blk = localize(block('blk_list.html'))
    page('/list/', 'Join the List | BRUNCH, PLEASE!',
         'New dates sell out fast. Get an email or text when new BRUNCH, PLEASE! dates and tickets drop.',
         '<div class="bpx-listwrap">' + blk + '</div>')


FAQ = [
    ('Ticket Policy', [
        ('Are tickets refundable?', 'All sales are final. Once you grab your spot, it’s yours. Refunds aren’t available unless we cancel the event on our end.'),
        ('Can’t make it?', 'Your tickets are transferable! Forward your confirmation email to a friend and they can take your place (we don’t check names at the door).'),
        ('Weather watch', 'Brunch, Please! runs rain, snow, or shine. If extreme weather makes it unsafe for us to open, we’ll reschedule and your tickets will automatically roll over to the new date.')]),
    ('Seating', [
        ('Can I sit with my friends?', 'Absofreakinglutely. We do our best to sit all orders purchased under the same name together! If you’re adding friends later, we recommend buying their tickets under the same name as the original order. We’ll try to accommodate if that didn’t happen, but that’s the only guaranteed way to be seated together.'),
        ('Is there assigned seating?', 'Yes… ish. We assign tables, not individual seats. But let’s be real- most people are only at their table while they’re eating.')]),
    ('Event Details', [
        ('What time do doors open?', 'Doors open promptly at 10. The format can change from brunch to brunch, but doors will always open at 10. Typically, guests settle in, order drinks and food, and eat during the first hour. Music is playing the whole time, but the real fun starts once the mimosas kick in.'),
        ('How long does the event last?', 'We wrap up at 2. You’re welcome to arrive late or leave early. Just don’t miss the good stuff.')]),
    ('Food & Drinks', [
        ('Is food included with my ticket?', 'Nope! Your ticket covers admission, entertainment, sunglasses, an inflatable microphone, and 99 new best friends. Food and drink are available for purchase.'),
        ('Are there vegan/vegetarian/gluten-free options?', 'Yes! Here’s a <a href="%s">link to our menu</a>.' % u('/menu/'))]),
    ('What to Expect', [
        ('Is this kid-friendly?', 'You’ll most likely be surrounded by enthusiastic, slightly tipsy adults belting out “My Neck, My Back” and “Back That Azz Up.” We market this as a 21+ event, but we’ve been known to make exceptions — just email us and we’ll make the call.'),
        ('What should I wear?', 'The world is your oyster. Dress comfy, dress cute, dress ready to dance on a chair — your call.'),
        ('Are men allowed?', 'Allowed? Yes. Encouraged? Sure, if they’re the type who can let loose and sing along with everyone else. Some events have zero men, some have a handful who came with their partners. All are welcome as long as they respect this as a safe space for women to let loose.')]),
    ('Changes & Communication', [
        ('What happens if the event sells out?', 'It will. Join the waitlist, hop on our <a href="%s">text list</a>, or follow our socials for cancellations and extra table announcements.' % u('/list/')),
        ('How do I contact you with questions?', 'Send us an <a href="mailto:%s">email</a>.' % EMAIL)]),
    ('Practical Stuff', [
        ('Where do I park?', 'We’ve got plenty of free parking on-site. Feel free to leave your locked vehicles in our lot as needed — we won’t tow you.'),
        ('Is Bucci’s accessible?', 'Yes! We have multiple wheelchair ramps, ADA restrooms, and seating accommodations.')]),
]


def build_faqs():
    groups = ''
    ld = []
    for cat, qs in FAQ:
        items = ''.join('<details class="bpx-q"><summary>%s</summary><div>%s</div></details>' % (q, a) for q, a in qs)
        groups += '<div class="bpx-fg"><h2>%s</h2>%s</div>' % (esc(cat), items)
        ld += [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": re.sub('<[^>]+>', '', a)}} for q, a in qs]
    body = page_hero('Got questions?', 'FAQ', 'Everything you need to know before you sing along at 10 AM.',
                     cta=[('Get tickets', u('/tickets/')), ('Email us', 'mailto:' + EMAIL)]) + \
        f'''<section class="bpx-sec"><div class="bpx-w bpx-faqgrid"><div class="bpx-faqside">{pic('besties-straws', 'Two friends in sunglasses sipping drinks at BRUNCH, PLEASE!', cls='bpx-round')}
<p class="bpx-note">Still wondering? <a href="{u('/contact/')}">Send us a note</a> or email <a href="mailto:{EMAIL}">{EMAIL}</a>.</p></div><div>{groups}</div></div></section>'''
    extra = '<script type="application/ld+json">%s</script>\n' % json.dumps({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": ld})
    page('/faqs/', 'FAQs | BRUNCH, PLEASE!', 'Tickets, seating, timing, food, what to wear, parking and accessibility at BRUNCH, PLEASE! in Marion, Ohio.',
         body, extra_head=extra)


def build_contact():
    soc = ''.join('<a href="%s" target="_blank" rel="noopener">%s</a>' % (h, t) for t, h in SOCIAL)
    body = page_hero('Say hi', 'Contact <em>us.</em>', 'Questions about tickets, groups or anything else? Send us a note and we’ll get back to you.') + f'''
<section class="bpx-sec"><div class="bpx-w bpx-two">
<div class="bpx-info">
<div class="bpx-ib"><h3>Email</h3><p><a href="mailto:{EMAIL}">{EMAIL}</a></p></div>
<div class="bpx-ib"><h3>Phone</h3><p><a href="tel:{PHONE_TEL}">{PHONE}</a></p></div>
<div class="bpx-ib"><h3>Find us</h3><p>320 W. Center St<br>Marion OH 43302</p><p><a href="{MAPS}" target="_blank" rel="noopener">Get directions →</a></p></div>
<div class="bpx-ib"><h3>Follow along</h3><p class="bpx-soc">{soc}</p></div>
<div class="bpx-ib"><h3>First dibs on new dates</h3><p><a href="{u('/list/')}">Join the list →</a></p></div>
</div>
<div class="bpx-panel"><h2>Send us a note</h2>{note_form('ct')}</div>
</div></section>'''
    page('/contact/', 'Contact Us | BRUNCH, PLEASE!',
         'Questions? Email hello@brunchplz.com or call 740-661-0042. Find us at 320 W. Center St., Marion, OH.', body)


def build_sponsor():
    body = page_hero('Partner With Brunch, Please!', 'Where women, mimosas <em>&amp; music collide</em>',
                     'Connect <b>your</b> brand with thousands of high-energy, social-media-savvy brunch fans — and get talked about long after the last chorus.',
                     img='sponsor-crowd', alt='A packed BRUNCH, PLEASE! crowd with hands in the air',
                     cta=[('Let’s talk', '#sponsor-form')]) + f'''
<section class="bpx-sec"><div class="bpx-w bpx-two">
<div class="bpx-copy"><p class="bpx-kick">More than just brunch.</p><h2>It’s a cultural <em>moment.</em></h2>
<p>Hundreds of women (and a few brave men) pack the house every weekend for mimosas, avocado toast, and belting out throwback anthems. We sell out every single week. Months in advance. With guests flying in from out of state just to join the party.</p>
<p>Partner with us and put your brand in the middle of the action. In every photo, every tag, every memory.</p>
<div class="bpx-stats3"><div><b>15,000+</b><span>Guests</span></div><div><b>47</b><span>States</span></div><div><b>5</b><span>Countries</span></div></div>
{pic('gallery-12-sm', 'Guests dancing at BRUNCH, PLEASE!', cls='bpx-round')}</div>
<div class="bpx-panel" id="sponsor-form"><h2>Fill out the form and let’s plan something unforgettable.</h2>{note_form('sp', prefix='[Sponsorship inquiry] ', button='Let’s talk')}</div>
</div></section>'''
    page('/contact-6/', 'Sponsor BRUNCH, PLEASE! – Partner With Us',
         "Put your brand in the middle of the party. We sell out every week with guests flying in from out of state. Let's talk!",
         body, og='sponsor-crowd')


def build_gallery():
    n = len([k for k in IMG if re.fullmatch(r'gallery-\d\d', k)])
    tiles = ''
    for i in range(1, n + 1):
        nm = 'gallery-%02d' % i
        w, h = IMG[nm]
        tiles += ('<a class="bpx-gi" href="{full}.jpg" data-full="{full}.webp" data-w="{w}" data-h="{h}">{p}</a>'
                  .format(full=u('/assets/img/' + nm), w=w, h=h, p=pic(nm + '-sm', 'BRUNCH, PLEASE! photo %d of %d' % (i, n))))
    body = page_hero('Photo gallery', 'BEAR, PLEASE! <em>Vol 1.</em>', 'This is what 10 AM looks like at BRUNCH, PLEASE!',
                     cta=[('Get tickets', u('/tickets/')), ('Submit your own content!', u('/contact/'))]) + \
        f'<section class="bpx-sec"><div class="bpx-w"><div class="bpx-masonry">{tiles}</div></div></section>' + \
        '<div class="bpx-lb" hidden><button class="bpx-lbx" aria-label="Close">✕</button><button class="bpx-lbp" aria-label="Previous">‹</button><img alt=""><button class="bpx-lbn" aria-label="Next">›</button></div>'
    page('/photo-gallery/', 'Photo Gallery | BRUNCH, PLEASE!', 'Photos from BRUNCH, PLEASE! in Marion, Ohio. ' + PROOF + '.',
         body, og='gallery-01')


def build_tour():
    body = page_hero('Building tour', 'See the <em>Party Room.</em>', 'Click the play button to see the view from the party room entrance. Feel free to move around and explore the building!') + f'''
<section class="bpx-sec"><div class="bpx-w"><div class="bpx-embed bpx-mp" data-src="https://my.matterport.com/show/?m=QKws6y2wWAm&amp;ss=32&amp;sr=-2.89,1.2&amp;play=1">
{pic('gallery-05', 'The BRUNCH, PLEASE! party room at Bucci’s')}<button type="button" class="bpx-play"><span>▶</span> Start the 3D tour</button></div>
<p class="bpx-note">Coming with a group? Buy all tickets under the same name so we can seat you together. <a href="{u('/tickets/')}">Get tickets →</a></p></div></section>'''
    page('/building-tour/', 'Building Tour | BRUNCH, PLEASE!', 'Take a 3D tour of the BRUNCH, PLEASE! party room at Bucci’s in Marion, Ohio.', body)


def build_labs():
    body = page_hero('Brunch Labs', 'Brunch <em>Labs.</em>', 'Help us cook up what’s next.') + '''
<section class="bpx-sec"><div class="bpx-w bpx-narrow"><div class="bpx-gform"><iframe src="https://docs.google.com/forms/d/e/1FAIpQLSdCX-iGnRsJC7uvtWJdDRZ6B015duRB3E6cIMr4SohIHG7G4g/viewform?embedded=true" title="Brunch Labs form" loading="lazy">Loading…</iframe></div></div></section>'''
    page('/brunchlabs/', 'Brunch Labs | BRUNCH, PLEASE!', 'Brunch Labs from BRUNCH, PLEASE!', body)


def build_plan():
    shops = [("Lulu's Toy Co.", '196 W Center St., Marion OH 43302',
              'A store packed with imagination—unique toys, creative sets, and gifts for curious minds.',
              [('facebook.com/LuLusToyCo', 'https://www.facebook.com/LuLusToyCo/'), ('instagram.com/lulustoyco', 'https://www.instagram.com/lulustoyco/')]),
             ('Foxglove Hollow', '285 W Center St.',
              'Trendy home décor, candles, ornaments, soft sweatshirts, and curated gifts that make a space feel warm and personal.',
              [('@foxglovehollowhomedecor (Facebook)', 'https://www.facebook.com/foxglovehollowhomedecor'), ('@foxglovehollowhomedecor (Instagram)', 'https://www.instagram.com/foxglovehollowhomedecor/')])]
    cards = ''.join(f'<div class="bpx-card"><p class="bpx-tag">Shop local</p><h3>{n}</h3><p class="bpx-addr">{a}</p><p>{d}</p><p class="bpx-soc">' +
                    ''.join('<a href="%s" target="_blank" rel="noopener">%s</a>' % (h, t) for t, h in L) + '</p></div>'
                    for n, a, d, L in shops)
    body = page_hero('Plan your visit', 'Make a weekend <em>of it.</em>', 'Eat, drink, shop and explore downtown Marion. All walkable, all local, all worth it.',
                     img='marion-aerial', alt='Aerial view of downtown Marion, Ohio') + f'''
<section class="bpx-sec"><div class="bpx-w"><div class="bpx-cards3">
<div class="bpx-card bpx-cimg">{pic('brunch-house', 'The Brunch House living room and kitchen')}<p class="bpx-tag">Stay the night</p><h3>The Brunch House</h3><p>Your girls’-trip HQ, 30 seconds from BRUNCH, PLEASE! Private rooms, big shared spaces and a kitchen for the recovery snacks. Check-in 2 PM.</p><a class="bpx-pill" href="https://www.staybrunch.com" target="_blank" rel="noopener">Book your stay</a></div>
<div class="bpx-card bpx-cimg">{pic('buccis-dining', 'Dinner with friends at Bucci’s Italian Scratch Kitchen')}<p class="bpx-tag">Dinner</p><h3>Bucci’s Italian Scratch Kitchen</h3><p>Marion’s home for scratch-made Italian — freshly made pastas, signature pizzas, and chef-driven specials. 320 W. Center Street, right where you brunch.</p><a class="bpx-pill" href="https://www.buccisitalian.com" target="_blank" rel="noopener">Visit Bucci’s</a></div>
<div class="bpx-card bpx-cimg">{pic('gallery-20-sm', 'BRUNCH, PLEASE! guests singing along')}<p class="bpx-tag">The main event</p><h3>BRUNCH, PLEASE!</h3><p>Doors open promptly at 10. We wrap up at 2. Plenty of free parking on-site.</p><a class="bpx-pill" href="{u('/tickets/')}">Get tickets</a></div>
</div>
<h2 class="bpx-h2">Shop local</h2><div class="bpx-cards2">{cards}</div></div></section>'''
    page('/plan-your-visit/', 'Plan Your Visit | BRUNCH, PLEASE!', 'Eat, drink, shop and explore downtown Marion. All walkable, all local, all worth it.',
         body, og='marion-aerial')


def build_privacy():
    sec = [('General', ['When you opt-in to the service, we will send you a message to confirm your signup.',
                        'By opting into messages, you agree to receive recurring automated marketing and informational text messages from BRUNCH, PLEASE!. Automated messages may be sent using an automatic telephone dialing system to the mobile telephone number you provided when signing up or any other number that you designate.',
                        'Message frequency varies, and additional mobile messages may be sent periodically based on your interaction with BRUNCH, PLEASE!. BRUNCH, PLEASE! reserves the right to alter the frequency of messages sent at any time to increase or decrease the total number of sent messages. BRUNCH, PLEASE! also reserves the right to change the short code or phone number or alphanumeric sender where messages are sent',
                        'Your usual message and data rates may apply. If you have any questions about your text plan or data plan, it is best to contact your mobile provider. Your mobile provider is not liable for delayed or undelivered messages.',
                        'Your consent to receive marketing messages is not a condition of purchase.']),
           ('Carriers', ['Carriers are not liable for delayed or undelivered messages.']),
           ('Cancellation', ['Messages will provide instructions to unsubscribe either by texting STOP or through an included link. After you unsubscribe, we will send you a message to confirm that you have been unsubscribed and no more messages will be sent. If you would like to receive messages from BRUNCH, PLEASE! again, just sign up as you did the first time and BRUNCH, PLEASE! will start sending messages to you again.']),
           ('Info', ['For support regarding our services, email us at <a href="mailto:hello@brunchplz.com">hello@brunchplz.com</a> or, if supported, text "HELP" to our messages at any time and we will respond with instructions on how to unsubscribe. If we include a link in messages we send you from BRUNCH, PLEASE!, you may also access instructions on how to unsubscribe and our company information by following that link.']),
           ('Transfer of Number', ['You agree that before changing your mobile number or transferring your mobile number to another individual, you will either reply "STOP" from the original number, unsubscribe using the link included in our messages (if one is provided), or notify us of your old number at <a href="mailto:hello@brunchplz.com">hello@brunchplz.com</a>. The duty to inform us based on the above events is a condition of using this service to receive messages.']),
           ('Privacy', ['If you have any questions about your data or our privacy practices, please visit our <a href="http://eepurl.com/jpinYg" target="_blank" rel="noopener">http://eepurl.com/jpinYg</a>.']),
           ('Messaging Terms Changes', ['We reserve the right to change or terminate our messaging program at any time. We also reserve the right to update these Messaging Terms at any time. Such changes will be effective immediately upon posting. If you do not agree to a change to these Messaging Terms, you should cancel your enrollment with our messaging program. Your continued enrollment following such changes shall constitute your acceptance of such changes.'])]
    txt = ''.join('<h2>%s</h2>%s' % (h, ''.join('<p>%s</p>' % p for p in ps)) for h, ps in sec)
    body = page_hero('Privacy Policy', 'Messaging Terms <em>&amp; Conditions</em>') + f'''
<section class="bpx-sec"><div class="bpx-w bpx-narrow bpx-prose"><p><b>BRUNCH, PLEASE!</b><br>135 S Main St Marion OH US 43302-3701<br><a href="mailto:hello@brunchplz.com">hello@brunchplz.com</a><br><a href="http://eepurl.com/jpinYg" target="_blank" rel="noopener">http://eepurl.com/jpinYg</a></p>
<p><b>Messaging Terms &amp; Conditions</b><br>BRUNCH, PLEASE! | 135 S Main St Marion OH US 43302-3701</p>{txt}</div></section>'''
    page('/privacy-policy/', 'Privacy Policy | BRUNCH, PLEASE!', 'BRUNCH, PLEASE! messaging terms, conditions and privacy information.', body)


def build_shop():
    body = page_hero('Merch · pick up at brunch', 'Dress the <em>part.</em>',
                     "Bundles, tees, light-up wands and gift cards. Order now and it's waiting for you at brunch.",
                     cta=[('Shop merch', '#store'), ('Get tickets', u('/tickets/'))]) + f'''
<section class="bpx-sec" id="store"><div class="bpx-w">
<div class="bpx-merch" id="bpx-merch" data-feed="{MERCH_FEED}" data-store="{STORE}"><p class="bpx-loading">Loading merch…</p></div>
<p class="bpx-note">Checkout by Ticket Tailor. Picked up at your brunch, not shipped. <button type="button" class="bpx-linkbtn" data-open-store>Open the full merch store →</button></p>
</div></section>
<div class="bpx-ov" id="bpx-ov" hidden><button class="bpx-ovx" aria-label="Close">✕</button><div class="bpx-ovb"><iframe title="Merch checkout" allow="payment"></iframe></div></div>'''
    page('/shop/', 'Merch | BRUNCH, PLEASE!', 'BRUNCH, PLEASE! merch: bundles, tees, light-up wands and gift cards. Order online, pick up at brunch.', body)


def build_404():
    known = {'/home': '/', '/home-test': '/', '/cart': '/shop/', '/sponsor': '/contact-6/', '/gallery': '/photo-gallery/', '/faq': '/faqs/'}
    js = json.dumps({u(k): u(v) for k, v in known.items()})
    body = page_hero('404', 'Wrong <em>table.</em>', 'That page moved or never existed. The party’s still this way.',
                     cta=[('Get tickets', u('/tickets/')), ('Home', u('/'))])
    body += f'<script>(function(){{var m={js},p=location.pathname.replace(/\\/+$/,"").toLowerCase();if(m[p])location.replace(m[p]);else if(p.indexOf("{BASE}/shop/p/")===0)location.replace("{u("/shop/")}")}})()</script>'
    out = head('Page not found | BRUNCH, PLEASE!', 'Page not found.', '/404.html') + '<body>\n' + header('') + '<main id="main">' + body + '</main>' + footer() + '</body></html>\n'
    out = out.replace('<link rel="canonical" href="%s/404.html">' % SITE_URL, '<meta name="robots" content="noindex">' if LIVE_MODE else '')
    open(os.path.join(OUT, '404.html'), 'w').write(out)


def write_static():
    shutil.copytree(os.path.join(HERE, 'assets', 'img'), os.path.join(OUT, 'assets', 'img'))
    shutil.copy(os.path.join(HERE, 'assets', 'site.css'), os.path.join(OUT, 'assets', 'site.css'))
    shutil.copy(os.path.join(HERE, 'assets', 'site.js'), os.path.join(OUT, 'assets', 'site.js'))
    open(os.path.join(OUT, '.nojekyll'), 'w').write('')
    if LIVE_MODE:
        open(os.path.join(OUT, 'CNAME'), 'w').write(DOMAIN + '\n')
        urls = ''.join('<url><loc>%s%s</loc></url>' % (SITE_URL, p) for p in PAGES if p != '/brunchlabs/')
        open(os.path.join(OUT, 'sitemap.xml'), 'w').write(
            '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">%s</urlset>\n' % urls)
        pass
    open(os.path.join(OUT, 'robots.txt'), 'w').write(robots_txt())
    open(os.path.join(OUT, 'llms.txt'), 'w').write(llms_txt(EVENTS))


PAGES, REDIRECTS = [], []
CSSV = str(int(os.path.getmtime(os.path.join(HERE, 'assets', 'site.css'))) % 100000)

if __name__ == '__main__':
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)
    EVENTS = upcoming_events()
    build_home(); build_tickets(); build_menu(); build_list(); build_faqs(); build_contact(); build_sponsor()
    build_gallery(); build_tour(); build_labs(); build_plan(); build_privacy(); build_shop(); build_404()
    # every other live Squarespace slug -> its new home
    redirect('/home/', '/'); redirect('/home-test/', '/'); redirect('/cart/', '/shop/'); redirect('/sponsor/', '/contact-6/')
    for p in json.load(open(os.path.join(SRC, 'products.json'))):
        redirect('/shop/p/%s/' % p['slug'], '/shop/')
    write_static()
    json.dump({'live_mode': LIVE_MODE, 'pages': PAGES, 'redirects': REDIRECTS}, open(os.path.join(HERE, 'source', 'routes.json'), 'w'), indent=1)
    print('LIVE_MODE=%s  pages=%d  redirects=%d  -> %s' % (LIVE_MODE, len(PAGES), len(REDIRECTS), OUT))
