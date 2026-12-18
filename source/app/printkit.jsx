/* Paper cards for the guests who would rather hold a card than get a link (often the grandparents), to print at home
   or at any print shop: the invitation's own design with the real names, date, time and place, and under it a stub with
   the guest's name, their table and seats, and a QR to their own link so they (or whoever helps them) can reply.
   Or cards with no names, whose QR opens the invitation for anyone. Two cards on an A4 page with light cut lines.
   Everything is drawn in the browser; nothing is uploaded. Opens from these cards are counted as their own source. */
import React, { useEffect, useMemo, useRef, useState } from 'react';
import { Icon } from './components.jsx';
import { designById, arNum } from './designs.js';
import { inviteUrl } from './store.js';
import { partsFor } from './when.js';
import { qrMatrix } from './qr.js';
import { drawCard, fontsReady, wrap, spacing, mark, isGulfDesign } from './storykit.jsx';

export const CARD = { w: 990, h: 2100, art: 1760, mmW: 90 };   // the design keeps its 9:16; the stub is below it
export const MAX_CARDS = 120;
const STUB = {
  eg: { named: 'بنتشرّف بحضور', blank: 'يسعدنا حضوركم', scan: 'امسح الكود وأكّد حضورك', scanBlank: 'امسح الكود وافتح الدعوة', table: 'ترابيزة', seats: 'عدد الأفراد', made: 'اتعملت بحب على طلّة' },
  gulf: { named: 'يشرّفنا حضور', blank: 'يسعدنا حضوركم', scan: 'امسح الرمز وأكّد حضورك', scanBlank: 'امسح الرمز وافتح الدعوة', table: 'طاولة', seats: 'عدد الأشخاص', made: 'صُممت بحب على طلّة' },
  en: { named: 'Dear', blank: 'You are invited', scan: 'Scan to reply', scanBlank: 'Scan to open the invitation', table: 'Table', seats: 'Guests', made: 'Made with love on Talla' }
};
const FOIL = { gold: '#C29A4A', rose: '#C08471', silver: '#A3A9B3' };

const hex = (h) => { const s = String(h || '#000').replace('#', ''); return [0, 2, 4].map((i) => parseInt(s.slice(i, i + 2), 16) || 0); };
const mix = (a, b, t) => { const x = hex(a); const y = hex(b); return `rgb(${x.map((v, i) => Math.round(v + (y[i] - v) * t)).join(',')})`; };

export function cardLink(inv, g) {
  if (!inv.sid) return `${location.origin}/i?demo=${encodeURIComponent(inv.design)}&occ=${encodeURIComponent(inv.occ)}`;
  return inviteUrl(inv, g || null, 'pc');
}

function qrPlain(g, link, x, y, size, dark) {
  const m = qrMatrix(link);
  const n = m.length + 6;
  const cell = Math.floor(size / n);
  const off = Math.round((size - cell * m.length) / 2);
  g.fillStyle = '#FFFFFF';
  g.beginPath(); g.roundRect ? g.roundRect(x, y, size, size, size * 0.06) : g.rect(x, y, size, size); g.fill();
  g.fillStyle = dark;
  m.forEach((row, j) => row.forEach((v, i) => { if (v) g.fillRect(x + off + i * cell, y + off + j * cell, cell, cell); }));
}

