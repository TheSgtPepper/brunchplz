#!/usr/bin/env python3
"""One-time: download + optimize every real photo from the live Squarespace site into assets/img/
(WebP + JPG/PNG fallback) so the static site has zero dependency on images.squarespace-cdn.com."""
import json, os, subprocess, shutil, hashlib
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
RAW = '/tmp/bp/raw'
OUT = os.path.join(HERE, 'assets', 'img')
os.makedirs(OUT, exist_ok=True)
groups = json.load(open(os.path.join(HERE, 'source', 'groups.json')))
NAMED = {
    'ede49fe9be': ('logo', 400, 'png'),
    'e5960a1c7a': ('hero-crowd', 1600, 'jpg'),
    '447b165d28': ('santa-please-cover', 1200, 'jpg'),
    '5e905e8bf3': ('christmas-bar-rendering', 1200, 'jpg'),
    'e042d49207': ('buccis-dining', 1200, 'jpg'),
    '16e3d00e79': ('brunch-house', 1200, 'jpg'),
    '1394bc211a': ('logo-614now', 300, 'png'),
    '912c4165a7': ('logo-heritage-ohio', 512, 'png'),
    '6147a6c30b': ('besties-straws', 1200, 'jpg'),
    '83d2f999c5': ('sponsor-crowd', 1600, 'jpg'),
    'bcf5408170': ('marion-aerial', 1600, 'jpg'),
    '7b69faa50c': ('food-spread', 1600, 'jpg'),
    '2175a64c7d': ('pink-banner', 1600, 'jpg'),
    '4b3d1be936': ('pink-card', 1200, 'jpg'),
}
for i, h in enumerate(groups['photo-gallery']):
    NAMED[h] = ('gallery-%02d' % (i + 1), 1600, 'jpg')

def save(im, name, maxw, fmt):
    im = im.convert('RGBA') if fmt == 'png' else im.convert('RGB')
    if im.width > maxw:
        im = im.resize((maxw, round(im.height * maxw / im.width)), Image.LANCZOS)
    base = os.path.join(OUT, name)
    if fmt == 'png':
        im.save(base + '.png', optimize=True)
    else:
        im.save(base + '.jpg', quality=80, optimize=True, progressive=True)
    im.save(base + '.webp', quality=78, method=6)
    return im.size

sizes = {}
for h, (name, maxw, fmt) in NAMED.items():
    im = Image.open(os.path.join(RAW, h))
    sizes[name] = save(im, name, maxw, fmt)
    if name.startswith('gallery-'):  # thumbnails for the grid
        sizes[name + '-sm'] = save(Image.open(os.path.join(RAW, h)), name + '-sm', 720, 'jpg')
# SVG press logos straight from the brunchplz-events repo (already GitHub-hosted, copied locally)
for n in ['abc', 'fox', 'co-100']:
    subprocess.run(['curl', '-sL', '-o', os.path.join(OUT, 'logo-%s.svg' % n),
                    'https://thesgtpepper.github.io/brunchplz-events/assets/logos/%s.svg' % n], check=True)
# favicon
fav = Image.open('/tmp/bp/favicon.raw').convert('RGBA')
fav.resize((32, 32), Image.LANCZOS).save(os.path.join(OUT, 'favicon-32.png'))
fav.resize((180, 180), Image.LANCZOS).save(os.path.join(OUT, 'apple-touch-icon.png'))
# legacy Squarespace store products: archive the main image of each
prods = json.load(open(os.path.join(HERE, 'source', 'products.json')))
os.makedirs(os.path.join(OUT, 'legacy-shop'), exist_ok=True)
for p in prods:
    if not p['imgs']:
        continue
    tmp = '/tmp/bp/prod_' + hashlib.md5(p['imgs'][0].encode()).hexdigest()[:8]
    subprocess.run(['curl', '-sL', '-A', 'Mozilla/5.0', '-o', tmp, p['imgs'][0] + '?format=1000w'], check=True)
    short = p['slug'][:48].rstrip('-')
    p['local'] = 'legacy-shop/' + short
    sizes[p['local']] = save(Image.open(tmp), 'legacy-shop/' + short, 800, 'jpg')
json.dump(prods, open(os.path.join(HERE, 'source', 'products.json'), 'w'), indent=1)
json.dump(sizes, open(os.path.join(HERE, 'source', 'image_sizes.json'), 'w'), indent=1)
print(len(sizes), 'images written')
