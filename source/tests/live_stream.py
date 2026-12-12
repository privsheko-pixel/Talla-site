"""Live stream link for guests who can't come, end to end on the local server (node source/dev.mjs 8790).
Checks: the server keeps only plain web links and keeps liveAt on guests; the guest page shows "watch us live" before the
event, "live now" from half an hour before the start, and the recording afterwards only for YouTube and Facebook; a guest who
declines is pointed at the stream; the demo shows the card without leaving the page; English invitations are in English;
the dashboard sends the link on WhatsApp (Gulf wording for Gulf designs) and marks who got it; the create page fixes a
link typed without https:// and flags a broken one.
python3 source/tests/live_stream.py [screenshot_dir]"""
import json
import sys
import urllib.request
from datetime import datetime, timedelta
from urllib.parse import unquote
from zoneinfo import ZoneInfo
from playwright.sync_api import sync_playwright

B = 'http://127.0.0.1:8790'
PNG = 'data:image/png;base64,' + 'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=='
OUT = sys.argv[1] if len(sys.argv) > 1 else ''
TZ = 'Africa/Cairo'
YT = 'https://www.youtube.com/live/abc123'
fails = []


def check(ok, what):
    print(('ok   ' if ok else 'FAIL ') + what, flush=True)
    if not ok:
        fails.append(what)


def redis(*cmd):
    r = urllib.request.urlopen(urllib.request.Request(B + '/__redis', json.dumps(list(cmd)).encode(), {'Content-Type': 'application/json'}))
    return json.loads(r.read())['result']


def api(a, body=None, q=''):
    req = urllib.request.Request(f'{B}/api/t?a={a}{q}', json.dumps(body).encode() if body is not None else None, {'Content-Type': 'application/json'}, method='POST' if body is not None else 'GET')
    try:
        r = urllib.request.urlopen(req)
        return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b'{}')


def when(minutes):
    t = datetime.now(ZoneInfo(TZ)) + timedelta(minutes=minutes)
    return t.strftime('%Y-%m-%d'), t.strftime('%H:%M')


def make(stream, minutes, guests=None, extra=None):
    day, tm = when(minutes)
    inv = {'occ': 'wedding', 'n1': 'سلمى', 'n2': 'آدم', 'design': 'velvet', 'opener': 'seal', 'date': day, 'time': tm, 'venue': 'قاعة النيل', 'address': 'المعادي', 'album': True, 'lang': 'ar', 'stream': stream}
    inv.update(extra or {})
    st, r = api('submit', {'inv': inv, 'pay': {'method': 'instapay', 'payer': 'test', 'amount': 100, 'cur': 'EGP'}, 'proof': PNG})
    sid, key = r['id'], r['key']
    raw = json.loads(redis('GET', 't:inv:' + sid))
    raw['st'] = 'live'
    redis('SET', 't:inv:' + sid, json.dumps(raw))
    if guests:
        api('save', {'id': sid, 'key': key, 'guests': guests})
    return sid, key


def stored(sid):
    return json.loads(redis('GET', 't:inv:' + sid))['data'].get('stream')


# ---- the server keeps plain web links only
bad, _ = make('javascript:alert(1)', 60 * 24 * 5)
check(stored(bad) == '', 'server drops a javascript: link')
bad2, _ = make('https://x.com/"><script>', 60 * 24 * 5)
check(stored(bad2) == '', 'server drops a link with markup in it')
GUESTS = [{'id': 'g1', 'name': 'خالتو منى', 'phone': '01012345678', 'status': 'yes', 'count': 2},
          {'id': 'g2', 'name': 'عمرو', 'phone': '01112345678', 'status': 'no', 'liveAt': 1764000000000},
          {'id': 'g3', 'name': 'دينا', 'phone': '01212345678', 'status': 'no'},
          {'id': 'g4', 'name': 'كريم', 'phone': '', 'status': 'maybe'}]
soon, soon_key = make(YT, 60 * 24 * 5, GUESTS)
check(stored(soon) == YT, 'server keeps a YouTube link')
st, h = api('host', q=f'&id={soon}&key={soon_key}')
kept = {g['id']: g.get('liveAt', 0) for g in (h.get('guests') or [])}
check(kept.get('g2') == 1764000000000 and kept.get('g1') == 0, 'server keeps liveAt per guest')
now_sid, _ = make(YT, -10)
after_yt, _ = make('https://fb.watch/abc', -60 * 30)
after_zoom, _ = make('https://zoom.us/j/123456', -60 * 30)
en_sid, _ = make(YT, 60 * 24 * 5, None, {'lang': 'en', 'n1': 'Salma', 'n2': 'Adam', 'venue': 'Nile Hall'})
gulf_sid, gulf_key = make(YT, 60 * 24 * 5, GUESTS, {'design': 'nakheel', 'occ': 'engage'})