/* one card: o = { lang: 'ar'|'en', brand } and g = a guest from the list, or null for a card with no name */
export async function drawPrintCard(cv, inv, g, o) {
  const d = designById(inv.design);
  const en = o.lang === 'en';
  const cp = en ? STUB.en : isGulfDesign(d) ? STUB.gulf : STUB.eg;
  const W = CARD.w, Hh = CARD.h, A = CARD.art;
  cv.width = W; cv.height = Hh;
  const x = cv.getContext('2d');
  await fontsReady();
  const p = partsFor(inv, g && inv.split ? g : null)[0];         // a guest of one party gets that party's date and place
  const card = { occ: inv.occ, n1: inv.n1, n2: inv.n2, date: p.date, time: p.time, venue: p.venue, lang: en ? 'en' : 'ar', font: inv.font, hideBride: inv.hideBride, line: (en ? inv.lineEn : inv.line) || '' };
  await drawCard(x, d, card, 0, 0, W, A, 0);

  // the stub: the card's own colours, a thin foil rule, the guest's name and a QR to their link
  const dark = d.tone === 'dark';
  const bg = dark ? mix(d.base || '#1A1410', '#000000', 0.22) : mix('#FFFDF8', d.base || '#FFFFFF', 0.10);
  const ink = d.ink || (dark ? '#FFF6E8' : '#2B211A');
  const soft = d.soft || ink;
  const rule = FOIL[d.foil] || soft;
  x.fillStyle = bg; x.fillRect(0, A, W, Hh - A);
  x.fillStyle = rule; x.fillRect(0, A, W, 4); x.fillRect(48, A + 14, W - 96, 1.5);
  const qs = 248, qy = A + 52;
  const qx = en ? W - 64 - qs : 64;
  qrPlain(x, cardLink(inv, g), qx, qy, qs, dark ? '#120C08' : '#16110D');
  if (dark) { x.strokeStyle = rule; x.lineWidth = 2; x.strokeRect(qx - 1, qy - 1, qs + 2, qs + 2); }
  const tx = en ? 64 : W - 64;
  const tw = W - 64 * 2 - qs - 44;
  x.direction = en ? 'ltr' : 'rtl';
  x.textAlign = en ? 'left' : 'right';
  x.textBaseline = 'alphabetic';
  const nameFont = (sz) => {
    const f = inv.font || d.font || '';
    if (en) return f === 'modern' ? `700 ${sz}px Alexandria` : `italic 600 ${sz}px Cormorant`;
    return f === 'naskh' ? `700 ${sz}px Amiri` : f === 'modern' ? `700 ${sz}px Alexandria` : `700 ${sz}px "Aref Ruqaa"`;
  };
  spacing(x, '0px');
  let scanY = A + 282;
  let crowded = false;
  if (g) {
    x.font = `400 32px ${en ? 'Cormorant' : 'Amiri'}`; x.fillStyle = soft;
    x.fillText(cp.named, tx, A + 86);
    let sz = 60;
    const name = String(g.name || '').trim();
    x.font = nameFont(sz);
    while (sz > 36 && x.measureText(name).width > tw) { sz -= 2; x.font = nameFont(sz); }
    let lines = [name];
    if (x.measureText(name).width > tw) lines = wrap(x, name, tw).slice(0, 2);
    x.fillStyle = ink;
    const ny = A + 162 - (lines.length - 1) * sz * 0.5;           // two lines start a little higher
    lines.forEach((l, i) => x.fillText(l, tx, ny + i * sz * 1.05));
    const last = ny + (lines.length - 1) * sz * 1.05;
    // the table and seats, set apart with an Arabic comma: a dot between Arabic digits reads as a zero
    const facts = [];
    if (g.table) facts.push(`${cp.table} ${en ? g.table : arNum(g.table)}`);
    if (g.max >= 2) facts.push(`${cp.seats}: ${en ? g.max : arNum(g.max)}`);
    let fy = last;
    if (facts.length) { fy = last + 54; x.font = '500 27px Alexandria'; x.fillStyle = soft; x.fillText(facts.join(en ? ',   ' : '،   '), tx, fy); }
    scanY = Math.max(A + 282, fy + 56);
    crowded = scanY > A + 290;
    x.font = '600 29px Alexandria'; x.fillStyle = ink;
    x.fillText(cp.scan, tx, scanY);
  } else {
    let sz = 62;
    x.font = nameFont(sz);
    while (sz > 34 && x.measureText(cp.blank).width > tw) { sz -= 2; x.font = nameFont(sz); }
    x.fillStyle = ink; x.fillText(cp.blank, tx, A + 150);
    x.font = '600 29px Alexandria'; x.fillStyle = ink;
    x.fillText(cp.scanBlank, tx, A + 262);
  }
  // a small arrow from the words toward the code
  x.save(); x.strokeStyle = rule; x.lineWidth = 3; x.lineCap = 'round';
  const ay = (g ? scanY : A + 262) - 10;
  const aw = (x.font = '600 29px Alexandria', x.measureText(g ? cp.scan : cp.scanBlank).width);
  const a0 = en ? tx + aw + 16 : tx - aw - 16;
  const a1 = en ? qx - 18 : qx + qs + 18;
  if (Math.abs(a1 - a0) > 30) {
    x.beginPath(); x.moveTo(a0, ay); x.lineTo(a1, ay);
    const s = en ? 1 : -1;
    x.moveTo(a1, ay); x.lineTo(a1 - s * 12, ay - 8); x.moveTo(a1, ay); x.lineTo(a1 - s * 12, ay + 8); x.stroke();
  }
  x.restore();
  if (o.brand && !crowded) {
    x.font = '500 19px Alexandria'; x.textAlign = 'center';
    const tw2 = x.measureText(cp.made).width;
    const cx = W / 2 + (en ? 12 : -12);
    x.globalAlpha = 0.75; x.fillStyle = soft; x.fillText(cp.made, cx, Hh - 14);
    mark(x, en ? cx - tw2 / 2 - 18 : cx + tw2 / 2 + 18, Hh - 21, 18, rule, bg);
    x.globalAlpha = 1;
  }
  x.direction = 'inherit';
  return cv;
}

