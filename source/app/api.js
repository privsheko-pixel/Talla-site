// Talla API client, site config and ad pixels (Meta + TikTok).

export class ApiError extends Error { constructor(msg, status) { super(msg); this.status = status; } }

export async function api(a, { method = 'GET', q = {}, body, admin } = {}) {
  const u = new URL('/api/t', location.origin);
  u.searchParams.set('a', a);
  for (const [k, v] of Object.entries(q)) if (v !== undefined && v !== null && v !== '') u.searchParams.set(k, v);
  const headers = {};
  if (body) headers['Content-Type'] = 'application/json';
  if (admin) headers.Authorization = 'Bearer ' + admin;
  let r;
  try {
    r = await fetch(u, { method: body ? 'POST' : method, headers, body: body ? JSON.stringify(body) : undefined });
  } catch (e) { throw new ApiError('network', 0); }
  let j = null;
  try { j = await r.json(); } catch (e) { /* not json */ }
  if (!r.ok) throw new ApiError((j && j.error) || 'http ' + r.status, r.status);
  return j;
}

export const errText = (e) => {
  const s = e && e.status;
  if (!s) return 'النت فصل. اتأكد من الاتصال وجرّب تاني.';
  if (s === 503) return 'السيرفر لسه بيتجهز. جرّب كمان شوية.';
  if (s === 413) return 'الملف كبير شوية. جرّب صورة أصغر.';
  if (s === 429) return 'استنى دقيقة وجرّب تاني.';
  if (s === 403) return 'مفتاح الدخول مش صح.';
  if (s === 404) return 'مش لاقيين الدعوة دي.';
  return 'حصلت مشكلة. جرّب تاني.';
};

/* ---------- site config (payment numbers, pixels) ---------- */
export const PAY_DEFAULT = { instapay: '01090858139', vf: '01090858139', name: 'طلّة' };
let cfgP = null;
export function getConfig() {
  if (!cfgP) cfgP = api('config').catch(() => ({})).then((c) => ({ ...c, pay: { ...PAY_DEFAULT, ...((c && c.pay) || {}) } }));
  return cfgP;
}

/* ---------- pixels ---------- */
let pixelsOn = false;
export async function initPixels() {
  if (pixelsOn || typeof window === 'undefined') return;
  pixelsOn = true;
  const c = await getConfig();
  try {
    if (c.meta && /^\d{6,20}$/.test(c.meta) && !window.fbq) {
      /* eslint-disable */
      !function (f, b, e, v, n, t, s) { if (f.fbq) return; n = f.fbq = function () { n.callMethod ? n.callMethod.apply(n, arguments) : n.queue.push(arguments); }; if (!f._fbq) f._fbq = n; n.push = n; n.loaded = !0; n.version = '2.0'; n.queue = []; t = b.createElement(e); t.async = !0; t.src = v; s = b.getElementsByTagName(e)[0]; s.parentNode.insertBefore(t, s); }(window, document, 'script', 'https://connect.facebook.net/en_US/fbevents.js');
      window.fbq('init', c.meta);
      window.fbq('track', 'PageView');
    }
    if (c.tiktok && /^[A-Z0-9]{8,30}$/i.test(c.tiktok) && !window.ttq) {
      !function (w, d, t) {
        w.TiktokAnalyticsObject = t; var ttq = w[t] = w[t] || []; ttq.methods = ['page', 'track', 'identify', 'instances', 'debug', 'on', 'off', 'once', 'ready', 'alias', 'group', 'enableCookie', 'disableCookie', 'holdConsent', 'revokeConsent', 'grantConsent']; ttq.setAndDefer = function (t, e) { t[e] = function () { t.push([e].concat(Array.prototype.slice.call(arguments, 0))); }; }; for (var i = 0; i < ttq.methods.length; i++) ttq.setAndDefer(ttq, ttq.methods[i]); ttq.instance = function (t) { for (var e = ttq._i[t] || [], n = 0; n < ttq.methods.length; n++) ttq.setAndDefer(e, ttq.methods[n]); return e; }; ttq.load = function (e, n) { var r = 'https://analytics.tiktok.com/i18n/pixel/events.js'; ttq._i = ttq._i || {}; ttq._i[e] = []; ttq._i[e]._u = r; ttq._t = ttq._t || {}; ttq._t[e] = +new Date(); ttq._o = ttq._o || {}; ttq._o[e] = n || {}; n = d.createElement('script'); n.type = 'text/javascript'; n.async = !0; n.src = r + '?sdkid=' + e + '&lib=' + t; e = d.getElementsByTagName('script')[0]; e.parentNode.insertBefore(n, e); };
        ttq.load(c.tiktok); ttq.page();
      }(window, document, 'ttq');
      /* eslint-enable */
    }
  } catch (e) { /* never break the page for analytics */ }
}