with sync_playwright() as p:
    br = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    ctx = br.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ar-EG', timezone_id=TZ)
    errs = []
    wa_urls = []
    ctx.route('https://wa.me/**', lambda route: (wa_urls.append(route.request.url), route.fulfill(status=200, body='wa')))
    ctx.route('https://maps.google.com/**', lambda route: route.fulfill(status=200, body=''))
    ctx.route('https://www.youtube.com/**', lambda route: route.fulfill(status=200, body='yt'))
    pg = ctx.new_page()
    pg.on('pageerror', lambda e: errs.append(str(e)))

    def guest_page(sid, q='', lang=''):
        pg.goto(f'{B}/i/{sid}{q}#pass', wait_until='domcontentloaded')
        pg.wait_for_timeout(1500)
        card = pg.locator('#live')
        return card, (card.inner_text() if card.count() else '')

    # ---- before the event
    card, txt = guest_page(soon)
    check(card.count() == 1, 'guest page shows the stream card before the event')
    check('مش هتقدر تيجي؟' in txt and 'تابعونا بث مباشر' in txt and 'البث هيبدأ' in txt, 'before: "can\'t make it? watch us live" with the start time')
    a = pg.locator('#live a.ig-btn')
    check(a.count() == 1 and a.get_attribute('href') == YT and a.get_attribute('target') == '_blank', 'button opens the stream link in a new tab')
    check('اتفرّج على يوتيوب' in txt, 'button names the platform')
    check('ig-btn--ghost' in (a.get_attribute('class') or ''), 'before the event the button is quiet')
    if OUT:
        card.scroll_into_view_if_needed()
        pg.wait_for_timeout(300)
        card.screenshot(path=f'{OUT}/live-soon.png')

    # a guest who declines is pointed at the stream
    pg.goto(f'{B}/i/{soon}?g=g3#pass', wait_until='domcontentloaded')
    pg.wait_for_timeout(1500)
    pg.locator('.ig-opt', has_text='مش هقدر').click()
    pg.locator('#rsvp button[type=submit]').click()
    pg.wait_for_timeout(800)
    go = pg.locator('.ig-live__go')
    check(go.count() == 1 and 'تقدر تتابعنا بث مباشر' in go.inner_text(), 'after declining, the guest gets a button to the stream')
    if OUT:
        pg.locator('.ig-thanks').screenshot(path=f'{OUT}/live-declined.png')

    # ---- during the event
    card, txt = guest_page(now_sid)
    check('مباشر دلوقتي' in txt and 'البث شغال دلوقتي' in txt, 'during: "live now"')
    check('is-on' in (card.get_attribute('class') or ''), 'during: the card is highlighted')
    check('ig-btn--ghost' not in (pg.locator('#live a.ig-btn').get_attribute('class') or ''), 'during: the button is the main one')
    if OUT:
        card.scroll_into_view_if_needed()
        pg.wait_for_timeout(300)
        card.screenshot(path=f'{OUT}/live-now.png')

    # ---- after the event
    card, txt = guest_page(after_yt)
    check('تسجيل البث' in txt and 'اتفرّج على التسجيل' in txt, 'after (Facebook): the recording')
    card, txt = guest_page(after_zoom)
    check(card.count() == 0, 'after (Zoom): no card, there is nothing to watch')

    # ---- English invitation
    card, txt = guest_page(en_sid)
    check("Can't make it?" in txt and 'Watch on YouTube' in txt and 'The stream starts' in txt, 'English invitation is in English')

    # ---- the demo shows the card and stays on the page
    pg.goto(f'{B}/i?demo=velvet&occ=wedding#pass', wait_until='domcontentloaded')
    pg.wait_for_timeout(1500)
    pg.locator('#live a.ig-btn').click()
    pg.wait_for_timeout(300)
    check('/i?demo=velvet' in pg.url and 'لينك البث بيشتغل في الدعوة الحقيقية.' in pg.locator('#live').inner_text(), 'demo: the button explains instead of leaving')

    # ---- dashboard: send the link to guests who declined
    pg.goto(f'{B}/dashboard#k={soon}.{soon_key}', wait_until='domcontentloaded')
    pg.wait_for_timeout(2200)
    panel = pg.locator('.db-live')
    check(panel.count() == 1, 'overview offers to send the stream link')
    ptxt = panel.inner_text() if panel.count() else ''
    check('اللي اعتذروا (٢)' in ptxt and 'اعتذروا ويمكن (٣)' in ptxt, 'audience counts: 2 declined, 3 with maybe')
    check('اتبعت البث لـ١ من ٢' in ptxt, 'progress counts the guest who already got it')
    check(YT in ptxt and 'يوتيوب' in ptxt, 'panel shows the link and the platform')
    panel.locator('button', has_text='نص رسالة البث').click()
    pv = panel.locator('pre').inner_text()
    check('لو مش هتقدر تحضر' in pv and YT in pv and 'عمرو' in pv, 'message preview: Egyptian wording, the link and the name')
    check('يوم ' in pv and 'الساعة' in pv, 'message says when the stream starts')
    if OUT:
        panel.screenshot(path=f'{OUT}/live-dashboard.png')
    panel.locator('button', has_text='ابعت لينك البث').click()
    pg.wait_for_timeout(400)
    q = pg.locator('.modal, [role=dialog]').last
    check('دينا' in q.inner_text(), 'queue starts with the guest who has not got it yet')
    q.locator('button', has_text='ابعت لينك البث').click()
    pg.wait_for_timeout(800)
    sent = [unquote(u) for u in wa_urls if '201212345678' in u]
    check(len(sent) == 1 and YT in sent[0], 'WhatsApp opens with the stream link for that guest')
    pg.keyboard.press('Escape')
    pg.wait_for_timeout(2500)
    st, h = api('host', q=f'&id={soon}&key={soon_key}')
    kept = {g['id']: g.get('liveAt', 0) for g in (h.get('guests') or [])}
    check(kept.get('g3', 0) > 0, 'the guest is marked as sent on the server')
    # per-guest button in the guest list
    pg.locator('button', has_text='الضيوف').first.click()
    pg.wait_for_timeout(600)
    row = pg.locator('tr', has_text='عمرو')
    check(row.locator('button', has_text='ابعتله البث').count() == 1 and 'اتبعتله البث ✓' in row.inner_text(), 'guest list: declined guest has a stream button and the sent mark')

    # ---- Gulf wording for a Gulf design
    pg.goto(f'{B}/dashboard#k={gulf_sid}.{gulf_key}', wait_until='domcontentloaded')
    pg.wait_for_timeout(2200)
    gp = pg.locator('.db-live')
    gp.locator('button', has_text='نص رسالة البث').click()
    pv = gp.locator('pre').inner_text()
    check(pv.startswith('هلا') and 'إذا ما تقدر تحضر' in pv, 'Gulf design: Gulf wording')

    # ---- create page: the field fixes a bare link and flags a broken one
    pg.goto(f'{B}/create?occ=wedding&design=velvet&n1=سلمى&n2=آدم', wait_until='domcontentloaded')
    pg.wait_for_timeout(1200)
    pg.locator('.cr-steps button').nth(3).click()
    pg.wait_for_timeout(600)
    f = pg.locator('.cr-stream input')
    check(f.count() == 1, 'create: details step has the live stream field')
    f.fill('youtube.com/live/xyz')
    f.blur()
    pg.wait_for_timeout(200)
    check(f.input_value() == 'https://youtube.com/live/xyz', 'create: a link typed without https:// is fixed')
    check('بث على يوتيوب' in pg.locator('.cr-stream').inner_text(), 'create: names the platform')
    f.fill('my stream')
    f.blur()
    pg.wait_for_timeout(200)
    check(pg.locator('.cr-stream__err').count() == 1, 'create: a broken link is flagged')
    if OUT:
        f.fill('https://www.youtube.com/live/abc123')
        f.blur()
        pg.wait_for_timeout(200)
        pg.locator('.cr-stream').screenshot(path=f'{OUT}/live-create.png')

    check(not errs, 'no JS errors' + (': ' + '; '.join(errs[:3]) if errs else ''))
    br.close()

print('\n' + ('ALL OK' if not fails else f'{len(fails)} FAILED'))
sys.exit(1 if fails else 0)