const toBlob = (cv, type, q) => new Promise((ok) => { try { cv.toBlob((b) => ok(b), type, q); } catch (e) { ok(null); } });

/* the sheets the browser prints: two cards a page, cut lines round each */
async function printSheets(urls) {
  document.querySelectorAll('body>.pc-print').forEach((n) => n.remove());
  const root = document.createElement('div');
  root.className = 'pc-print';
  root.setAttribute('aria-hidden', 'true');
  const imgs = [];
  for (let i = 0; i < urls.length; i += 2) {
    const sh = document.createElement('div');
    sh.className = 'pc-sheet';
    urls.slice(i, i + 2).forEach((u) => { const im = new Image(); im.className = 'pc-card'; im.alt = ''; im.src = u; sh.appendChild(im); imgs.push(im); });
    root.appendChild(sh);
  }
  document.body.appendChild(root);
  await Promise.all(imgs.map((im) => (im.decode ? im.decode().catch(() => {}) : Promise.resolve())));
  const done = () => { window.removeEventListener('afterprint', done); setTimeout(() => { root.remove(); urls.forEach((u) => URL.revokeObjectURL(u)); }, 400); };
  window.addEventListener('afterprint', done);
  window.print();
}

const hasPhone = (g) => !!String(g.phone || '').replace(/\D/g, '');

