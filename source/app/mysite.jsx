import React, { useEffect, useMemo, useRef, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { createPortal } from 'react-dom';
import { Page, Icon, useToast, copyText, PRICES, money, useCur, saleOn } from './components.jsx';
import { api, errText, shrinkImage, getConfig, track } from './api.js';
import { SiteView, SITE_THEMES, LINKS, embedOf, photoUrl, themeOf } from './sitekit.jsx';
import { qrMatrix } from './qr.js';

const TOK = 'talla.ctok';
const getTok = () => { try { return JSON.parse(localStorage.getItem(TOK) || '""'); } catch (e) { return ''; } };
const setTok = (v) => { try { if (v) localStorage.setItem(TOK, JSON.stringify(v)); else localStorage.removeItem(TOK); } catch (e) { /* storage blocked */ } };
const call = (a, opts = {}) => api(a, { ...opts, admin: getTok() || undefined });
const ERR = { exists: 'الإيميل ده عليه حساب. ادخل بيه.', password: 'الباسورد لازم 8 حروف أو أرقام على الأقل.', email: 'الإيميل مش صحيح.', 'wrong login': 'الإيميل أو الباسورد مش صح.', taken: 'الاسم ده متاخد. جرّب اسم تاني.', handle: 'اسم الموقع لازم 3 حروف إنجليزي أو أرقام على الأقل، ممكن فيه نقطة أو شرطة.', 'max sites': 'ليك 3 مواقع بالكتير.', 'photos full': 'وصلت لـ 12 صورة، ده الحد.', proof: 'ارفع صورة التحويل الأول.' };
const msg = (e) => ERR[e.message] || errText(e);
const day = (t) => new Date(t).toLocaleDateString('ar-EG', { day: 'numeric', month: 'long', year: 'numeric' });

/* renewing a published site: the renewal box shows in the last RENEW_DAYS days, after it ends, and while a renewal is being checked */
const RENEW_DAYS = 45;
const daysLeft = (t) => Math.ceil((t - Date.now()) / 86400000);
const leftText = (n) => (n === 1 ? 'فاضل يوم واحد' : n === 2 ? 'فاضل يومين' : `فاضل ${n.toLocaleString('ar-EG')} ${n <= 10 ? 'أيام' : 'يوم'}`);
const renewState = (s) => {
  if (s.status !== 'live') return null;
  const n = s.until ? daysLeft(s.until) : Infinity;
  const checking = !!(s.renew && !s.renew.auto);
  return { n, ended: n <= 0, due: n <= RENEW_DAYS, checking, show: n <= RENEW_DAYS || checking || !!s.rnote };
};
function SiteStatus({ s }) {
  const r = renewState(s);
  if (r && !s.until) return 'منشور';
  if (r) {
    if (r.ended) return <>{'اشتراك الموقع خلص يوم'} {day(s.until)}{r.checking ? <> · {'تحويل التجديد بيتراجع'}</> : null}</>;
    return <>{'منشور لحد'} {day(s.until)}{r.due ? <> · {leftText(r.n)}</> : null}{r.checking ? <> · {'تحويل التجديد بيتراجع'}</> : null}</>;
  }
  return { draft: 'لسه مش منشور', pending: 'مستنيين نراجع التحويل', rejected: 'التحويل اترفض' + (s.note ? ': ' + s.note : ''), off: 'الموقع واقف' + (s.note ? ': ' + s.note : '') }[s.status] || '';
}

function Renew({ s, onDone, show }) {
  const r = renewState(s);
  if (!r || !r.show) return null;
  if (r.checking) {
    return (
      <div className="panel ms-renew" role="status">
        <h3 style={{ margin: 0 }}>وصلنا تحويل التجديد</h3>
        <p className="dim" style={{ margin: 0 }}>{r.ended ? 'هنراجعه قريب، وموقعك هيرجع يفتح أول ما نفعّل التجديد.' : 'هنراجعه قريب، وموقعك شغال عادي لحد ما نراجعه.'}</p>
      </div>
    );
  }
  return <Pay s={s} renew={r} onDone={onDone} show={show} />;
}

function Auth({ onIn }) {
  const [mode, setMode] = useState('signup');
  const [f, setF] = useState({ name: '', email: '', password: '' });
  const [err, setErr] = useState('');
  const [busy, setBusy] = useState(false);
  const go = async (e) => {
    e.preventDefault(); setBusy(true); setErr('');
    try { const r = await api(mode, { body: f }); setTok(r.token); if (mode === 'signup') track('signup', { content_name: 'website' }); onIn(); } catch (x) { setErr(msg(x)); }
    setBusy(false);
  };
  return (
    <form className="panel ms-auth" onSubmit={go}>
      <h2 style={{ margin: 0 }}>{mode === 'signup' ? 'اعمل حسابك' : 'ادخل حسابك'}</h2>
      <p className="dim" style={{ margin: 0 }}>{mode === 'signup' ? 'بإيميلك وباسورد، عشان ترجع تعدّل موقعك من أي موبايل.' : 'بنفس الإيميل والباسورد اللي عملت بيهم موقعك.'}</p>
      {mode === 'signup' && <label className="field">اسمك<input className="input" value={f.name} onChange={(e) => setF({ ...f, name: e.target.value })} autoComplete="name" /></label>}
      <label className="field">الإيميل<input className="input" type="email" dir="ltr" required value={f.email} onChange={(e) => setF({ ...f, email: e.target.value })} autoComplete="email" /></label>
      <label className="field">الباسورد<input className="input" type="password" dir="ltr" required value={f.password} onChange={(e) => setF({ ...f, password: e.target.value })} autoComplete={mode === 'signup' ? 'new-password' : 'current-password'} placeholder={mode === 'signup' ? '8 حروف أو أرقام على الأقل' : ''} /></label>
      {err && <p className="cr-err" role="alert">{err}</p>}
      <button type="submit" className="btn btn--gold btn--block" disabled={busy}>{mode === 'signup' ? 'اعمل الحساب' : 'ادخل'}</button>
      <button type="button" className="ak-link" onClick={() => { setMode(mode === 'signup' ? 'login' : 'signup'); setErr(''); }}>{mode === 'signup' ? 'عندك حساب؟ ادخل' : 'أول مرة؟ اعمل حساب'}</button>
    </form>
  );
}

function NewSite({ onMade, show }) {
  const [h, setH] = useState('');
  const [type, setType] = useState('biz');
  const [ok, setOk] = useState(null);
  const clean = h.trim().toLowerCase().replace(/^@/, '').replace(/^https?:\/\/(www\.)?(instagram|tiktok)\.com\/@?/, '').replace(/\/.*$/, '');
  useEffect(() => {
    if (clean.length < 3) { setOk(null); return undefined; }
    const tm = setTimeout(() => api('shandle', { q: { h: clean } }).then((r) => setOk(r.ok ? 'ok' : r.why === 'format' ? 'format' : 'taken')).catch(() => setOk(null)), 350);
    return () => clearTimeout(tm);
  }, [clean]);
  const make = async () => {
    try { const s = await call('ssave', { body: { h: clean, site: { type, name: '' } } }); track('start', { content_type: 'product', content_name: 'website-' + type }); onMade(s); } catch (e) { show(msg(e)); }
  };
  return (
    <div className="panel ms-new">
      <h2 style={{ margin: 0 }}>اختار لينك موقعك</h2>
      <p className="dim" style={{ margin: 0 }}>ممكن يكون نفس اسم حسابك على إنستجرام أو تيك توك.</p>
      <label className="field">اسم الموقع (حروف إنجليزي)<div className="ms-handle"><span dir="ltr">{location.host}/s/</span><input className="input" dir="ltr" value={h} onChange={(e) => setH(e.target.value)} placeholder="noor.bakes" /></div></label>
      {ok === 'ok' && <p className="ms-ok"><Icon n="check" size={16} />الاسم متاح</p>}
      {ok === 'taken' && <p className="cr-err">الاسم ده متاخد. جرّب اسم تاني.</p>}
      {ok === 'format' && <p className="cr-err">{ERR.handle}</p>}
      <div className="chips">{[['biz', 'موقع لشغلك'], ['me', 'موقع شخصي']].map(([k, l]) => <button key={k} type="button" className="chip" aria-pressed={type === k} onClick={() => setType(k)}>{l}</button>)}</div>
      <button type="button" className="btn btn--gold btn--block" disabled={ok !== 'ok'} onClick={make}>ابدأ</button>
    </div>
  );
}

function Pay({ s, onDone, show, renew }) {
  const [cur] = useCur();
  const m = money(cur);
  const [cfg, setCfg] = useState(null);
  const [method, setMethod] = useState('instapay');
  const [f, setF] = useState({ payer: '', phone: '' });
  const [proof, setProof] = useState('');
  const [busy, setBusy] = useState(false);
  useEffect(() => { getConfig().then((c) => { setCfg(c); if (cur !== 'EGP' && c.pay.intl) setMethod('intl'); }); }, []);
  const price = s.type === 'me' ? PRICES.per : PRICES.biz;
  const amount = method === 'intl' || cur === 'EGP' ? m.val(price) : price[0];
  const shownCur = method === 'intl' ? cur : 'EGP';
  const send = async () => {
    if (!proof) { show(ERR.proof); return; }
    setBusy(true);
    try {
      const r = await call('spay', { body: { h: s.handle, proof, pay: { method, ...f, amount, cur: shownCur } } });
      track('purchase', { value: amount, currency: shownCur, content_type: 'product', content_name: renew ? 'website-renewal' : 'website' });
      onDone(r);
      if (renew) show(r.renew && r.renew.auto ? 'اتجدّد! موقعك شغال سنة كمان.' : 'وصلنا التحويل. هنراجعه ونجدّد موقعك.');
      else show(r.status === 'live' ? 'موقعك اتفعّل!' : 'وصلنا التحويل. هنراجعه ونفعّل موقعك.');
    } catch (e) { show(msg(e)); }
    setBusy(false);
  };
  const number = cfg ? (method === 'vf' ? cfg.pay.vf : cfg.pay.instapay) : '';
  return (
    <div className={'panel ms-pay' + (renew ? ' ms-renew' : '')}>
      <h3 style={{ margin: 0 }}>{renew ? 'جدّد اشتراك موقعك سنة كمان' : 'انشر موقعك'}</h3>
      <p className="dim" style={{ margin: 0 }}>{s.type === 'me' ? 'موقع شخصي' : 'موقع لشغلك'}، اشتراك سنة: <b className="ms-price">{method === 'intl' || cur === 'EGP' ? m.str(m.val(price)) : price[0].toLocaleString('en-US') + ' ج.م'}</b>{saleOn() && <> (بعد خصم الافتتاح ٥٠٪)</>}</p>
      {renew && <p className="ms-renew__note">{renew.ended ? 'موقعك هيرجع يفتح أول ما التجديد يتفعّل، والسنة بتبدأ من يومها.' : <>{'السنة الجديدة بتبدأ من'} {day(s.until)}{'، فمش هتخسر ولا يوم.'}</>}</p>}
      {renew && s.rnote && <p className="cr-err">{'تحويل التجديد اللي فات اترفض:'} {s.rnote}</p>}
      <div className="chips">{[['instapay', 'إنستاباي'], ['vf', 'فودافون كاش']].concat(cfg && cfg.pay.intl ? [['intl', 'من برّه مصر']] : []).map(([k, l]) => <button key={k} type="button" className="chip" aria-pressed={method === k} onClick={() => setMethod(k)}>{l}</button>)}</div>
      {method === 'intl' ? <p className="ms-num" style={{ whiteSpace: 'pre-wrap' }}>{cfg && cfg.pay.intl}</p> : <p className="ms-num">حوّل على <b dir="ltr">{number}</b> {cfg && cfg.pay.name ? '(' + cfg.pay.name + ')' : ''} <button type="button" className="ak-link" onClick={async () => { await copyText(number); show('اتنسخ الرقم'); }}>انسخ</button></p>}
      <div className="cr-fields ak-fields">
        <label className="field">اسم اللي حوّل<input className="input" value={f.payer} onChange={(e) => setF({ ...f, payer: e.target.value })} /></label>
        <label className="field">رقم موبايله<input className="input" dir="ltr" value={f.phone} onChange={(e) => setF({ ...f, phone: e.target.value })} /></label>
      </div>
      <label className="btn btn--ghost btn--block" style={{ cursor: 'pointer' }}><Icon n="photo" size={18} />{proof ? 'غيّر صورة التحويل' : 'ارفع صورة التحويل'}<input type="file" accept="image/*" className="sr" onChange={async (e) => { const fl = e.target.files[0]; if (!fl) return; try { const im = await shrinkImage(fl, 1400, 0.8, 1300000); setProof(im.url); } catch (x) { show('الصورة دي مش راضية تفتح.'); } }} /></label>
      {proof && <img className="ms-proof" src={proof} alt="صورة التحويل" />}
      <button type="button" className="btn btn--gold btn--block" disabled={busy} onClick={send}>{busy ? 'بنبعت…' : renew ? 'ابعت التحويل وجدّد' : 'ابعت التحويل وانشر'}</button>
    </div>
  );
}

/* ---------- a printable QR card that opens the customer's site ---------- */
const CARDS = [
  { id: 'stand', ar: 'كارت للكاونتر', w: 1200, h: 1800, mm: [95, 142.5], cols: 2, n: 2, note: 'كارتين في ورقة A4، كل واحد 9.5 × 14.2 سم' },
  { id: 'square', ar: 'ستيكر مربع', w: 1200, h: 1200, mm: [80, 80], cols: 2, n: 6, note: '6 ستيكرات في ورقة A4، كل واحد 8 × 8 سم' },
  { id: 'biz', ar: 'كارت بيزنس', w: 1050, h: 600, mm: [89, 51], cols: 2, n: 10, note: '10 كروت في ورقة A4، بمقاس كارت البيزنس العادي' }
];
const cardLink = (h) => location.origin + '/s/' + h + '?s=qr';
const cardLine = (s) => (s.lang === 'en' ? (s.type === 'me' ? 'Scan to get to know me' : 'Scan to see our work and prices') : (s.type === 'me' ? 'امسح الكود واتعرّف عليّا' : 'امسح الكود وشوف شغلنا وأسعارنا'));
const lum = (hex) => { const n = parseInt(hex.slice(1), 16); return (0.2126 * (n >> 16) + 0.7152 * ((n >> 8) & 255) + 0.0722 * (n & 255)) / 255; };

function wrapText(g, text, maxW, maxLines) {
  const words = String(text || '').split(/\s+/).filter(Boolean);
  const lines = [];
  let cur = '';
  for (const w of words) {
    const t = cur ? cur + ' ' + w : w;
    if (!cur || g.measureText(t).width <= maxW) cur = t; else { lines.push(cur); cur = w; }
  }
  if (cur) lines.push(cur);
  return lines.slice(0, maxLines);
}
function fitFont(g, text, weight, fam, size, min, maxW) {
  let sz = size;
  for (; sz > min; sz -= 2) { g.font = `${weight} ${sz}px ${fam}`; if (g.measureText(text).width <= maxW) break; }
  g.font = `${weight} ${sz}px ${fam}`;
  return sz;
}
function rrect(g, x, y, w, h, r) {
  g.beginPath(); g.moveTo(x + r, y); g.arcTo(x + w, y, x + w, y + h, r); g.arcTo(x + w, y + h, x, y + h, r); g.arcTo(x, y + h, x, y, r); g.arcTo(x, y, x + w, y, r); g.closePath();
}
function qrTile(g, text, x, y, size, ink) {
  g.save();
  g.shadowColor = 'rgba(0,0,0,.14)'; g.shadowBlur = size * 0.05; g.shadowOffsetY = size * 0.015;
  g.fillStyle = '#FFFFFF'; rrect(g, x, y, size, size, size * 0.07); g.fill();
  g.restore();
  const m = qrMatrix(text);
  const n = m.length + 6; // keeps a quiet zone of three modules inside the white tile
  const cell = Math.floor(size / n);
  const off = Math.round((size - cell * m.length) / 2);
  g.fillStyle = ink;
  m.forEach((row, j) => row.forEach((v, i) => { if (v) g.fillRect(x + off + i * cell, y + off + j * cell, cell, cell); }));
}
const loadImg = (src) => new Promise((ok) => { const im = new Image(); im.onload = () => ok(im); im.onerror = () => ok(null); im.src = src; });

// Draws the card on a canvas at print size. Text follows the site's own language and look.
async function drawCard(cv, kind, s, o) {
  const k = CARDS.find((c) => c.id === kind) || CARDS[0];
  const t = themeOf(s.theme);
  const en = s.lang === 'en';
  const fam = t.font === 'var(--serif)' ? (en ? 'Cormorant' : 'Amiri') : 'Alexandria';
  try { await Promise.all([document.fonts.load(`700 60px ${fam}`), document.fonts.load('500 40px Alexandria')]); } catch (e) { /* system fonts will do */ }
  const av = s.avatar ? await loadImg(photoUrl(s.avatar)) : null;
  cv.width = k.w; cv.height = k.h;
  const g = cv.getContext('2d');
  const [c1, c2] = (t.hero.match(/#[0-9a-f]{6}/gi) || [t.bg, t.bg]);
  const bg = g.createLinearGradient(0, 0, k.w * 0.45, k.h);
  bg.addColorStop(0, c1); bg.addColorStop(1, c2);
  g.fillStyle = bg; g.fillRect(0, 0, k.w, k.h);
  const ink = lum(t.ink) < 0.45 ? t.ink : '#17121F';
  g.direction = en ? 'ltr' : 'rtl';
  g.textBaseline = 'alphabetic';
  const name = (s.name || s.handle).trim();
  const line = (o.line || '').trim();
  const url = location.host + '/s/' + s.handle;
  const phone = o.phone && s.phone ? (en ? 'WhatsApp ' : 'واتساب ') + s.phone : '';
  const avatar = (cx, cy, r) => {
    g.save();
    g.beginPath(); g.arc(cx, cy, r + r * 0.07, 0, Math.PI * 2); g.fillStyle = t.acc; g.fill();
    g.beginPath(); g.arc(cx, cy, r, 0, Math.PI * 2); g.clip();
    if (av) {
      const sc = Math.max((2 * r) / av.width, (2 * r) / av.height);
      g.drawImage(av, cx - (av.width * sc) / 2, cy - (av.height * sc) / 2, av.width * sc, av.height * sc);
    } else {
      g.fillStyle = t.card; g.fillRect(cx - r, cy - r, 2 * r, 2 * r);
      g.fillStyle = t.acc; g.textAlign = 'center'; g.font = `700 ${Math.round(r * 1.05)}px ${fam}`;
      g.fillText(name.charAt(0), cx, cy + r * 0.36);
    }
    g.restore();
  };
  g.fillStyle = t.acc;
  if (kind === 'biz') {
    const qs = 430, qx = en ? k.w - 60 - qs : 60, qy = (k.h - qs) / 2 - 8;
    qrTile(g, cardLink(s.handle), qx, qy, qs, ink);
    const tx = en ? 60 : k.w - 60, maxW = k.w - qs - 180;
    avatar(en ? tx + 54 : tx - 54, 116, 50);
    g.textAlign = en ? 'left' : 'right';
    g.fillStyle = t.ink; fitFont(g, name, 700, fam, 56, 34, maxW); g.fillText(name, tx, 246);
    g.fillStyle = t.acc; g.font = '500 30px Alexandria';
    wrapText(g, line, maxW, 2).forEach((l, i) => g.fillText(l, tx, 302 + i * 42));
    g.fillStyle = t.soft; g.font = '500 26px Alexandria';
    g.save(); g.direction = 'ltr'; g.fillText(url, tx, 440); g.restore();
    if (phone) { g.fillStyle = t.ink; g.font = '500 28px Alexandria'; g.fillText(phone, tx, 490); }
    g.fillStyle = t.acc; g.fillRect(0, k.h - 22, k.w, 22);
  } else if (kind === 'square') {
    g.textAlign = 'center';
    g.fillStyle = t.ink; fitFont(g, name, 700, fam, 84, 48, k.w - 140); g.fillText(name, k.w / 2, 150);
    g.fillStyle = t.acc; fitFont(g, line, 500, 'Alexandria', 46, 30, k.w - 160); g.fillText(line, k.w / 2, 232);
    qrTile(g, cardLink(s.handle), 280, 290, 640, ink);
    g.fillStyle = t.soft; g.font = '500 40px Alexandria';
    g.save(); g.direction = 'ltr'; g.fillText(url, k.w / 2, 1032); g.restore();
    if (phone) { g.fillStyle = t.ink; g.font = '500 38px Alexandria'; g.fillText(phone, k.w / 2, 1094); }
    g.fillStyle = t.acc; g.fillRect(0, k.h - 34, k.w, 34);
  } else {
    avatar(k.w / 2, 250, 140);
    g.textAlign = 'center';
    g.fillStyle = t.ink; fitFont(g, name, 700, fam, 96, 54, k.w - 160); g.fillText(name, k.w / 2, 520);
    g.fillStyle = t.acc; g.font = '500 52px Alexandria';
    const ls = wrapText(g, line, k.w - 220, 2);
    ls.forEach((l, i) => g.fillText(l, k.w / 2, 610 + i * 70));
    const qy = 640 + ls.length * 70;
    qrTile(g, cardLink(s.handle), 250, qy, 700, ink);
    g.fillStyle = t.soft; g.font = '500 44px Alexandria';
    g.save(); g.direction = 'ltr'; g.fillText(url, k.w / 2, qy + 790); g.restore();
    if (phone) { g.fillStyle = t.ink; g.font = '500 44px Alexandria'; g.fillText(phone, k.w / 2, qy + 860); }
    g.fillStyle = t.acc; g.fillRect(0, k.h - 46, k.w, 46);
  }
}

function QrCard({ s, onClose, show }) {
  const [kind, setKind] = useState('stand');
  const [line, setLine] = useState(cardLine(s));
  const [phone, setPhone] = useState(!!s.phone);
  const [img, setImg] = useState('');
  const cv = useRef(null);
  if (!cv.current && typeof document !== 'undefined') cv.current = document.createElement('canvas');
  useEffect(() => { const k = (e) => e.key === 'Escape' && onClose(); window.addEventListener('keydown', k); return () => window.removeEventListener('keydown', k); }, []);
  useEffect(() => {
    let live = true;
    const tm = setTimeout(async () => {
      try { await drawCard(cv.current, kind, s, { line, phone }); if (live) setImg(cv.current.toDataURL('image/png')); } catch (e) { if (live) setImg(''); }
    }, 120);
    return () => { live = false; clearTimeout(tm); };
  }, [kind, line, phone, s.name, s.theme, s.avatar, s.lang]);
  const k = CARDS.find((c) => c.id === kind);
  const save = () => {
    try {
      cv.current.toBlob((b) => {
        if (!b) { show('مقدرناش نعمل الصورة. جرّب تاني.'); return; }
        const a = document.createElement('a'); a.href = URL.createObjectURL(b); a.download = `${s.handle}-qr-${kind}.png`; document.body.appendChild(a); a.click(); a.remove();
        setTimeout(() => URL.revokeObjectURL(a.href), 4000);
      }, 'image/png');
    } catch (e) { show('مقدرناش نعمل الصورة. جرّب تاني.'); }
  };
  return (
    <div className="modal" role="dialog" aria-modal="true" aria-label="كارت QR لموقعك" onClick={onClose}>
      <div className="modal__box ms-qr" onClick={(e) => e.stopPropagation()}>
        <h3 style={{ margin: 0 }}>كارت QR لموقعك</h3>
        <p className="dim" style={{ margin: '6px 0 14px' }}>اطبعه وحطه على الكاونتر أو المنيو أو مع الأوردرات. أي حد يمسحه بكاميرا موبايله بيفتح موقعك على طول.</p>
        <div className="chips">{CARDS.map((c) => <button key={c.id} type="button" className="chip" aria-pressed={kind === c.id} onClick={() => setKind(c.id)}>{c.ar}</button>)}</div>
        <div className={'ms-qr__pv ms-qr__pv--' + kind}>{img ? <img src={img} alt="شكل الكارت" /> : <span className="dim">بنجهّز الكارت…</span>}</div>
        <label className="field">الجملة اللي على الكارت<input className="input" value={line} maxLength={60} onChange={(e) => setLine(e.target.value)} dir={s.lang === 'en' ? 'ltr' : 'rtl'} /></label>
        {s.phone && <label className="ms-qr__chk"><input type="checkbox" checked={phone} onChange={(e) => setPhone(e.target.checked)} />رقم الواتساب على الكارت</label>}
        <p className="dim ms-hint">{k.note}</p>
        <div className="chips" style={{ justifyContent: 'center' }}>
          <button type="button" className="btn btn--gold btn--sm" disabled={!img} onClick={save}><Icon n="photo" size={16} />نزّل الصورة</button>
          <button type="button" className="btn btn--ghost btn--sm" disabled={!img} onClick={() => window.print()}><Icon n="card" size={16} />اطبع</button>
          <button type="button" className="btn btn--ghost btn--sm" onClick={onClose}>اقفل</button>
        </div>
        {img && createPortal(<div className="ms-qrprint" aria-hidden="true">{Array.from({ length: k.n }, (_, i) => <img key={i} src={img} alt="" style={{ width: k.mm[0] + 'mm', height: k.mm[1] + 'mm' }} />)}</div>, document.body)}
      </div>
    </div>
  );
}

const orders = (n) => (n === 1 ? 'طلب واحد' : n === 2 ? 'طلبين' : n <= 10 ? `${n.toLocaleString('ar-EG')} طلبات` : `${n.toLocaleString('ar-EG')} طلب`);

function Inbox({ s }) {
  const [r, setR] = useState(null);
  useEffect(() => { call('sinbox', { q: { h: s.handle } }).then(setR).catch(() => setR({ msgs: [], views: {} })); }, [s.handle]);
  if (!r) return null;
  const total = Object.values(r.views).reduce((a, b) => a + b, 0);
  return (
    <div className="panel">
      <h3 style={{ marginTop: 0 }}>زيارات موقعك: {total.toLocaleString('ar-EG')}</h3>
      {r.qr > 0 && <p className="dim" style={{ marginTop: -6 }}>{'جم من كارت الـQR:'} {r.qr.toLocaleString('ar-EG')}</p>}
      <p className="ms-saves"><Icon n="user" size={18} /><span><b>{r.vcf ? `اتحفظ رقمك ${(r.vcf || 0).toLocaleString('ar-EG')} مرة` : 'لسه محدش حفظ رقمك'}</b><small className="dim">{s.phone ? `زوّارك بيحفظوا رقمك في موبايلهم بضغطة من زرار ${s.type === 'me' ? '«احفظ رقمي»' : '«احفظ رقمنا»'} في موقعك، باسمك وصورتك ولينك موقعك، فيلاقوك بسهولة وقت ما يحتاجوك.` : `ضيف رقم واتساب في «عدّل موقعك» عشان زرار ${s.type === 'me' ? '«احفظ رقمي»' : '«احفظ رقمنا»'} يظهر في موقعك.`}</small></span></p>
      {s.type !== 'me' && <p className="ms-orders"><Icon n="bag" size={18} /><span><b>{r.ord ? `جالك ${orders(r.ord)} على واتساب من موقعك` : 'لسه محدش بعت طلب من موقعك'}</b><small className="dim">{s.phone && (s.services || []).some((v) => v && v.t) ? 'زوّارك بيختاروا كذا حاجة من «خدماتك وأسعارك» بالعدد، ويبعتولك الطلب كله في رسالة واتساب واحدة، والإجمالي محسوب لو السعر رقم واحد (زي 250 ج.م).' : 'ضيف خدماتك وأسعارك ورقم واتساب في «عدّل موقعك»، وزوّارك هيقدروا يختاروا كذا حاجة ويبعتولك الطلب كله في رسالة واحدة.'}</small></span></p>}
      {s.type !== 'me' && (<><h3>رسايل العملاء ({r.msgs.length.toLocaleString('ar-EG')})</h3>
        {!r.msgs.length && <p className="dim">لسه مفيش رسايل. أي حد يبعت استفسار من موقعك هيظهر هنا.</p>}
        <ul className="ak-rows">{r.msgs.map((x, i) => <li key={i}><span><b>{x.n || 'من غير اسم'}{x.p && <> · <a dir="ltr" href={'https://wa.me/' + x.p.replace(/\D/g, '').replace(/^0/, '20')} target="_blank" rel="noopener">{x.p}</a></>}</b><small>{x.t}</small><small>{day(x.at)}</small></span></li>)}</ul></>)}
    </div>
  );
}

function Editor({ site, setSite, show }) {
  const [s, setS] = useState(site);
  const [dirty, setDirty] = useState(false);
  const [busy, setBusy] = useState(false);
  const [vtext, setVtext] = useState((site.videos || []).join('\n'));
  const [tab, setTab] = useState('edit');
  const [qr, setQr] = useState(false);
  const ref = useRef();
  const avRef = useRef();
  useEffect(() => { setS(site); setVtext((site.videos || []).join('\n')); setDirty(false); }, [site.handle]);
  const upd = (p) => { setS((v) => ({ ...v, ...p })); setDirty(true); };
  const vids = vtext.split('\n').map((x) => x.trim()).filter(Boolean);
  const view = { ...s, videos: vids.filter((u) => /^https:\/\//.test(u)) };
  const save = async () => {
    setBusy(true);
    try { const r = await call('ssave', { body: { h: s.handle, site: view } }); setS(r); setSite(r); setDirty(false); show('اتحفظ'); } catch (e) { show(msg(e)); }
    setBusy(false);
  };
  const up = async (files, kind) => {
    for (const f of Array.from(files).slice(0, kind === 'avatar' ? 1 : 12 - (s.photos || []).length)) {
      try {
        const im = await shrinkImage(f, 1600, 0.82, 580000);
        // the profile photo also goes in small, for the contact card visitors save from the site
        const th = kind === 'avatar' ? await shrinkImage(f, 256, 0.8, 60000).catch(() => null) : null;
        const r = await call('sphoto', { body: { h: s.handle, kind, mime: im.mime, data: im.data, ...(th ? { thumb: th.data } : null) } });
        setS((v) => ({ ...v, photos: r.photos, avatar: r.avatar })); setSite({ ...site, ...r });
      } catch (e) { show(msg(e)); break; }
    }
  };
  const del = async (mid) => { try { const r = await call('sphdel', { body: { h: s.handle, mid } }); setS((v) => ({ ...v, photos: r.photos, avatar: r.avatar })); } catch (e) { show(msg(e)); } };
  const link = location.origin + '/s/' + s.handle;
  const biz = s.type !== 'me';
  const svc = s.services || [];
  const setSvc = (i, p) => upd({ services: svc.map((x, j) => (j === i ? { ...x, ...p } : x)) });
  return (
    <div className="ms-ed">
      <div className="ms-form">
        <div className="panel ms-status">
          <div><b dir="ltr">{location.host}/s/{s.handle}</b><small className="dim"><SiteStatus s={s} /></small></div>
          <div className="chips">
            <a className="btn btn--ghost btn--sm" href={'/s/' + s.handle} target="_blank" rel="noopener"><Icon n="eye" size={16} />افتح الموقع</a>
            {s.status === 'live' && <button type="button" className="btn btn--ghost btn--sm" onClick={async () => { await copyText(link); show('اتنسخ اللينك'); }}><Icon n="copy" size={16} />انسخ اللينك</button>}
            {s.status === 'live' && <button type="button" className="btn btn--ghost btn--sm" onClick={() => setQr(true)}><Icon n="qr" size={16} />كارت QR</button>}
          </div>
        </div>
        {qr && <QrCard s={view} show={show} onClose={() => setQr(false)} />}
        <Renew s={s} show={show} onDone={(r) => { setS(r); setSite(r); }} />
        <div className="chips ms-tabs">{[['edit', 'عدّل موقعك'], ['stats', 'الزيارات والرسايل']].map(([k, l]) => <button key={k} type="button" className="chip" aria-pressed={tab === k} onClick={() => setTab(k)}>{l}</button>)}</div>
        {tab === 'stats' ? <Inbox s={s} /> : (
          <>
            <div className="panel">
              <h3 className="ms-h">الأساسيات</h3>
              <div className="chips">{[['biz', 'موقع لشغلك'], ['me', 'موقع شخصي']].map(([k, l]) => <button key={k} type="button" className="chip" aria-pressed={s.type === k} onClick={() => upd({ type: k })}>{l}</button>)}</div>
              <div className="cr-fields ak-fields">
                <label className="field">{biz ? 'اسم الشغل' : 'اسمك'}<input className="input" value={s.name || ''} onChange={(e) => upd({ name: e.target.value })} placeholder={biz ? 'حلويات نور' : 'عمر للتصوير'} /></label>
                <label className="field">رقم واتساب (بكود البلد لو برّه مصر)<input className="input" dir="ltr" value={s.phone || ''} onChange={(e) => upd({ phone: e.target.value })} placeholder="01xxxxxxxxx / +9665xxxxxxxx" /></label>
                <label className="field cr-wide">نبذة قصيرة<textarea className="textarea" rows="2" maxLength={400} value={s.bio || ''} onChange={(e) => upd({ bio: e.target.value })} placeholder="تورت وحلويات بيتي في مدينة نصر. الأوردرات قبلها بيومين." /></label>
                <label className="field cr-wide">{biz ? 'عن الشغل' : 'عنّي'} (اختياري)<textarea className="textarea" rows="3" maxLength={1500} value={s.about || ''} onChange={(e) => upd({ about: e.target.value })} /></label>
              </div>
              <p className="cr-label">الشكل</p>
              <div className="ms-themes">{SITE_THEMES.map((t) => <button key={t.id} type="button" className={'ms-theme' + (s.theme === t.id ? ' on' : '')} aria-pressed={s.theme === t.id} onClick={() => upd({ theme: t.id })}><i style={{ background: t.hero }}><em style={{ background: t.acc }} /></i>{t.ar}</button>)}</div>
              <p className="cr-label">لغة الموقع</p>
              <div className="chips">{[['ar', 'عربي'], ['en', 'English']].map(([k, l]) => <button key={k} type="button" className="chip" aria-pressed={(s.lang || 'ar') === k} onClick={() => upd({ lang: k })}>{l}</button>)}</div>
            </div>
            <div className="panel">
              <h3 className="ms-h">الصور</h3>
              <div className="ms-photos">
                <button type="button" className="ms-av" onClick={() => avRef.current.click()} aria-label="صورة البروفايل">{s.avatar ? <img src={photoUrl(s.avatar)} alt="" /> : <Icon n="camera" size={22} />}<small>صورة البروفايل</small></button>
                {(s.photos || []).map((mid) => <span key={mid} className="db-gal__i"><img src={photoUrl(mid)} alt="" loading="lazy" /><button type="button" aria-label="شيل الصورة" onClick={() => del(mid)}><Icon n="close" size={14} /></button></span>)}
                {(s.photos || []).length < 12 && <button type="button" className="ms-add" onClick={() => ref.current.click()}><Icon n="plus" size={22} /><small>صور شغلك</small></button>}
              </div>
              <input ref={avRef} type="file" accept="image/*" hidden onChange={(e) => { up(e.target.files, 'avatar'); e.target.value = ''; }} />
              <input ref={ref} type="file" accept="image/*" multiple hidden onChange={(e) => { up(e.target.files, 'photo'); e.target.value = ''; }} />
              <p className="dim ms-hint">لحد 12 صورة. الصور بتترفع على طول.</p>
            </div>
            <div className="panel">
              <h3 className="ms-h">فيديوهاتك من تيك توك وإنستجرام ويوتيوب</h3>
              <p className="dim ms-hint">افتح الفيديو، ودوس «مشاركة» ثم «نسخ الرابط»، والزقه هنا. كل فيديو في سطر. الفيديو بيشتغل جوه موقعك.</p>
              <textarea className="textarea" dir="ltr" rows="4" value={vtext} onChange={(e) => { setVtext(e.target.value); setDirty(true); }} placeholder={'https://www.tiktok.com/@noor/video/...\nhttps://www.instagram.com/reel/...'} />
              {vids.length > 0 && <p className="dim ms-hint">{vids.filter((u) => embedOf(u)).length} فيديو هيشتغل جوه الموقع{vids.some((u) => !embedOf(u)) ? '، والباقي هيظهر كلينك' : ''}.</p>}
            </div>
            <div className="panel">
              <h3 className="ms-h">حساباتك</h3>
              <div className="cr-fields ak-fields">{LINKS.map(([k, ar]) => <label key={k} className="field">{ar}<input className="input" dir="ltr" value={(s.links && s.links[k]) || ''} onChange={(e) => upd({ links: { ...(s.links || {}), [k]: e.target.value } })} placeholder={k === 'website' ? 'example.com' : '@username'} /></label>)}</div>
            </div>
            {biz && (
              <div className="panel">
                <h3 className="ms-h">خدماتك وأسعارك</h3>
                {svc.map((x, i) => (
                  <div key={i} className="ms-svc">
                    <input className="input" value={x.t} placeholder="الخدمة" aria-label="الخدمة" onChange={(e) => setSvc(i, { t: e.target.value })} />
                    <input className="input" value={x.p} placeholder="السعر" aria-label="السعر" onChange={(e) => setSvc(i, { p: e.target.value })} />
                    <button type="button" className="ak-x-btn" aria-label="امسح الخدمة" onClick={() => upd({ services: svc.filter((_, j) => j !== i) })}><Icon n="trash" size={16} /></button>
                    <input className="input ms-svc__d" value={x.d || ''} placeholder="وصف قصير (اختياري)" aria-label="الوصف" onChange={(e) => setSvc(i, { d: e.target.value })} />
                  </div>
                ))}
                <button type="button" className="btn btn--ghost btn--sm" onClick={() => upd({ services: [...svc, { t: '', p: '', d: '' }] })}><Icon n="plus" size={16} />ضيف خدمة</button>
                {svc.some((x) => x.t) && <p className="dim ms-hint">زوّارك يقدروا يختاروا كذا خدمة بالعدد ويبعتولك الطلب كله في رسالة واتساب واحدة. اكتب السعر رقم واحد (زي 250 ج.م) عشان الإجمالي يتحسب لوحده.</p>}
                <div className="cr-fields ak-fields">
                  <label className="field">المواعيد<input className="input" value={s.hours || ''} onChange={(e) => upd({ hours: e.target.value })} placeholder="كل يوم من 12 الظهر لـ 10 بالليل" /></label>
                  <label className="field">العنوان<input className="input" value={s.address || ''} onChange={(e) => upd({ address: e.target.value })} /></label>
                  <label className="field cr-wide">لينك الخريطة (اختياري)<input className="input" dir="ltr" value={s.map || ''} onChange={(e) => upd({ map: e.target.value })} /></label>
                </div>
              </div>
            )}
            {['draft', 'rejected'].includes(s.status) && <Pay s={s} show={show} onDone={(r) => { setS(r); setSite(r); }} />}
          </>
        )}
      </div>
      <div className="ms-pv">
        <div className="ms-phone"><SiteView s={view} preview /></div>
      </div>
      {dirty && tab === 'edit' && <div className="ms-savebar"><span>فيه تعديلات لسه متحفظتش</span><button type="button" className="btn btn--gold btn--sm" disabled={busy} onClick={save}>{busy ? 'بنحفظ…' : 'احفظ'}</button></div>}
    </div>
  );
}

function App() {
  const [state, setState] = useState(getTok() ? 'loading' : 'out');
  const [sites, setSites] = useState([]);
  const [cur, setCur] = useState('');
  const [adding, setAdding] = useState(false);
  const [toast, show] = useToast();
  const load = async () => {
    try { const r = await call('smine'); setSites(r.sites); setCur((c) => c || (r.sites[0] && r.sites[0].handle) || ''); setState('in'); }
    catch (e) { setTok(''); setState('out'); }
  };
  useEffect(() => { if (state === 'loading') load(); }, [state]);
  const site = sites.find((x) => x.handle === cur);
  const out = () => { call('logout', { body: {} }).catch(() => {}); setTok(''); setState('out'); setSites([]); setCur(''); };
  return (
    <Page current="/sites" help={false}>
      <section className="section ms">
        <div className="wrap">
          <div className="ms-top">
            <div><h1 className="h2" style={{ margin: 0 }}>موقعي</h1><p className="dim" style={{ margin: '6px 0 0' }}>ابني موقعك بصورك وفيديوهاتك، وشوفه وانت بتعدّل.</p></div>
            {state === 'in' && <button type="button" className="ak-link" onClick={out}>اخرج</button>}
          </div>
          {state === 'loading' && <p className="dim">بنحمّل…</p>}
          {state === 'out' && <Auth onIn={() => setState('loading')} />}
          {state === 'in' && (
            <>
              {(sites.length > 1 || (sites.length > 0 && sites.length < 3)) && (
                <div className="chips ms-sites">{sites.map((x) => <button key={x.handle} type="button" className="chip" aria-pressed={!adding && cur === x.handle} onClick={() => { setAdding(false); setCur(x.handle); }}>{x.name || x.handle}</button>)}{sites.length < 3 && <button type="button" className="chip" aria-pressed={adding} onClick={() => setAdding(true)}><Icon n="plus" size={14} />موقع جديد</button>}</div>
              )}
              {(!sites.length || adding) ? <NewSite show={show} onMade={(s) => { setSites((v) => [...v, s]); setCur(s.handle); setAdding(false); }} /> : site && <Editor key={site.handle} site={site} show={show} setSite={(s) => setSites((v) => v.map((x) => (x.handle === s.handle ? { ...x, ...s } : x)))} />}
            </>
          )}
        </div>
      </section>
      {toast}
    </Page>
  );
}

createRoot(document.getElementById('app')).render(<App />);
