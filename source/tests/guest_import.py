"""Guests from the phone: the Android contact picker, a contacts file (.vcf) and another invitation on the same device.
Start the dev server first (node source/dev.mjs 8790).  python3 source/tests/guest_import.py"""
import json
import os
import sys
import tempfile
from playwright.sync_api import sync_playwright

B = 'http://127.0.0.1:8790'
KEY = 'talla.invites.v1'

OTHER = {'id': 'oth1', 'occ': 'katb', 'n1': 'نور', 'n2': 'عمر', 'design': 'mandoos', 'date': '2027-03-04', 'time': '20:00', 'status': 'draft', 'createdAt': 1,
         'guests': [{'id': 'o1', 'name': 'خالتو منى', 'phone': '01001234567', 'group': 'العيلة', 'table': '3', 'max': 2, 'status': 'yes', 'count': 2},
                    {'id': 'o2', 'name': 'تيتا فاطمة', 'phone': '', 'group': 'العيلة', 'table': '', 'max': 0, 'status': 'pending', 'count': 0},
                    {'id': 'o3', 'name': 'باسم', 'phone': '01234567890', 'group': 'الصحاب', 'table': '5', 'max': 0, 'status': 'no', 'count': 0}]}
CUR = {'id': 'cur1', 'occ': 'wedding', 'n1': 'نور', 'n2': 'عمر', 'design': 'velvet', 'date': '2027-06-10', 'time': '20:00', 'status': 'draft', 'createdAt': 2,
       'guests': [{'id': 'c1', 'name': 'أحمد سمير', 'phone': '01099990000', 'group': '', 'table': '', 'max': 0, 'status': 'pending', 'count': 0}]}

# a contacts file the way phones write them: vCard 3.0, 2.1 with quoted-printable Arabic and a soft line break, item1.TEL, 4.0 tel: URIs, a folded line
VCF = '\r\n'.join([
    'BEGIN:VCARD', 'VERSION:3.0', 'N:الشافعي;منى;;;', 'FN:خالتو منى', 'TEL;TYPE=HOME,VOICE:+20 2 2345 6789', 'TEL;TYPE=CELL:+20 100 123 4567', 'END:VCARD',
    'BEGIN:VCARD', 'VERSION:2.1', 'N;CHARSET=UTF-8;ENCODING=QUOTED-PRINTABLE:=D9=88=D9=87=D8=A8=D8=A9;=D8=B9=D9=85=D8=B1=D9=88;;;',
    'FN;CHARSET=UTF-8;ENCODING=QUOTED-PRINTABLE:=D8=B9=D9=85=D8=B1=D9=88 =D9=88=D9=87=', '=D8=A8=D8=A9', 'TEL;CELL:011-1222-3334', 'END:VCARD',
    'BEGIN:VCARD', 'VERSION:3.0', 'N:Hassan;Karim;;;', 'item1.TEL;type=pref:+971 50 123 4567', 'END:VCARD',
    'BEGIN:VCARD', 'VERSION:4.0', 'FN:Very Long Name That', '  Is Folded', 'TEL;VALUE=uri;TYPE=cell:tel:+965-5000-1234', 'END:VCARD',
    'BEGIN:VCARD', 'VERSION:3.0', 'FN:Same number as Mona', 'TEL;TYPE=CELL:01001234567', 'END:VCARD',
    'BEGIN:VCARD', 'VERSION:3.0', 'FN:', 'END:VCARD', ''])

PICKER = """
window.ContactsManager = function () {};
Object.defineProperty(navigator, 'contacts', { configurable: true, value: { select: async (props, opts) => {
  window.__picked = { props, opts };
  return [
    { name: ['سارة'], tel: ['+20 122 555 6677'] },
    { name: ['هند'], tel: ['02 2345 6789', '0109 876 5432'] },
    { name: [], tel: ['01233334444'] },
    { name: ['عم صلاح'], tel: [] },
    { name: ['أحمد سمير (شغل)'], tel: ['+20 109 999 0000'] }
  ];
} } });
"""