/* ---------- the window ---------- */
export function PrintCards({ inv, gs, show }) {
  const d = designById(inv.design);
  const langs = inv.lang === 'both' ? [['ar', 'عربي'], ['en', 'English']] : null;
  const [lang, setLang] = useState(inv.lang === 'en' ? 'en' : 'ar');
  const [kind, setKind] = useState(gs.length ? 'named' : 'blank');
  const noPhone = useMemo(() => gs.filter((g) => !hasPhone(g)), [gs]);
  const [pick, setPick] = useState(() => new Set(noPhone.map((g) => g.id)));
  const [copies, setCopies] = useState(4);
  const [brand, setBrand] = useState(true);
  const [img, setImg] = useState('');
  const [busy, setBusy] = useState('');
  const cv = useRef(null);
  if (!cv.current && typeof document !== 'undefined') cv.current = document.createElement('canvas');
  const groups = useMemo(() => [...new Set(gs.map((g) => (g.group || '').trim()).filter(Boolean))], [gs]);
  const sets = [
    ['nophone', 'اللي من غير رقم', noPhone],
    ['pending', 'اللي لسه ماتبعتلهمش', gs.filter((g) => g.status === 'pending')],
    ['all', 'كل الضيوف', gs],
    ...groups.map((n) => ['g:' + n, n, gs.filter((g) => (g.group || '').trim() === n)])
  ].filter(([k, , l]) => l.length || k === 'all');
  const chosen = gs.filter((g) => pick.has(g.id));
  const list = kind === 'named' ? chosen : Array.from({ length: copies }, () => null);
  const first = kind === 'named' ? chosen[0] || gs[0] || null : null;
  const pages = Math.ceil(list.length / 2);

  useEffect(() => {
    let live = true;
    setImg('');
    const tm = setTimeout(async () => {
      try {
        await drawPrintCard(cv.current, inv, kind === 'named' ? first : null, { lang, brand });
        if (live) setImg(cv.current.toDataURL('image/jpeg', 0.9));
      } catch (e) { if (live) setImg(''); }
    }, 60);
    return () => { live = false; clearTimeout(tm); };
  }, [kind, first && first.id, lang, brand, inv.design, inv.n1, inv.n2, inv.date, inv.time, inv.venue]);

  const toggle = (id) => setPick((s) => { const n = new Set(s); if (n.has(id)) n.delete(id); else n.add(id); return n; });
  const print = async () => {
    if (!list.length) { show('اختار الضيوف اللي هتطبع لهم كروت.'); return; }
    if (list.length > MAX_CARDS) { show(`اطبع ${arNum(MAX_CARDS)} كارت أو أقل في المرة الواحدة.`); return; }
    const urls = [];
    const c = document.createElement('canvas');
    try {
      for (let i = 0; i < list.length; i++) {
        setBusy(`بنجهّز الكروت ${arNum(i + 1)} من ${arNum(list.length)}…`);
        await drawPrintCard(c, inv, list[i], { lang, brand });
        const b = await toBlob(c, 'image/jpeg', 0.92);
        if (!b) throw new Error('blob');
        urls.push(URL.createObjectURL(b));
      }
      setBusy('');
      await printSheets(urls);
    } catch (e) {
      urls.forEach((u) => URL.revokeObjectURL(u));
      setBusy('');
      show('مقدرناش نجهّز الكروت. جرّب تاني.');
    }
  };
  const save = async () => {
    const c = document.createElement('canvas');
    await drawPrintCard(c, inv, kind === 'named' ? first : null, { lang, brand });
    const b = await toBlob(c, 'image/png');
    if (!b) { show('مقدرناش نعمل الصورة. جرّب تاني.'); return; }
    const a = document.createElement('a'); a.href = URL.createObjectURL(b); a.download = `talla-${inv.sid || 'demo'}-card.png`; document.body.appendChild(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(a.href), 4000);
  };
  const chips = (label, opts, val, set_) => (
    <div className="pk-row"><span className="pk-lbl">{label}</span><div className="chips" role="group" aria-label={label}>{opts.map(([k, l]) => <button key={k} type="button" className="chip" aria-pressed={val === k} onClick={() => set_(k)}>{l}</button>)}</div></div>
  );
  return (
    <div className="pic pc">
      <h3 style={{ margin: '0 0 4px', fontSize: 22 }}>كروت ورق للطباعة</h3>
      <p className="dim" style={{ margin: '0 0 16px', fontSize: 14 }}>للي بيحبوا الكارت في إيدهم، زي الكبار في العيلة: نفس تصميم دعوتكم، وتحتها اسم الضيف وكود بيفتح لينكه ويأكّد منه الحضور.</p>
      <div className="pk">
        <div className="pk-opts">
          {chips('الكروت', [['named', 'باسم كل ضيف'], ['blank', 'من غير أسامي']], kind, setKind)}
          {kind === 'named' && (
            <div className="pk-row">
              <span className="pk-lbl">لمين؟</span>
              <div className="chips" role="group" aria-label="اختار الضيوف">
                {sets.map(([k, l, arr]) => <button key={k} type="button" className="chip" onClick={() => setPick(new Set(arr.map((g) => g.id)))}>{k.startsWith('g:') ? <span className="notr">{l}</span> : l} ({arNum(arr.length)})</button>)}
              </div>
              {gs.length > 0 ? (
                <ul className="pc-list" aria-label="الضيوف">
                  {gs.map((g) => (
                    <li key={g.id}><label><input type="checkbox" checked={pick.has(g.id)} onChange={() => toggle(g.id)} /><b className="notr">{g.name}</b>{g.group && <small className="dim notr">{g.group}</small>}{!hasPhone(g) && <small className="pc-nophone">من غير رقم</small>}</label></li>
                  ))}
                </ul>
              ) : <p className="dim pic-hint">ضيف ضيوفك من «الضيوف» الأول، أو اطبع كروت من غير أسامي.</p>}
              {gs.length > 0 && <div className="pc-sel"><span className="dim">{`${arNum(chosen.length)} ضيف`}</span>{chosen.length > 0 && <button type="button" className="xs-link" onClick={() => setPick(new Set())}>شيل الكل</button>}</div>}
            </div>
          )}
          {kind === 'blank' && chips('عدد الكروت', [2, 4, 6, 10, 20].map((n) => [n, arNum(n)]), copies, setCopies)}
          {langs && chips('اللغة', langs, lang, setLang)}
          <label className="pk-chk"><input type="checkbox" checked={brand} onChange={(e) => setBrand(e.target.checked)} />اسم طلّة صغير تحت</label>
          <p className="dim pic-hint">{kind === 'named' ? 'كل كود بيفتح لينك الضيف نفسه، فرده بيتسجّل باسمه، وترابيزته وعدد الأفراد مكتوبين على الكارت لو محددين.' : 'الكود بيفتح الدعوة لأي حد، وكل واحد بيكتب اسمه وهو بيأكّد.'} الفتحات من الكروت بتتعدّ لوحدها في «الفتحات جت منين».</p>
          <p className="pc-count">{`${arNum(list.length)} كارت، ${arNum(pages)} ورقة A4`}</p>
          <p className="dim pic-hint">كارتين في الورقة، مقاس الكارت ٩ × ١٩ سم تقريبًا وبيدخل ظرف طويل. اطبع على ورق مقوّى، أو احفظ PDF من نافذة الطباعة وودّيه أي مطبعة.</p>
          <div className="chips pk-acts">
            <button type="button" className="btn btn--gold btn--sm" disabled={!list.length || !!busy} onClick={print}><Icon n="print" size={16} />{busy || 'اطبع الكروت'}</button>
            <button type="button" className="btn btn--ghost btn--sm" disabled={!img} onClick={save}><Icon n="photo" size={16} />نزّل الكارت صورة</button>
          </div>
        </div>
        <div className="pk-pv pc-pv">{img ? <img src={img} alt="معاينة الكارت" /> : <span className="dim">بنجهّز الكارت…</span>}</div>
      </div>
    </div>
  );
}
