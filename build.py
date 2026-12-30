#!/usr/bin/env python3
"""Static GitHub Pages build for brunchplz.com (BRUNCH, PLEASE!).

    python3 build.py          -> writes prod/

LAUNCH SWITCH: flip LIVE_MODE to True on DNS cutover day. That one line:
  * writes prod/CNAME = www.brunchplz.com and serves from the domain root (BASE = '')
  * removes <meta name="robots" content="noindex, nofollow">
  * writes sitemap.xml + robots.txt (Allow + Sitemap)
  * turns on GA4 / TikTok / Meta pixels and the worker-first events feed
"""
LIVE_MODE = True   # <- the 1-line switch. Keep False until Alex green-lights DNS.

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
PROOF = '15,000+ women from 47 states and 5 countries'
PROOF_W = '15,000+ women from 47 states and 5 countries'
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
SERVER_APP = 'https://docs.google.com/forms/d/e/1FAIpQLSfAZBYDfH1DzDKrWJf08VRrAEhDm4nnf5qsv9QLPmyrjzGbzw/viewform'
SERVER_ATTRS = 'href="%s" target="_blank" rel="noopener noreferrer"' % SERVER_APP
JOIN_TEAM = f'<a {SERVER_ATTRS}>Join the Team</a>'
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
- [Things to do while in town]({PROD_URL}/things-to-do/): Marion, Ohio weekend guide
- [Our story]({PROD_URL}/#our-story)
- [Join the list]({PROD_URL}/list/)

## Sister brands (same team, Marion, Ohio)
- [Bucci’s Italian Scratch Kitchen](https://www.buccisitalian.com/): scratch-made Italian restaurant, home of BRUNCH, PLEASE!
- [The Brunch House](https://www.staybrunch.com/): rooms a 30-second walk from brunch; book direct at https://book.staybrunch.com/
- [Passenger & Rail Co.](https://www.passengerandrail.com/): music, spirits and games in the 1928 trolley station
- [SANTA, PLEASE!](https://www.santaplz.com/): the annual kids’ Christmas mission at Passenger & Rail Co. The 2026 season has wrapped; watch santaplz.com for 2027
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
    for slug in ['tickets', 'menu', 'shop', 'faqs', 'list', 'privacy-policy', 'privacy', 'terms', 'contact', 'contact-6']:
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
                 [('Home', '/')] + NAV + [('Photos', '/photo-gallery/'), ('Plan your visit', '/plan-your-visit/'), ('Things to do', '/things-to-do/'),
                                          ('Join the list', '/list/')])
    links += JOIN_TEAM
    dl += JOIN_TEAM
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


def hiring_card():
    return f"""<aside class="bpx-hire" id="bpx-hire" aria-labelledby="bpx-hire-title" hidden>
<p class="bpx-hire-eye">NOW HIRING</p>
<button class="bpx-hire-close" type="button" aria-label="Dismiss hiring notice"><svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg></button>
<h2 class="bpx-hire-title" id="bpx-hire-title">Brunch Servers</h2>
<p class="bpx-hire-text">Join the BRUNCH, PLEASE! team at Bucci's.</p>
<a class="bpx-hire-cta" {SERVER_ATTRS}>Apply Now<span class="bpx-hire-sr"> (opens in a new tab)</span></a>
</aside>
"""


def footer():
    soc = ''.join('<a href="%s" target="_blank" rel="noopener">%s</a>' % (h, t) for t, h in SOCIAL)
    fam = ''.join('<a href="%s" target="_blank" rel="noopener">%s</a>' % (h, t) for t, h in FAMILY)
    exp = ''.join('<a href="%s">%s</a>' % (u(p), t) for t, p in
                  [('Tickets', '/tickets/'), ('Menu', '/menu/'), ('Merch', '/shop/'), ('FAQs', '/faqs/'),
                   ('Photos', '/photo-gallery/'), ('Plan your visit', '/plan-your-visit/'), ('Things to do', '/things-to-do/'),
                   ('Join the list', '/list/'), ('Sponsor', '/contact-6/'),
                   ('Contact', '/contact/')]) + JOIN_TEAM
    chat = localize(block('chat_widget.html')).replace('__PRIVACY__', u('/privacy/'))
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
<div class="bpx-fbot"><span>© {YEAR} BRUNCH, PLEASE! · Marion, Ohio</span><nav class="bpx-legal" aria-label="Legal"><a href="{u('/privacy/')}">Privacy Policy</a><a href="{u('/terms/')}">Terms of Service</a></nav></div>
</footer>
<script>window.BPZ_CHAT_ENDPOINT="https://brunchplz-chat.brunchplz.workers.dev";window.BPZ_NOTE_ACTION="https://submit.jotform.com/submit/{NOTE_FORM}";</script>
{chat}
<script src="{u('/assets/site.js')}?v={CSSV}" defer></script>
'''


SC = '<' + '/script>'


def accessible(out):
    out = out.replace('<main id="main">', '<main id="main" tabindex="-1">')
    out = out.replace('</body>', '<link rel="stylesheet" href="%s?v=%s">' % (u('/assets/a11y.css'), CSSV) + '</body>')
    return re.sub(r'(<iframe\b[^>]*?) title=""', r'\1 title="Form submission"', out)


def page(path, title, desc, body, og='pink-banner', extra_head='', body_cls='', extra_ld=()):
    extra_head += ''.join('<script type="application/ld+json">' + json.dumps(x, ensure_ascii=False) + SC + '\n' for x in extra_ld)
    out = head(title, desc, path, og, extra_head) + '<body class="%s">\n' % body_cls + header(path) + \
        '<main id="main">\n' + body + '\n</main>\n' + footer() + (hiring_card() if path == '/' else '') + '</body>\n</html>\n'
    out = accessible(out)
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
<p class="bpx-disclosure" id="{fid}-disclosure">We get your message through Jotform and use your details to reply. <a href="{u('/privacy/')}">Privacy Policy</a></p>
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
    # Dec 24, 2026: swap the holiday family block (SANTA Dec dates, Christmas Bar) for other events + venues
    fam = root.find(id='fam-bp')
    fam_sec = fam if fam.name == 'section' else fam.find_parent('section')
    fam_sec.replace_with(BeautifulSoup(home_events_venues(), 'html.parser'))
    # story after the photo strip
    root.find('section', class_='bpx-strip').insert_after(BeautifulSoup(home_story(), 'html.parser'))
    wk = root.find('section', class_='wk')
    if wk is not None:
        wk.append(BeautifulSoup('<div class="bpx-wklink"><a class="pill pink" href="%s">Things to do while in town →</a></div>' % u('/things-to-do/'), 'html.parser'))
    body = str(soup)
    body = body.replace('Sundays, Nov 29 – Dec 20 · 3 PM &amp; 5 PM · $25 per person · under 2 free', 'Sundays through Dec 20 · 3 PM &amp; 5 PM · New date: Mon, Dec 21 · 4 PM &amp; 6 PM · $25 per person · under 2 free')
    hs = BeautifulSoup(body, 'html.parser')
    hf = hs.select_one('#bpzh-contact form')
    hf.append(BeautifulSoup('<p class="bpx-disclosure" id="home-disclosure">We get your message through Jotform and use your details to reply. <a href="%s">Privacy Policy</a></p>' % u('/privacy/'), 'html.parser'))
    stat = hs.select_one('#bpzh .stats i')
    if stat is not None and stat.get_text(strip=True) == 'Guests':
        stat.string = 'Women'
    body = str(hs)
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
<div class="bpx-card"><h3>How’s the Party Room seating?</h3><p>Want to see what the Party Room is? <a href="{u('/photo-gallery/')}">See our photos</a> to get a feel for brunch.</p></div>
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
    ls = BeautifulSoup(blk, 'html.parser')
    pp = ls.select_one('#bpzl .pp')
    pp.clear()
    pp['class'] = ['pp', 'bpx-disclosure']
    pp['id'] = 'list-disclosure'
    pp.append(BeautifulSoup('Your signup goes through Jotform. We’ll only use it for the email or text updates you choose about new dates and tickets. Unsubscribe anytime. <a href="%s">Privacy Policy</a>' % u('/privacy/'), 'html.parser'))
    pp.extract()
    ls.select_one('#bpzl form button').insert_after(pp)
    blk = str(ls)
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
<div class="bpx-stats3"><div><b>15,000+</b><span>Women</span></div><div><b>47</b><span>States</span></div><div><b>5</b><span>Countries</span></div></div>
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


def build_labs():
    body = page_hero('Brunch Labs', 'Brunch <em>Labs.</em>', 'Help us cook up what’s next.') + '''
<section class="bpx-sec"><div class="bpx-w bpx-narrow"><div class="bpx-gform"><iframe src="https://docs.google.com/forms/d/e/1FAIpQLSdCX-iGnRsJC7uvtWJdDRZ6B015duRB3E6cIMr4SohIHG7G4g/viewform?embedded=true" title="Brunch Labs form" loading="lazy">Loading…</iframe></div><p class="bpx-disclosure bpx-labs-disclosure">This form is provided by Google. We use your answers to help plan what’s next for BRUNCH, PLEASE! <a href='__PRIVACY__'>Privacy Policy</a></p></div></section>'''
    body = body.replace('__PRIVACY__', u('/privacy/'))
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
<h2 class="bpx-h2">Shop local</h2><div class="bpx-cards2">{cards}</div>
<p class="bpx-note bpx-morelink">Want more ideas for the weekend? See our guide to <a href="{u('/things-to-do/')}">things to do while in town →</a></p></div></section>'''
    page('/plan-your-visit/', 'Plan Your Visit | BRUNCH, PLEASE!', 'Eat, drink, shop and explore downtown Marion. All walkable, all local, all worth it.',
         body, og='marion-aerial')



# ---------------------------------------------------------------- Dec 24, 2026 preview updates (Alex's 5 changes)
# SANTA, PLEASE! 2026 is over: no dated promo. Other events, venues, story, and a Marion guide.
UTM = '?utm_source=brunchplz&amp;utm_medium=website&amp;utm_campaign=family_crosspromo'


def ext_link(href, text, cls):
    return '<a class="%s" href="%s" target="_blank" rel="noopener">%s</a>' % (cls, href, text)


def home_events_venues():
    """Replaces the old holiday 'family' block (SANTA Dec dates + Christmas Bar) on the homepage."""
    events = [
        ('Evening · singalong nightclub', 'BEAR, PLEASE!', 'gallery-11',
         'Guests dancing under purple lights at a BRUNCH, PLEASE! event',
         'BRUNCH, PLEASE!, after dark. BEAR, PLEASE! turns the night into a singalong nightclub: a DJ and host, big beats, and nonstop dancing with the same crowd that fills brunch. Pizza from Bucci’s is included with your ticket, plus a photo booth and party favors. Sing loud, dance hard, and still be home by 10.',
         'Evenings, 6–10 PM · took a break for the rest of 2026 · more in 2027',
         '<a class="fam-btn" href="%s">Hear about 2027 dates</a>' % u('/list/')),
        ('Live show · Marion Palace Theatre', 'BIGGER, PLEASE!', 'gallery-32',
         'A packed room of BRUNCH, PLEASE! guests singing with arms raised',
         'The same joy as brunch, just bigger. BIGGER, PLEASE! is an immersive, audience-powered singalong show where the theater becomes the show, with throwback songs, surprise audience participation and a few emotional plot twists. You might end up on stage. You might leave with a new best friend. The first one filled the Marion Palace Theatre on Oct. 17, 2026.',
         'Marion Palace Theatre · 276 W. Center St., next door to Bucci’s',
         '<a class="fam-btn" href="%s">Hear about the next one</a>' % u('/list/')),
        ('Holidays · kids’ Christmas mission', 'SANTA, PLEASE!', 'santa-please-cover',
         'Santa in red sunglasses with the SANTA, PLEASE! logo',
         'Our annual holiday event for families. Kids come in PJs for a 90-minute mission to save Christmas at Passenger &amp; Rail Co., with cocoa, a cookie, a sleigh bell and a photo with Santa. That’s a wrap on 2026. Thanks to every family who came to save Christmas with us.',
         'Back next holiday season · see santaplz.com for 2027 news',
         ext_link('https://www.santaplz.com/' + UTM, 'Visit santaplz.com', 'fam-btn')),
    ]
    ev = ''.join(
        '<article class="fam-card"><div class="fam-ph">%s</div><div class="fam-bd"><p class="fam-kicker">%s</p><h3>%s</h3>'
        '<p class="fam-blurb">%s</p><p class="fam-meta">%s</p>%s</div></article>'
        % (pic(img, alt), kick, name, blurb, meta, btn)
        for kick, name, img, alt, blurb, meta, btn in events)
    venues = [
        ('Bucci’s Italian Scratch Kitchen', 'buccis-dining', 'Guests dining together at Bucci’s Italian Scratch Kitchen',
         'Scratch-made Italian and the home of BRUNCH, PLEASE! Come back for dinner: fresh pasta, signature pizzas and chef-driven specials. 320 W. Center St.',
         'https://www.buccisitalian.com/' + UTM),
        ('Passenger &amp; Rail Co.', 'venue-passenger-rail', 'The outdoor patio at Passenger &amp; Rail Co. beside the PASSENGER &amp; RAIL CO. sign',
         'Music, spirits and games inside a 1928 trolley station, right behind Bucci’s. Home of SANTA, PLEASE!, our annual kids’ Christmas mission.',
         'https://www.passengerandrail.com/'),
        ('The Brickyard on Main', 'venue-brickyard', 'A bride and groom dancing under string lights in the brick courtyard at The Brickyard on Main',
         'A sophisticated urban-style wedding and event venue downtown, mixing modern and historic spaces. 135 S. Main St.',
         'https://brickyardonmain.com/'),
        ('Urban501', 'venue-urban501', 'Urban501 set for an event with round tables, black chairs and arched windows',
         'A luxury venue upstairs in the Bucci’s building for weddings and special events, with a full bar and lounge, ceremony and cocktail spaces, a courtyard and two suites.',
         'https://urban501.com/'),
        ('The Brunch House', 'brunch-house', 'The Brunch House open-plan living room, kitchen and get-ready space',
         'Your girls’-trip HQ, a 30-second walk from brunch. Private rooms, big shared spaces and a kitchen for the recovery snacks.',
         'https://www.staybrunch.com/'),
    ]
    vn = ''.join(
        '<article class="bpx-card bpx-cimg bpx-venue"><a class="bpx-vimg" href="%s" target="_blank" rel="noopener" tabindex="-1" aria-hidden="true">%s</a>'
        '<h3>%s</h3><p>%s</p><a class="bpx-vlink" href="%s" target="_blank" rel="noopener">Visit %s <span aria-hidden="true">→</span></a></article>'
        % (href, pic(img, alt), name, blurb, href, name.replace('&amp;', '&'))
        for name, img, alt, blurb, href in venues)
    return f'''<section class="bpx-sec bpx-events" id="other-events" aria-labelledby="ev-h"><div class="bpx-w" id="fam-bp">
<p class="fam-here">You’re here for BRUNCH, PLEASE!</p>
<p class="bpx-kick">More from the same crew</p>
<h2 id="ev-h">The other <em>events</em></h2>
<p class="bpx-lede">Brunch isn’t the only party we throw. Same music, same safe-space energy, different time of day.</p>
<div class="fam-grid">{ev}</div>
</div></section>
<section class="bpx-sec bpx-venues" id="venues" aria-labelledby="vn-h"><div class="bpx-w">
<p class="bpx-kick">Marion, Ohio</p>
<h2 id="vn-h">Our <em>venues</em></h2>
<p class="bpx-lede">We run a handful of spots around downtown Marion. Here’s the family.</p>
<div class="bpx-vgrid">{vn}</div>
</div></section>'''


def home_story():
    return f'''<section class="bpx-sec bpx-story" id="our-story" aria-labelledby="st-h"><div class="bpx-w bpx-storyg">
<div class="bpx-storyph">{pic('gallery-24', 'Two friends in pink sunglasses and a tiara smiling at BRUNCH, PLEASE!')}</div>
<div class="bpx-storytx">
<p class="bpx-kick">Our story</p>
<h2 id="st-h">How BRUNCH, PLEASE! <em>started</em></h2>
<p>When Bucci’s first started serving brunch, it was slow. Alex has been a DJ for about 20 years, so in the summer of 2025 he tried something different: brunch, plus music that gets a room moving.</p>
<p>It was packed. Completely packed. And everybody said the same thing: “Holy crap, this was just so much fun.”</p>
<p>Then came the reason it matters. Guys on Facebook started talking trash about the women for having a good time. Alex made a video about it, and the comments filled up with bear emojis. That’s how he learned about “choose the bear,” and why a place where women can let loose and feel safe is so rare.</p>
<blockquote class="bpx-quote"><p>“Women want a place to have fun and to feel safe, and if you create it, they will support it.”</p><footer>Alex, on TikTok</footer></blockquote>
<p>That’s why BRUNCH, PLEASE! exists: a safe space where women can sing at the top of their lungs, drink too many mimosas and let their guard down with zero judgment. Since then, {PROOF_W} have made the trip to Marion.</p>
<p class="bpx-note">As Alex put it to <a href="https://www.ashlandsource.com/2026/07/27/bite-club-marions-brunch-please-experience-brings-people-together-through-food-music-and-joy/" target="_blank" rel="noopener">Bite Club</a>: “It’s not about the food, it’s not about the music. Those are just a vessel for the real product, which is collective joy.”</p>
</div></div></section>'''


def build_things():
    def card(tag, name, addr, body, links, meta=''):
        lk = ''.join('<a href="%s"%s>%s</a>' % (h, '' if h.startswith(BASE + '/') or h.startswith('#') else ' target="_blank" rel="noopener"', t)
                     for t, h in links)
        return ('<article class="bpx-card bpx-ttd"><p class="bpx-tag">%s</p><h3>%s</h3>%s<p class="bpx-addr">%s</p><p>%s</p>'
                '%s</article>' % (tag, name, '', addr, body, ('<p class="bpx-soc">%s</p>' % lk) if lk else ''))
    ours = [
        ('Dinner', 'Bucci’s Italian Scratch Kitchen', '320 W. Center St.',
         'Scratch-made Italian, right where you brunch. Tue–Thu 11:30–9 · Fri 11:30–10 · Sat 4–10 · Closed Sun–Mon.',
         [('Visit Bucci’s', 'https://www.buccisitalian.com/')]),
        ('Drinks &amp; games', 'Passenger &amp; Rail Co.', '320 W. Center St., back of the Bucci’s building',
         'Music, spirits and games inside a 1928 trolley station. Use the back door under the PASSENGER &amp; RAIL Co. sign.',
         [('Visit Passenger &amp; Rail', 'https://www.passengerandrail.com/')]),
        ('Stay the night', 'The Brunch House', 'Across from Bucci’s',
         'Your girls’-trip HQ, a 30-second walk from brunch. Private rooms, big shared spaces and a kitchen for the recovery snacks.',
         [('Book your stay', 'https://www.staybrunch.com/')]),
        ('Weddings &amp; events', 'The Brickyard on Main', '135 S. Main St.',
         'Our urban-style wedding and event venue, mixing modern and historic spaces.',
         [('Visit The Brickyard', 'https://brickyardonmain.com/')]),
        ('Weddings &amp; events', 'Urban501', '320 W. Center St., upstairs in the Bucci’s building',
         'Our luxury venue for weddings and special events, with a full bar and lounge, a courtyard and two suites.',
         [('Visit Urban501', 'https://urban501.com/')]),
    ]
    see = [
        ('History', 'Harding Presidential Sites', '380 Mount Vernon Ave.',
         'The restored home of Warren G. Harding, the 29th president, plus the Harding Presidential Library &amp; Museum. December through February it’s open Thu–Sat 9–5 and Sun 12–5. Closed Christmas Eve, Christmas and New Year’s Day, and closed Jan. 1–14 for cleaning and exhibit resets.',
         [('Hours &amp; tickets', 'https://hardingpresidentialsites.org/hours-and-admissions/')]),
        ('Shows &amp; movies', 'Marion Palace Theatre', '276 W. Center St., next door to Bucci’s',
         'A historic Spanish Revival theater with live theater, concerts, family shows and movies. Home of our BIGGER, PLEASE! show.',
         [('See what’s on', 'https://www.marionpalace.org/')]),
        ('Railroad history', 'Marion Union Station', '532 W. Center St.',
         'A beautifully preserved 1902 station, now a railroad museum and a top train-watching spot: about 60 freight trains pass through each day. Inside viewing is Wednesday 9:30–4:30 and Saturday 10–4.',
         [('Details', 'https://www.visitmarionohio.com/attractions/marion-union-station-3/')]),
        ('Quirky museum', 'Wyandot Popcorn Museum', 'Inside Heritage Hall, 169 E. Church St.',
         'Billed as the world’s only popcorn museum, under a circus tent, with restored popcorn wagons and peanut roasters. Heads up: it’s closed December through April while exhibits reset, then open Wednesday–Sunday, May to October.',
         [('Details', 'https://www.marionhistory.com/explore/wyandot-popcorn-museum/')]),
        ('Get outside', 'Marion Tallgrass Trail', 'Trailhead: 2093 Holland Rd. W.',
         'A paved rail trail on the old Erie-Lackawanna line. In the first mile you can spot trumpeter swans, bald eagles and a beaver lodge along a 53-acre lake.',
         [('Trail info', 'https://marioncountyparks.info/tallgrass.html')]),
        ('Walk downtown', 'The Bronze Plaque Project', 'Downtown Marion',
         'Look for the bronze plaques on downtown buildings. Thanks to this project, 109 downtown buildings were added to the National Register of Historic Places in 2022.',
         [('Details', 'https://www.visitmarionohio.com/attractions/the-bronze-plaque-project/')]),
    ]
    shop = [
        ('Coffee', 'Sip Easy', '122 S. Main St.',
         'A boutique coffee shop with art deco flair, espresso, cold brew, matcha and bakery treats. Saturday 8–3. Closed Sunday &amp; Monday.',
         [('Sip Easy', 'https://www.sipeasycoffee.com/')]),
        ('Shop local', 'Foxglove Hollow Home Decor', '285 W. Center St.',
         'Home décor, candles, seasonal decor and curated gifts. Open Sunday 1–4.',
         [('Foxglove Hollow', 'https://foxglove-hollow.com/')]),
        ('Shop local', 'LuLu’s Toy Co.', '196 W. Center St.',
         'A specialty toy store with nearly 1,500 toys, books, games and puzzles. Closed Sunday &amp; Monday; Saturday 10–4.',
         [('LuLu’s Toy Co.', 'https://lulustoyco.com/')]),
    ]
    body = page_hero('Marion, Ohio', 'Things to do <em>while in town</em>',
                     'Making a weekend out of brunch? Here’s our honest guide to downtown Marion: where to wander, what to see, and where to eat, drink and stay.',
                     img='marion-aerial', alt='Aerial view of downtown Marion, Ohio') + f'''
<nav class="bpx-jump" aria-label="On this page"><div class="bpx-w"><a href="#weekend">Your brunch weekend</a><a href="#ours">Our spots</a><a href="#see">See &amp; do</a><a href="#shop">Coffee &amp; shopping</a></div></nav>
<section class="bpx-sec" id="weekend" aria-labelledby="we-h"><div class="bpx-w bpx-two">
<div><p class="bpx-kick">Start here</p><h2 id="we-h">Your brunch <em>weekend</em></h2>
<p>Doors open at 10 and we wrap up at 2, every Saturday and Sunday. There’s plenty of free parking on-site at Bucci’s, 320 W. Center St.</p>
<p>Most of downtown is walkable from here, so you can grab a coffee, poke around the shops and still make it to your table.</p>
<p>Need the nuts and bolts, like where to stay and where to shop? See <a href="{u('/plan-your-visit/')}">Plan your visit</a>.</p>
<div class="bpx-ctas"><a class="bpx-pill" href="{u('/tickets/')}">Get tickets</a><a class="bpx-pill bpx-ghost bpx-ghost-ink" href="{u('/plan-your-visit/')}">Plan your visit</a></div></div>
<div class="bpx-storyph">{pic('gallery-19', 'Friends singing together at BRUNCH, PLEASE!')}</div>
</div></section>
<section class="bpx-sec bpx-tint" id="ours" aria-labelledby="ou-h"><div class="bpx-w">
<p class="bpx-kick">From our family</p><h2 id="ou-h">Our spots <em>downtown</em></h2>
<div class="bpx-cards3">{''.join(card(*x) for x in ours)}</div></div></section>
<section class="bpx-sec" id="see" aria-labelledby="se-h"><div class="bpx-w">
<p class="bpx-kick">Out and about</p><h2 id="se-h">See <em>&amp; do</em></h2>
<div class="bpx-cards3">{''.join(card(*x) for x in see)}</div>
<p class="bpx-note">Hours change with the seasons and holidays, so check each spot’s site before you head out. More ideas: <a href="https://www.visitmarionohio.com/" target="_blank" rel="noopener">Marion Area Convention &amp; Visitors Bureau</a>.</p></div></section>
<section class="bpx-sec bpx-tint" id="shop" aria-labelledby="sh-h"><div class="bpx-w">
<p class="bpx-kick">Sip &amp; stroll</p><h2 id="sh-h">Coffee <em>&amp; shopping</em></h2>
<div class="bpx-cards3">{''.join(card(*x) for x in shop)}</div></div></section>'''
    page('/things-to-do/', 'Things to Do While in Town | Marion, Ohio Guide | BRUNCH, PLEASE!',
         'A weekend guide to Marion, Ohio for out-of-town BRUNCH, PLEASE! guests: Harding Presidential Sites, Marion Palace Theatre, Marion Union Station, downtown coffee and shops, and our own spots.',
         body, og='marion-aerial', body_cls='bpx-ttd-page')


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
<p>Read our full <a href="{u('/privacy/')}">Privacy Policy</a> and <a href="{u('/terms/')}">Terms of Service</a>.</p>
<p><b>Messaging Terms &amp; Conditions</b><br>BRUNCH, PLEASE! | 135 S Main St Marion OH US 43302-3701</p>{txt}</div></section>'''
    page('/privacy-policy/', 'Privacy Policy | BRUNCH, PLEASE!', 'BRUNCH, PLEASE! messaging terms, conditions and privacy information.', body)


def legal_link(name, url):
    return '<a href="%s" target="_blank" rel="noopener">%s</a>' % (url, name)


def build_full_privacy():
    L = legal_link
    body = page_hero('The fine print', 'Privacy <em>Policy</em>') + f'''
<section class="bpx-sec"><div class="bpx-w bpx-narrow bpx-prose">
<p>Last updated December 29, 2026</p>
<p>This policy explains what information BRUNCH, PLEASE! (“we,” “us”) collects through brunchplz.com, how we use it, and the choices you have. BRUNCH, PLEASE! happens at Bucci’s Italian Scratch Kitchen, {ADDRESS}.</p>

<h2>Hosting and basic website data</h2>
<p>Our website is hosted on GitHub Pages. Like most hosts, GitHub may keep standard server logs, such as your IP address, browser type and the pages you request, to run and secure the site. We also load fonts from Google Fonts, and your browser loads event and merch information from GitHub Pages, a Cloudflare service we use, and Ticket Tailor image servers. Those services receive standard request information, such as your IP address and browser type.</p>

<h2>Analytics and advertising</h2>
<p>We use Google Analytics 4 to understand how people use this website, such as which pages they visit. We also use the TikTok Pixel and Meta Pixel to measure our advertising and help show or measure ads on TikTok, Facebook and Instagram. These services load when you open a page and may use cookies and similar technology to collect information such as your IP address, device and browser details, and the pages you view.</p>
<p>You can block or delete cookies in your browser settings. You can also use the {L('Google Analytics opt-out add-on', 'https://tools.google.com/dlpage/gaoptout')} and review the privacy information from {L('Google', 'https://policies.google.com/privacy')}, {L('TikTok', 'https://www.tiktok.com/legal/page/us/privacy-policy/en')} and {L('Meta', 'https://www.facebook.com/privacy/policy/')}.</p>

<h2>Information saved in your browser</h2>
<p>Your browser remembers if you dismiss our hiring notice, using local storage. During your browser session, session storage keeps your chat conversation and whether you’ve opened or sent a note through the chat.</p>

<h2>Contact and sponsorship forms</h2>
<p>When you send us a note or a sponsorship inquiry, your name, email address, optional phone number and message go to us through Jotform. We use that information to respond to you. You can also email or call us directly. See {L('Jotform’s privacy policy', 'https://www.jotform.com/privacy/')}.</p>

<h2>Email and text list</h2>
<p>If you join our list, your first name, email address and, if you provide it, mobile phone number are collected through Jotform. We send email updates, text messages, or both, depending on what you choose, about new dates and ticket drops. You can unsubscribe from emails using the unsubscribe link, or reply STOP to a text message. Signing up is optional and isn’t required to buy tickets. Our <a href="{u('/privacy-policy/')}">text messaging terms</a> have more details.</p>

<h2>Tickets, waitlists and merch</h2>
<p>Ticket Tailor sells our tickets and merch, including gift cards, and handles waitlists. Ticket and merch checkout may open in an overlay on our site or on Ticket Tailor’s own site. Ticket Tailor collects the information needed to complete your purchase, such as your contact and payment details, and may use its own cookies. See {L('Ticket Tailor’s privacy policy', 'https://www.tickettailor.com/privacy')}.</p>

<h2>Google Forms</h2>
<p>Our “Join the Team” links open a Google Form for server applications. Google receives what you submit, and we use it to consider your application. Our Brunch Labs page also embeds a Google Form for sharing ideas about what’s next. Google may receive information and set cookies when that embedded form loads. See {L('Google’s privacy policy', 'https://policies.google.com/privacy')}.</p>

<h2>Website chat</h2>
<p>Our chat is an automated helper that runs on Cloudflare. Your questions and recent chat history are sent to our chat service, and some questions are processed by OpenAI to generate an answer. We may keep a private log of questions and answers for up to 90 days to improve the chat. We filter email addresses and phone numbers out of that log, but please don’t type sensitive information into the chat. If you send us a note from the chat, your contact details go directly to Jotform, not to the chat service.</p>

<h2>Links to other sites</h2>
<p>Our site links to sister businesses and other websites, including social media, Google Maps and local businesses in our visitor guides. Those sites have their own privacy practices.</p>

<h2>How we use and share information</h2>
<p>We use the information above to run this website, respond to you, process ticket and merch orders, handle job applications, send the updates you asked for, and understand and measure our website and advertising. We share information with the service providers named here, with Google, TikTok and Meta through the analytics and advertising tools described above, and when the law requires it.</p>

<h2>Your choices</h2>
<p>You can unsubscribe from emails or text STOP at any time. To ask what information we hold about you, or to ask us to correct or delete it, email <a href="mailto:{EMAIL}">{EMAIL}</a> or call <a href="tel:{PHONE_TEL}">{PHONE}</a>. You can also ask us for help if you need an accessible version of this website.</p>

<h2>Children</h2>
<p>This website is not directed to children under 13, and we do not knowingly collect personal information from them online.</p>

<h2>Changes to this policy</h2>
<p>We may update this policy from time to time. The date at the top shows when it was last updated.</p>

<h2>Contact us</h2>
<p>BRUNCH, PLEASE!<br>{ADDRESS}<br><a href="tel:{PHONE_TEL}">{PHONE}</a> · <a href="mailto:{EMAIL}">{EMAIL}</a></p>
<p>See also our <a href="{u('/terms/')}">Terms of Service</a>.</p>
</div></section>'''
    page('/privacy/', 'Privacy Policy | BRUNCH, PLEASE!', 'How BRUNCH, PLEASE! collects, uses and handles information through brunchplz.com.', body)


def build_terms():
    page_body = page_hero('The fine print', 'Terms of <em>Service</em>') + f'''
<section class="bpx-sec"><div class="bpx-w bpx-narrow bpx-prose">
<p>Last updated December 29, 2026</p>
<p>These terms apply to your use of brunchplz.com, the website of BRUNCH, PLEASE!, at Bucci’s Italian Scratch Kitchen, {ADDRESS}. By using the site, you agree to these terms.</p>

<h2>Tickets and refunds</h2>
<p>Tickets are sold through Ticket Tailor. All ticket sales are final, and refunds aren’t available unless we cancel the event on our end. Tickets are transferable: forward your confirmation email to a friend and they can take your place. We assign tables, so buy your group’s tickets under the same name to sit together.</p>
<p>Your ticket covers admission and entertainment. Food and drinks are purchased separately at brunch. We run rain or shine; if extreme weather makes it unsafe to open, we’ll reschedule and your tickets will roll over to the new date.</p>

<h2>Merch and gift cards</h2>
<p>Merch, including gift cards, is sold through Ticket Tailor and picked up at brunch. Ticket Tailor’s own terms and any terms shown at checkout also apply.</p>

<h2>At brunch</h2>
<p>We market BRUNCH, PLEASE! as a 21+ event. Email us ahead of time if you’re asking about an exception. Please respect other guests and our team, and help keep brunch a safe space for women to have fun.</p>

<h2>Email, texts and forms</h2>
<p>Joining our email or text list is optional. You can unsubscribe at any time; see our <a href="{u('/privacy-policy/')}">text messaging terms</a>. Our <a href="{u('/privacy/')}">Privacy Policy</a> explains how we handle information. Our website chat is automated and can’t see your orders, so email us about your order or anything you’re unsure of.</p>

<h2>Information on this site</h2>
<p>We work to keep dates, prices, menus and event details accurate, but they can change. Please check with us about allergens or dietary needs. Our visitor guides include local businesses we like; their hours and details are their own.</p>

<h2>Our content</h2>
<p>The text, photos, logos and design on this site belong to BRUNCH, PLEASE! or are used with permission. Please don’t copy or reuse them for commercial purposes without our permission.</p>

<h2>Links to other websites</h2>
<p>We link to other websites, including our service providers, sister businesses and local businesses. We’re not responsible for the content or practices of those sites.</p>

<h2>Using the site</h2>
<p>Please use the site lawfully and don’t interfere with how it works or try to access parts of it that aren’t meant for the public.</p>

<h2>Disclaimer</h2>
<p>The site is provided “as is.” To the extent the law allows, BRUNCH, PLEASE! isn’t liable for losses that come from using the site or relying on information on it.</p>

<h2>Changes to these terms</h2>
<p>We may update these terms from time to time. The date at the top shows when they were last updated.</p>

<h2>Contact us</h2>
<p>BRUNCH, PLEASE!<br>{ADDRESS}<br><a href="tel:{PHONE_TEL}">{PHONE}</a> · <a href="mailto:{EMAIL}">{EMAIL}</a></p>
</div></section>'''
    page('/terms/', 'Terms of Service | BRUNCH, PLEASE!', 'Terms for using the BRUNCH, PLEASE! website and buying tickets and merch.', page_body)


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
    known = {'/building-tour': '/photo-gallery/', '/home': '/', '/home-test': '/', '/cart': '/shop/', '/sponsor': '/contact-6/', '/gallery': '/photo-gallery/', '/faq': '/faqs/'}
    js = json.dumps({u(k): u(v) for k, v in known.items()})
    body = page_hero('404', 'Wrong <em>table.</em>', 'That page moved or never existed. The party’s still this way.',
                     cta=[('Get tickets', u('/tickets/')), ('Home', u('/'))])
    body += f'<script>(function(){{var m={js},p=location.pathname.replace(/\\/+$/,"").toLowerCase();if(m[p])location.replace(m[p]);else if(p.indexOf("{BASE}/shop/p/")===0)location.replace("{u("/shop/")}")}})()</script>'
    out = head('Page not found | BRUNCH, PLEASE!', 'Page not found.', '/404.html') + '<body>\n' + header('') + '<main id="main">' + body + '</main>' + footer() + '</body></html>\n'
    out = accessible(out)
    out = out.replace('<link rel="canonical" href="%s/404.html">' % SITE_URL, '<meta name="robots" content="noindex">' if LIVE_MODE else '')
    open(os.path.join(OUT, '404.html'), 'w').write(out)


def write_static():
    shutil.copytree(os.path.join(HERE, 'assets', 'img'), os.path.join(OUT, 'assets', 'img'))
    shutil.copy(os.path.join(HERE, 'assets', 'site.css'), os.path.join(OUT, 'assets', 'site.css'))
    shutil.copy(os.path.join(HERE, 'assets', 'a11y.css'), os.path.join(OUT, 'assets', 'a11y.css'))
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
CSSV = str(int(max(os.path.getmtime(os.path.join(HERE, 'assets', n)) for n in ('site.css','site.js','a11y.css'))) % 100000)

if __name__ == '__main__':
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)
    EVENTS = upcoming_events()
    build_home(); build_tickets(); build_menu(); build_list(); build_faqs(); build_contact(); build_sponsor()
    build_gallery(); redirect('/building-tour/', '/photo-gallery/'); build_labs(); build_plan(); build_things(); build_privacy(); build_full_privacy(); build_terms(); build_shop(); build_404()
    # every other live Squarespace slug -> its new home
    redirect('/home/', '/'); redirect('/home-test/', '/'); redirect('/cart/', '/shop/'); redirect('/sponsor/', '/contact-6/')
    for p in json.load(open(os.path.join(SRC, 'products.json'))):
        redirect('/shop/p/%s/' % p['slug'], '/shop/')
    write_static()
    json.dump({'live_mode': LIVE_MODE, 'pages': PAGES, 'redirects': REDIRECTS}, open(os.path.join(HERE, 'source', 'routes.json'), 'w'), indent=1)
    print('LIVE_MODE=%s  pages=%d  redirects=%d  -> %s' % (LIVE_MODE, len(PAGES), len(REDIRECTS), OUT))
