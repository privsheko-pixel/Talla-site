"""Click every visible button on every public page and collect JS errors. Start the dev server first (node source/dev.mjs 8790).  python3 source/tests/smoke.py [phone|desk]"""
import sys
from playwright.sync_api import sync_playwright
B = 'http://127.0.0.1:8790'
mode = sys.argv[1] if len(sys.argv) > 1 else 'phone'
VP = {'phone': dict(viewport={'width': 390, 'height': 844}, device_scale_factor=1, is_mobile=True, has_touch=True),
      'desk': dict(viewport={'width': 1366, 'height': 860})}[mode]
PAGES = ['/', '/sa', '/kw', '/om', '/ae', '/qa', '/create', '/dashboard', '/sites', '/partners', '/privacy', '/terms', '/refund', '/i', '/i?demo=glass&occ=henna', '/i?demo=balloons&occ=bday&lang=en', '/i?demo=nuba&occ=bday', '/i?demo=bisht&occ=grad', '/i?demo=hon&occ=sebou&lang=en', '/i?demo=camp&occ=bday', '/i?demo=deco&occ=grad', '/i?demo=ghaf&occ=sebou&lang=en', '/i?demo=ghorbal&occ=sebou', '/i?demo=ula&occ=grad', '/i?demo=reef&occ=bday&lang=en', '/i?demo=bakhoor&occ=henna', '/i?demo=kites&occ=grad&lang=en', '/i?demo=hewar&occ=sebou', '/i?demo=balcony&occ=engage', '/i?demo=astrolabe&occ=grad&lang=en', '/i?demo=cotton&occ=sebou', '/i?demo=roshan&occ=katb', '/i?demo=sabbora&occ=grad&lang=en', '/i?demo=tulle&occ=sebou', '/i?demo=cinema&occ=grad', '/i?demo=mandoos&occ=katb&lang=en', '/i?demo=tatreez&occ=sebou', '/i?demo=shamadan&occ=henna', '/i?demo=shera&occ=sebou&lang=en', '/i?demo=sahel&occ=grad', '/i?demo=murtaasha&occ=katb', '/i?demo=cartouche&occ=grad&lang=en', '/i?demo=nakheel&occ=engage', '/i?demo=jawab&occ=katb', '/i?demo=farda&occ=grad&lang=en', '/i?demo=bashnin&occ=sebou', '/i?demo=sidr&occ=bday', '/i?demo=malbas&occ=katb&lang=en', '/i?demo=najdmod&occ=grad', '/i?demo=khabar&occ=engage', '/i?demo=baytoud&occ=henna&lang=en', '/i?demo=tannoura&occ=henna', '/i?demo=thuraya&occ=wedding', '/i?demo=salsal&occ=sebou&lang=en', '/i?demo=sarawat&occ=wedding', '/i?demo=snowglobe&occ=gather', '/i?demo=liquidgold&occ=grad&lang=en', '/i?demo=jalwa&occ=henna', '/i?demo=desertrose&occ=engage', '/i?demo=sadaf&occ=wedding&lang=en', '/i?demo=flamingo&occ=katb', '/i?demo=alexrain&occ=engage', '/i?demo=rutab&occ=grad&lang=en', '/i?demo=arousa&occ=henna', '/i?demo=tawwash&occ=wedding', '/i?demo=mamluk&occ=katb', '/i?demo=sanbuk&occ=grad&lang=en', '/i?demo=hekaya&occ=sebou', '/i?demo=nuqush&occ=gather&lang=en', '/i?demo=khayal&occ=engage', '/i?demo=fusayfisa&occ=wedding', '/i?demo=arfaj&occ=sebou&lang=en', '/i?demo=fayy&occ=gather', '/i?demo=kairam&occ=gather', '/i?demo=qazayez&occ=henna', '/i?demo=mahd&occ=sebou&lang=en', '/i?demo=tawq&occ=wedding', '/i?demo=anwar&occ=grad&lang=en', '/i?demo=quill&occ=henna', '/i?demo=ebru&occ=wedding', '/i?demo=disco&occ=bday&lang=en', '/i?demo=kadi&occ=katb', '/i?demo=saif&occ=engage', '/i?demo=oud&occ=wedding&lang=en', '/i?demo=badges&occ=grad', '/i?demo=nol&occ=sebou', '/i?demo=duff&occ=henna', '/i?demo=dhikra&occ=grad&lang=en', '/i?demo=siwa&occ=wedding', '/i?demo=raml&occ=henna&lang=en', '/i?demo=bahr&occ=bday', '/i?demo=ghiya&occ=engage', '/i?demo=sharar&occ=wedding&lang=en', '/i?demo=hadaya&occ=katb', '/i?demo=velvet&occ=wedding&v=gulf','/i?vote=sidr.malbas.najdmod&occ=bday&n1=ملك&from=سارة', '/i?vote=sidr.najdmod&occ=bday&lang=en', '/admin', '/partner', '/mysite', '/door', '/add/abcd1234#abcdef.ABCDEFGHJKLMNPQRSTUV', '/nope']
errs = []
with sync_playwright() as p:
    br = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    ctx = br.new_context(**VP, locale='ar-EG')
    ctx.on('page', lambda pg: None)
    for path in PAGES:
        pg = ctx.new_page()
        pg.on('pageerror', lambda e, path=path: errs.append(f'{path}: pageerror {e}'))
        pg.on('console', lambda m, path=path: errs.append(f'{path}: console {m.text}') if m.type == 'error' and 'TUNNEL' not in m.text and '404' not in m.text and 'Failed to load resource' not in m.text else None)
        pg.goto(B + path, wait_until='domcontentloaded'); pg.wait_for_timeout(1800)
        n = 0
        btns = pg.locator('button:visible')
        count = min(btns.count(), 60)
        for i in range(count):
            try:
                b = pg.locator('button:visible').nth(i)
                txt = (b.inner_text(timeout=500) or b.get_attribute('aria-label') or '').strip()[:30]
                if any(k in txt for k in ['امسح', 'اخرج', 'ولّعوها']):
                    continue
                b.click(timeout=1500, no_wait_after=True)
                pg.wait_for_timeout(120)
                n += 1
                if pg.url.split('#')[0] != (B + path).split('#')[0]:
                    pg.goto(B + path, wait_until='domcontentloaded'); pg.wait_for_timeout(800)
                # close overlays
                for sel in ['.cr-close', '.modal .btn--ghost']:
                    if pg.locator(sel + ':visible').count():
                        try: pg.locator(sel + ':visible').first.click(timeout=800)
                        except Exception: pass
                pg.keyboard.press('Escape')
            except Exception:
                pass
        print(f'[{mode}] {path}: clicked {n}/{count}', flush=True)
        pg.close()
    br.close()
print('\n'.join(errs) or 'NO JS ERRORS')