const META_EV = { view: 'ViewContent', start: 'InitiateCheckout', payinfo: 'AddPaymentInfo', purchase: 'Purchase', lead: 'Lead', contact: 'Contact', signup: 'CompleteRegistration' };
const TT_EV = { view: 'ViewContent', start: 'InitiateCheckout', payinfo: 'AddPaymentInfo', purchase: 'CompletePayment', lead: 'SubmitForm', contact: 'Contact', signup: 'CompleteRegistration' };
export function track(ev, params = {}) {
  try { if (window.fbq) window.fbq('track', META_EV[ev] || ev, params); } catch (e) { /* ignore */ }
  try { if (window.ttq) window.ttq.track(TT_EV[ev] || ev, params); } catch (e) { /* ignore */ }
}

/* ---------- images ---------- */
// Shrink a photo before upload: returns { mime, data (base64, no prefix), url (data URL) }
export function shrinkImage(file, max = 1600, quality = 0.8, maxB64 = 520000) {
  return new Promise((resolve, reject) => {
    const img = new Image();
    const src = URL.createObjectURL(file);
    img.onload = () => {
      let w = img.naturalWidth; let h = img.naturalHeight;
      const s = Math.min(1, max / Math.max(w, h));
      w = Math.round(w * s); h = Math.round(h * s);
      const c = document.createElement('canvas');
      c.width = w; c.height = h;
      c.getContext('2d').drawImage(img, 0, 0, w, h);
      URL.revokeObjectURL(src);
      let q = quality; let url = c.toDataURL('image/jpeg', q);
      while (url.length > maxB64 + 30 && q > 0.4) { q -= 0.1; url = c.toDataURL('image/jpeg', q); }
      if (url.length > maxB64 + 30) {
        const c2 = document.createElement('canvas'); c2.width = Math.round(w * 0.7); c2.height = Math.round(h * 0.7);
        c2.getContext('2d').drawImage(c, 0, 0, c2.width, c2.height); url = c2.toDataURL('image/jpeg', 0.7);
      }
      resolve({ mime: 'image/jpeg', data: url.split(',')[1], url });
    };
    img.onerror = () => { URL.revokeObjectURL(src); reject(new Error('image')); };
    img.src = src;
  });
}

export const blobToB64 = (blob) => new Promise((res, rej) => { const r = new FileReader(); r.onload = () => res(String(r.result).split(',')[1]); r.onerror = rej; r.readAsDataURL(blob); });

/* ---------- partner codes: ?ref=CODE on any page, kept for 30 days ---------- */
const REF_KEY = 'talla.ref';
const refCode = (v) => String(v || '').toUpperCase().replace(/[^A-Z0-9]/g, '').slice(0, 16);
export function saveRef(code) { try { const c = refCode(code); if (c.length >= 3) localStorage.setItem(REF_KEY, JSON.stringify({ c, at: Date.now() })); } catch (e) { /* storage blocked */ } }
export function clearRef() { try { localStorage.removeItem(REF_KEY); } catch (e) { /* ignore */ } }
export function savedRef() {
  try { const x = JSON.parse(localStorage.getItem(REF_KEY) || 'null'); return x && Date.now() - x.at < 30 * 864e5 ? x.c : ''; } catch (e) { return ''; }
}
export function captureRef() {
  try { const r = new URLSearchParams(location.search).get('ref'); if (r) saveRef(r); } catch (e) { /* ignore */ }
}

/* ---------- visits and funnel steps, for the admin dashboard ---------- */
function visitorId() {
  try { let v = localStorage.getItem('talla.vid'); if (!v) { v = Math.random().toString(36).slice(2) + Date.now().toString(36); localStorage.setItem('talla.vid', v); } return v; } catch (e) { return 'x'; }
}
function landingSource() {
  try {
    const kept = sessionStorage.getItem('talla.src');
    if (kept) return kept;
    const q = new URLSearchParams(location.search);
    let s = q.get('utm_source') || q.get('src') || '';
    if (!s && q.get('fbclid')) s = 'facebook';
    if (!s && q.get('ttclid')) s = 'tiktok';
    if (!s && q.get('gclid')) s = 'google';
    if (!s && q.get('ref')) s = 'partner';
    if (!s && document.referrer) {
      const h = new URL(document.referrer).hostname.replace(/^(www|m|l|lm)\./, '');
      if (h && h !== location.hostname) s = /instagram/.test(h) ? 'instagram' : /facebook|fb\.com/.test(h) ? 'facebook' : /tiktok/.test(h) ? 'tiktok' : /google/.test(h) ? 'google' : /whatsapp|wa\.me/.test(h) ? 'whatsapp' : /snapchat/.test(h) ? 'snapchat' : /t\.co$|twitter|x\.com/.test(h) ? 'x' : h;
    }
    s = (s || 'direct').toLowerCase().slice(0, 24);
    sessionStorage.setItem('talla.src', s);
    return s;
  } catch (e) { return 'direct'; }
}
export function hit(e = 'view') {
  try {
    if (navigator.webdriver) return;
    const body = JSON.stringify({ e, p: location.pathname, v: visitorId(), s: landingSource(), r: savedRef() });
    if (navigator.sendBeacon && navigator.sendBeacon('/api/t?a=hit', new Blob([body], { type: 'application/json' }))) return;
    fetch('/api/t?a=hit', { method: 'POST', body, headers: { 'Content-Type': 'application/json' }, keepalive: true }).catch(() => {});
  } catch (err) { /* never block the page */ }
}
