#!/usr/bin/env python3
"""Playwright QA: console errors, broken images, horizontal overflow, live feed render; desktop 1440 + mobile 390 screenshots."""
import json, sys, os
from playwright.sync_api import sync_playwright
BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:18431/brunchplz'
OUTDIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'verify')
routes = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'source', 'routes.json')))
pages = routes['pages']
shots = set(sys.argv[2].split(',')) if len(sys.argv) > 2 else None
report = []
IGN = ('analytics.tiktok', 'facebook', 'googletagmanager')
with sync_playwright() as p:
    b = p.chromium.launch()
    for vw, vh, tag, mobile in [(1440, 900, 'desktop', False), (390, 844, 'mobile', True)]:
        ctx = b.new_context(viewport={'width': vw, 'height': vh}, device_scale_factor=1, is_mobile=mobile, has_touch=mobile)
        for path in pages:
            pg = ctx.new_page()
            errs, fails = [], []
            pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
            pg.on('pageerror', lambda e: errs.append('pageerror: %s' % e))
            pg.on('requestfailed', lambda r: fails.append('%s %s' % (r.url[:120], r.failure)) if not any(i in r.url for i in IGN) else None)
            resp = pg.goto(BASE + path, wait_until='networkidle', timeout=60000)
            # scroll through so lazy images load
            pg.evaluate("""async()=>{for(let y=0;y<document.body.scrollHeight;y+=600){window.scrollTo(0,y);await new Promise(r=>setTimeout(r,120))}window.scrollTo(0,0)}""")
            try:
                pg.wait_for_function("[...document.images].every(i=>i.complete)", timeout=15000)
            except Exception:
                pass
            pg.wait_for_timeout(800)
            info = pg.evaluate("""()=>{
              const imgs=[...document.images].filter(i=>i.offsetParent!==null||i.closest('picture'));
              const broken=imgs.filter(i=>i.complete&&i.naturalWidth===0&&i.getAttribute('src')).map(i=>i.currentSrc||i.src);
              const de=document.documentElement;
              const over=[...document.querySelectorAll('body *')].filter(e=>{const r=e.getBoundingClientRect();return r.width>0&&r.right>de.clientWidth+1&&getComputedStyle(e).position!=='fixed'}).slice(0,5).map(e=>e.tagName+'.'+(e.className&&e.className.baseVal===undefined?e.className:'')+' '+Math.round(e.getBoundingClientRect().right));
              return {broken, scrollW:de.scrollWidth, clientW:de.clientWidth, bodyScrollW:document.body.scrollWidth, over,
                cards:document.querySelectorAll('#bpzh-g .card,#bpz-g .card').length,
                merch:document.querySelectorAll('#bpzh-m > *, #bpx-merch .bpx-mi').length,
                sq:[...document.querySelectorAll('[src*="squarespace"],[srcset*="squarespace"]')].length,
                robots:(document.querySelector('meta[name=robots]')||{}).content||'', title:document.title}
            }""")
            rec = dict(path=path, view=tag, status=resp.status if resp else None, console_errors=errs, failed=fails, **info)
            report.append(rec)
            print(tag, path, rec['status'], 'errs=%d fails=%d broken=%d overflowX=%s cards=%d merch=%d' % (len(errs), len(fails), len(info['broken']), info['scrollW'] > info['clientW'], info['cards'], info['merch']))
            for e in errs + fails + info['broken']: print('    !', e[:200])
            if info['over'] and info['scrollW'] > info['clientW']: print('    over:', info['over'])
            if shots is None or path in shots:
                name = 'home' if path == '/' else path.strip('/').replace('/', '_')
                pg.screenshot(path=os.path.join(OUTDIR, '%s_%s.jpg' % (name, 'desktop-1440' if tag == 'desktop' else 'mobile-390')), full_page=True, type='jpeg', quality=62)
            pg.close()
        ctx.close()
    b.close()
json.dump(report, open(os.path.join(OUTDIR, 'qa_report.json'), 'w'), indent=1)