fails = []


def check(cond, msg):
    print(('ok   ' if cond else 'FAIL ') + msg, flush=True)
    if not cond:
        fails.append(msg)


def guests_of(pg, iid):
    return next(x for x in pg.evaluate(f"JSON.parse(localStorage.getItem('{KEY}'))") if x['id'] == iid)['guests']


with sync_playwright() as p:
    br = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    errs = []

    def page(ctx, url):
        pg = ctx.new_page()
        pg.on('pageerror', lambda e: errs.append(f'pageerror {e}'))
        pg.on('console', lambda m: errs.append(f'console {m.text}') if m.type == 'error' and 'Failed to load resource' not in m.text else None)
        pg.goto(B + '/dashboard')
        pg.evaluate(f"localStorage.setItem('{KEY}', JSON.stringify({json.dumps([CUR, OTHER], ensure_ascii=False)}))")
        pg.goto(B + url, wait_until='networkidle')
        pg.wait_for_timeout(700)
        pg.get_by_role('tab', name='الضيوف').click() if 'lang=en' not in url else pg.get_by_role('tab', name='Guests').click()
        pg.wait_for_timeout(300)
        return pg

    # ---- Android Chrome: the contact picker is there
    ctx = br.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ar-EG',
                         user_agent='Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Mobile Safari/537.36')
    ctx.add_init_script(PICKER)
    pg = page(ctx, '/dashboard?id=cur1')
    check(pg.locator('button.db-contacts').count() == 1, 'contacts button shows when the phone supports the picker')
    check(pg.locator('.db-hint').count() == 0, 'no file hint when the picker is there')
    pg.locator('.db-grp').fill('الصحاب')
    pg.locator('button.db-contacts').click()
    pg.wait_for_timeout(500)
    picked = pg.evaluate('window.__picked')
    check(picked['props'] == ['name', 'tel'] and picked['opts']['multiple'] is True, 'asks for names and numbers, many at once')
    g = guests_of(pg, 'cur1')
    names = [x['name'] for x in g]
    check(len(g) == 5, f'contacts added 4 new guests and skipped the same number written differently (got {len(g)}: {names})')
    hend = next((x for x in g if x['name'] == 'هند'), {})
    check(hend.get('phone') == '01098765432', f"picks the mobile number when a contact has several ({hend.get('phone')})")
    check(any(x['name'] == '01233334444' and x['phone'] == '01233334444' for x in g), 'a contact with no name is added under its number')
    check(any(x['name'] == 'عم صلاح' and x['phone'] == '' for x in g), 'a contact with no number is added by name')
    check(all(x['group'] == 'الصحاب' for x in g[1:]), 'the group typed above goes on every new guest')
    check(all(x['status'] == 'pending' and x['table'] == '' for x in g[1:]), 'new guests start with no reply and no table')
    check(pg.get_by_text('اتضاف ٤ ضيف').count() >= 1, 'toast says how many were added')
    pg.screenshot(path=os.environ.get('SHOT_DIR', tempfile.gettempdir()) + '/guest_import_android.png', full_page=False)

    # ---- a contacts file (.vcf)
    pg.locator('.db-grp').fill('')
    with tempfile.NamedTemporaryFile('w', suffix='.vcf', delete=False, encoding='utf-8') as f:
        f.write(VCF)
        vpath = f.name
    pg.locator('input[type=file]').set_input_files(vpath)
    pg.wait_for_timeout(500)
    g = guests_of(pg, 'cur1')
    names = [x['name'] for x in g]
    check(len(g) == 9, f'vcf added 4 people and skipped the repeated number and the empty card (got {len(g)}: {names})')
    mona = next((x for x in g if x['name'] == 'خالتو منى'), {})
    check(mona.get('phone') == '+201001234567', f"vcf takes the mobile (TYPE=CELL) over the landline ({mona.get('phone')})")
    check('عمرو وهبة' in names, 'quoted-printable Arabic name with a soft line break is decoded')
    check(next((x for x in g if x['name'] == 'عمرو وهبة'), {}).get('phone') == '01112223334', 'dashes are taken out of numbers')
    check('Karim Hassan' in names, 'a card with only N gets "Given Family"')
    check('Very Long Name That Is Folded' in names, 'folded lines are joined')
    check(next((x for x in g if x['name'].startswith('Very Long')), {}).get('phone') == '+96550001234', 'tel: URIs from vCard 4.0 are read')
    check(all(x['group'] == '' for x in g[5:]), 'no group when the group box is empty')

    # ---- from another invitation on this device
    pg.get_by_role('button', name='من دعوة تانية').click()
    pg.wait_for_timeout(300)
    check(pg.locator('.db-pick button').count() == 1, 'lists the other invitation that has guests')
    check('٣ ضيف' in pg.locator('.db-pick button').first.inner_text(), 'shows how many guests it has')
    pg.locator('.db-pick button').first.click()
    pg.wait_for_timeout(400)
    g = guests_of(pg, 'cur1')
    names = [x['name'] for x in g]
    check(len(g) == 11, f'copied 2 guests and skipped Mona, who is already there with the same number (got {len(g)}: {names})')
    fat = next((x for x in g if x['name'] == 'تيتا فاطمة'), {})
    bas = next((x for x in g if x['name'] == 'باسم'), {})
    check(fat.get('group') == 'العيلة' and bas.get('group') == 'الصحاب', 'groups come along')
    check(bas.get('status') == 'pending' and bas.get('table') == '' and bas.get('count') == 0, 'replies and tables start fresh')
    check(len(set(x['id'] for x in g)) == len(g), 'every guest has its own id')
    check(len(guests_of(pg, 'oth1')) == 3, 'the other invitation is left as it was')
    check(pg.locator('.modal').count() == 0, 'the picker closes after copying')
    # the table still renders every guest
    check(pg.locator('table.tbl tbody tr').count() == 11, 'all guests show in the table')
    pg.close()

    # ---- iPhone: no picker, so a hint on exporting contacts instead
    ctx2 = br.new_context(viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True, locale='ar-EG',
                          user_agent='Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Mobile/15E148 Safari/604.1')
    pg = page(ctx2, '/dashboard?id=cur1')
    check(pg.locator('button.db-contacts').count() == 0, 'no contacts button without the picker')
    check('القوائم' in (pg.locator('.db-hint').inner_text() if pg.locator('.db-hint').count() else ''), 'iPhone gets the export-a-list hint')
    accept = pg.locator('input[type=file]').get_attribute('accept')
    check('.vcf' in accept and 'text/vcard' in accept, 'file picker accepts contacts files')
    pg.close()

    # ---- English
    ctx3 = br.new_context(viewport={'width': 1280, 'height': 900}, locale='en-US')
    ctx3.add_init_script(PICKER)
    pg = page(ctx3, '/dashboard?id=cur1&lang=en')
    body = pg.locator('.db-main').inner_text()
    for t in ('From contacts', 'From a file (Excel or contacts)', 'From another invitation'):
        check(t in body, f'English label: {t}')
    check(pg.locator('.db-grp').get_attribute('placeholder').startswith('Group (optional)'), 'English placeholder for the group box')
    pg.get_by_role('button', name='From another invitation').click()
    pg.wait_for_timeout(300)
    mt = pg.locator('.modal').inner_text()
    check('Guests from another invitation' in mt and '3 guests' in mt, f'English copy dialog ({mt[:80]!r})')
    pg.close()
    br.close()

check(not errs, 'no JS errors' + ('' if not errs else ': ' + ' | '.join(errs[:5])))
print('\nALL PASSED' if not fails else f'\n{len(fails)} FAILED')
sys.exit(1 if fails else 0)
