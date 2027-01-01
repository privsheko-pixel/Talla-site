// Talla backend: one Vercel Node function, no dependencies.
// Storage: Upstash Redis over its REST API (env KV_REST_API_URL / KV_REST_API_TOKEN,
// set automatically when the Upstash integration is connected to the Vercel project).
//
//   /api/t?a=<action>
//
// Public:  health, inv, rsvp, gift, giftoff (a guest takes back their own gift reservation), media, album, m, gate
// Host:    submit, host, save, news (a new date, a postponement or a cancellation), mdel, giftrel (free a reserved gift),
//          checkin (host key or door key), door,
//          hpushq, hpush, hpushdel, hpushtest (alerts on the hosts' own devices), hman (their home-screen app),
//          famnew, famoff, famset («أسامي من أهلكم»: links for relatives to add their own guests, and the names they sent)
// Family:  famget, famadd, famdel (a relative with a link from the hosts: their own names only)
// Admin:   orders, proof, decide, work (where the team stands on each paid add-on), stats, analytics, ainv, aedit, adel, users, useradd, userdel,
//          partnerput, partnerdel, payout, dzput, dzdel, setconfig, adminconfig,
//          pushkey, pushsub, pushdel, pushtest (order alerts on the team's own devices)
//          (Authorization: Bearer <session token from login/setup, or the admin key>)
// Accounts: setup (admin key + email + password), login, me, logout, passwd; partners: pstats
// Visits:  hit (page views and funnel steps); designs, dzimg (public)

const crypto = require('crypto');

const DB_URL = (process.env.KV_REST_API_URL || process.env.UPSTASH_REDIS_REST_URL || '').replace(/\/$/, '');
const DB_TOKEN = process.env.KV_REST_API_TOKEN || process.env.UPSTASH_REDIS_REST_TOKEN || '';
const sha = (s) => crypto.createHash('sha256').update(String(s)).digest('hex');
const ADMIN_HASH = process.env.ADMIN_KEY ? sha(process.env.ADMIN_KEY) : '1b8822a68b2dd0ea5c18317b2d4303927c1efbf147224ee1a705bd98139edd95';

const DAY = 86400;
const MAX_DATA = 80000; // invitation content JSON
const MAX_PROOF = 1400000; // screenshot data URL
const MAX_MEDIA = 600000; // one photo / voice note, base64
const MAX_ALBUM = 600;
const SRC = ['wa', 'ig', 'tt', 'fb', 'sms', 'qr', 'link', 'x', 'st', 'pc'];   // pc: the printed paper cards

class HttpError extends Error { constructor(code, msg) { super(msg); this.code = code; } }
const fail = (code, msg) => { throw new HttpError(code, msg); };

async function db(cmd) {
  if (!DB_URL) fail(503, 'db');
  const r = await fetch(DB_URL, { method: 'POST', headers: { Authorization: 'Bearer ' + DB_TOKEN, 'Content-Type': 'application/json' }, body: JSON.stringify(cmd) });
  const j = await r.json().catch(() => ({ error: 'bad db reply' }));
  if (j.error) throw new Error('db: ' + j.error);
  return j.result;
}
async function dbp(cmds) {
  if (!cmds.length) return [];
  if (!DB_URL) fail(503, 'db');
  const r = await fetch(DB_URL + '/pipeline', { method: 'POST', headers: { Authorization: 'Bearer ' + DB_TOKEN, 'Content-Type': 'application/json' }, body: JSON.stringify(cmds) });
  const j = await r.json().catch(() => null);
  if (!Array.isArray(j)) throw new Error('db: bad pipeline reply');
  return j.map((x) => (x && 'result' in x ? x.result : null));
}
const asObj = (v) => {
  if (!v) return {};
  if (Array.isArray(v)) { const o = {}; for (let i = 0; i + 1 < v.length; i += 2) o[v[i]] = v[i + 1]; return o; }
  return v;
};
const jparse = (s, d = null) => { try { return s == null ? d : JSON.parse(s); } catch (e) { return d; } };
const rid = (n, abc = 'abcdefghijkmnpqrstuvwxyz23456789') => { const b = crypto.randomBytes(n); let s = ''; for (let i = 0; i < n; i++) s += abc[b[i] % abc.length]; return s; };
const str = (v, max = 200) => (typeof v === 'string' ? v : v == null ? '' : String(v)).slice(0, max);
const pint = (v, lo, hi) => Math.min(hi, Math.max(lo, Math.round(Number(v) || 0)));
const pcode = (v) => str(v, 24).toUpperCase().replace(/[^A-Z0-9]/g, '').slice(0, 16);
const partnerOf = (cfg, code) => { const c = pcode(code); return c ? (cfg.partners || []).find((x) => x.on !== false && x.code === c) || null : null; };
async function promoOf(cfg, code) {
  const c = pcode(code);
  const pr = c ? (cfg.promos || []).find((x) => x.on !== false && x.code === c) : null;
  if (!pr) return null;
  if (pr.until && Date.parse(pr.until + 'T23:59:59+02:00') < Date.now()) return null;
  if (pr.max) { const used = Number(await db(['GET', 't:pu:' + c])) || 0; if (used >= pr.max) return null; }
  return pr;
}
const cairoDay = (t = Date.now()) => new Date(t + 2 * 3600e3).toISOString().slice(0, 10);
const lastDays = (n) => { const out = []; for (let i = n - 1; i >= 0; i--) out.push(cairoDay(Date.now() - i * DAY * 1000)); return out; };
const OCCS = ['wedding', 'engage', 'katb', 'henna', 'sebou', 'bday', 'grad', 'gather'];
const color = (v, d = '#3A3128') => (/^#[0-9a-fA-F]{6}$/.test(v || '') ? v : d);
const emailOf = (v) => { const e = str(v, 200).trim().toLowerCase(); if (!/^[^\s@]{1,64}@[^\s@]{1,190}\.[^\s@]{2,24}$/.test(e)) fail(400, 'email'); return e; };
const hashPw = (pw, salt) => crypto.scryptSync(String(pw), salt, 32).toString('hex');
const pubUser = (u) => ({ email: u.email, name: u.name || '', role: u.role, code: u.code || '', created: u.created || null, last: u.last || null, off: !!u.off });

const K = {
  inv: (id) => 't:inv:' + id,
  proof: (id) => 't:proof:' + id,
  mproof: (id, n) => 't:mproof:' + id + ':' + n, // transfer screenshot for add-ons bought after payment
  guests: (id) => 't:g:' + id, // public: gid -> {n, t, m}
  hostGuests: (id) => 't:hd:' + id, // private full guest list
  rsvp: (id) => 't:rsvp:' + id,
  opens: (id) => 't:open:' + id,
  openAt: (id) => 't:openat:' + id,
  checkin: (id) => 't:ci:' + id,
  album: (id) => 't:al:' + id,
  gallery: (id) => 't:gal:' + id,
  hpush: (id) => 't:hp:' + id, // the hosts' own devices that get this invitation's alerts
  albumMeta: (id) => 't:mm:' + id,
  media: (mid) => 't:m:' + mid,
  gifts: (id) => 't:gf:' + id,
  fam: (id) => 't:hx:' + id, // «أسامي من أهلكم»: names the hosts' relatives sent from their links, waiting to be added
  song: (id, i) => 't:song:' + id + ':' + i,
  songMeta: (id) => 't:songm:' + id,
  orders: 't:orders',
  config: 't:cfg',
  user: (email) => 't:usr:' + email,
  users: 't:users',
  designs: 't:dz',
  dzimg: (id, sm) => 't:dzimg:' + id + (sm ? ':s' : ''),
  promoUses: (code) => 't:pu:' + code,
  payouts: (code) => 't:pout:' + code
};

async function loadInv(id) {
  if (!/^[a-z0-9]{4,16}$/.test(id || '')) fail(404, 'not found');
  const inv = jparse(await db(['GET', K.inv(id)]));
  if (!inv) fail(404, 'not found');
  return inv;
}
const saveInv = (inv) => db(['SET', K.inv(inv.id), JSON.stringify(inv)]);
function hostOk(inv, key) { if (!key || sha(key) !== inv.hk) fail(403, 'wrong key'); }
function doorOk(inv, key) { if (!key || (sha(key) !== inv.hk && sha(key) !== inv.dk)) fail(403, 'wrong key'); }
const ABC62 = 'ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnpqrstuvwxyz23456789';
const bearer = (req) => { const h = String(req.headers.authorization || ''); return h.startsWith('Bearer ') ? h.slice(7).trim() : ''; };
async function sessionUser(req) {
  const tok = bearer(req);
  if (!tok) return null;
  if (sha(tok) === ADMIN_HASH) return { email: '', name: 'المالك', role: 'owner', viaKey: true };
  if (!/^[A-Za-z0-9]{30,60}$/.test(tok)) return null;
  const email = await db(['GET', 't:ses:' + sha(tok)]);
  if (!email) return null;
  const u = jparse(await db(['GET', K.user(email)]));
  return u && !u.off ? u : null;
}
async function adminOk(req, ownerOnly) {
  const u = await sessionUser(req);
  if (!u || !(u.role === 'owner' || (!ownerOnly && u.role === 'staff'))) fail(403, 'wrong admin key');
  return u;
}

async function limit(req, action, max) {
  const ip = String(req.headers['x-forwarded-for'] || req.headers['x-real-ip'] || 'ip').split(',')[0].trim();
  const k = `t:rl:${action}:${ip}:${Math.floor(Date.now() / 60000)}`;
  const [n] = await dbp([['INCR', k], ['EXPIRE', k, 120]]);
  if (n > max) fail(429, 'slow down');
}

// questions the hosts ask their guests in the RSVP: up to 4, each with up to 6 choices (no choices = a written answer)
const line1 = (v, max) => (typeof v === 'string' || typeof v === 'number' ? String(v).replace(/\s+/g, ' ').trim().slice(0, max) : '');
function cleanAsks(list) {
  const out = [];
  for (const a of Array.isArray(list) ? list.slice(0, 20) : []) {
    const id = a && /^[a-z0-9]{1,12}$/.test(a.id) ? a.id : '';
    const q = line1(a && a.q, 120);
    if (!id || !q || out.length >= 4 || out.some((x) => x.id === id)) continue;
    out.push({ id, q, o: [...new Set((Array.isArray(a.o) ? a.o : []).slice(0, 20).map((x) => line1(x, 60)).filter(Boolean))].slice(0, 6) });
  }
  return out;
}
// a guest's answers: only to questions this invitation asks, and for a choice only one of its options
function cleanAnswers(inv, a, s) {
  const out = {};
  if (s === 'no' || !a || typeof a !== 'object') return out;
  for (const q of cleanAsks((inv.data || {}).asks)) {
    const v = Object.prototype.hasOwnProperty.call(a, q.id) ? line1(a[q.id], 160) : '';
    if (v && (!q.o.length || q.o.includes(v))) out[q.id] = v;
  }
  return out;
}

// a link guests open from the invitation: a plain web link only (no javascript:, data: or markup)
const webLink = (v) => { const s = typeof v === 'string' ? v.trim() : ''; return s.length <= 400 && /^https?:\/\/[^\s<>"'`]+\.[^\s<>"'`]+$/i.test(s) ? s : ''; };
// a phone guests call: + (first only) and digits, Arabic digits read as digits, 5 to 15 of them (+20 010… is +20 10…)
function telOf(v) {
  const s = (typeof v === 'string' || typeof v === 'number' ? String(v) : '').replace(/[٠-٩]/g, (c) => String(c.charCodeAt(0) - 0x660)).replace(/[۰-۹]/g, (c) => String(c.charCodeAt(0) - 0x6f0)).trim();
  const d = s.replace(/\D/g, '');
  return d.length >= 5 && d.length <= 15 ? ((/^\(?\+/.test(s) ? '+' : '') + d).replace(/^(\+|00)200(?=1[0125]\d{8}$)/, (m, a) => a + '20') : '';
}
// «جايين من بعيد؟»: up to 4 places to stay for guests from out of town (a name, a short note, a booking or map link, a
// phone; a place with no name is dropped) and a few lines on getting there (the bus, parking, the nearest station)
function cleanStay(list) {
  const out = [];
  for (const x of Array.isArray(list) ? list.slice(0, 20) : []) {
    const name = line1(x && x.name, 80);
    if (!name) continue;
    out.push({ name, note: line1(x.note, 160), link: webLink(x.link), phone: telOf(x.phone) });
    if (out.length >= 4) break;
  }
  return out;
}
const cleanRide = (v) => (typeof v === 'string' ? v.replace(/\r\n?/g, '\n').replace(/[^\S\n]+/g, ' ').replace(/ ?\n ?/g, '\n').replace(/\n{3,}/g, '\n\n').trim().slice(0, 500) : '');
// «ألوان الحفلة»: up to 4 colours guests are asked to wear and up to 2 nobody should, each a #RRGGBB colour with a short
// Arabic and English name ({ c, n, e }); a colour counts once (the wear list wins), and nothing is kept when both are empty
function cleanColors(v) {
  if (!v || typeof v !== 'object') return null;
  const seen = new Set();
  const list = (a, max) => {
    const out = [];
    for (const x of Array.isArray(a) ? a.slice(0, 20) : []) {
      const c = x && typeof x.c === 'string' && /^#[0-9A-Fa-f]{6}$/.test(x.c.trim()) ? x.c.trim().toUpperCase() : '';
      if (!c || seen.has(c)) continue;
      seen.add(c);
      out.push({ c, n: line1(x.n, 24), e: line1(x.e, 24) });
      if (out.length >= max) break;
    }
    return out;
  };
  const wear = list(v.wear, 4);
  const avoid = list(v.avoid, 2);
  return wear.length || avoid.length ? { wear, avoid } : null;
}

function cleanData(d) {
  if (!d || typeof d !== 'object') fail(400, 'no data');
  const keep = ['occ', 'n1', 'n2', 'design', 'opener', 'still', 'music', 'songV', 'font', 'hijri', 'hideBride', 'date', 'time', 'venue', 'address', 'map', 'stream', 'stay', 'ride', 'message', 'hosts', 'program', 'story', 'lang', 'faq', 'asks', 'gifts', 'cash', 'contact', 'dress', 'colors', 'album', 'rsvpBy', 'line', 'lineEn', 'split'];
  const out = {};
  for (const k of keep) if (d[k] !== undefined) out[k] = d[k];
  if (out.asks !== undefined) out.asks = cleanAsks(out.asks);
  // guests open the live stream link, so only a plain web link is kept
  if (out.stream !== undefined) out.stream = webLink(String(out.stream || ''));
  // and they open the places' links and call their numbers
  if (out.stay !== undefined) out.stay = cleanStay(out.stay);
  if (out.ride !== undefined) out.ride = cleanRide(out.ride);
  if (out.colors !== undefined) { const c = cleanColors(out.colors); if (c) out.colors = c; else delete out.colors; }
  const s = JSON.stringify(out);
  if (s.length > MAX_DATA) fail(413, 'too big');
  return out;
}
// Change of plans: a new date or place, a postponement or a cancellation the hosts tell their guests about.
// inv.news = { k, at, n, note, was, from }: k is moved, wait (postponed, no date yet) or off (cancelled); was is the plan
// guests knew; from is the notice a new date replaces (wait or off). inv.prev = { at, was } is a date or place edited without
// telling anyone yet, so «دعواتي» can ask about it.
function planOf(d) {
  const p = (x) => ({ date: str(x.date, 10), time: str(x.time, 5), venue: str(x.venue, 120).trim(), address: str(x.address, 160).trim() });
  return { ...p(d || {}), ...(d && d.split ? { split: p(d.split) } : null) };
}
const samePlan = (a, b) => JSON.stringify(a) === JSON.stringify(b);
function setNews(inv, x) {
  inv.nn = (inv.nn || 0) + 1;
  inv.news = { k: x.k, at: Date.now(), n: inv.nn, note: str(x.note, 240).trim(), was: x.was, ...(x.from ? { from: x.from } : null) };
  inv.prev = null;
}
// an edit to a live invitation. A moved date or place waits for the hosts to announce it; a new date for a postponed or
// cancelled event is news by itself.
function trackMove(inv, next) {
  const was = planOf(inv.data);
  const now = planOf(next);
  if (samePlan(was, now)) return;
  const cur = inv.news;
  if (cur && cur.k !== 'moved') {
    const when = (p) => [p.date, p.time, p.split && p.split.date, p.split && p.split.time].join();
    if (when(was) !== when(now)) setNews(inv, { k: 'moved', was: cur.was, from: cur.k });
    return;
  }
  const first = inv.prev ? inv.prev.was : was;
  inv.prev = samePlan(first, now) ? null : { at: Date.now(), was: first };
}
function summary(inv) {
  const d = inv.data || {};
  return { id: inv.id, status: inv.st, note: inv.note || '', created: inv.created, paidAt: inv.paidAt || null, auto: !!inv.auto, occ: d.occ, n1: d.n1, n2: d.n2, date: d.date, time: d.time, venue: d.venue, lang: d.lang, design: d.design, pay: inv.pay || null, extras: inv.extras || [], news: inv.news || null, work: inv.work || {} };
}
// add-ons: chosen at checkout (pay.addons) or bought later from «دعواتي» (extras). A later purchase counts once it's
// approved, or right away when automatic activation is on (the admin can still refuse it after checking the transfer).
const ADDON_IDS = ['vip', 'custom', 'video', 'domain'];
const ADDON_AR = { vip: 'فريق VIP', custom: 'تصميم مخصوص', video: 'فيديو الستوري', domain: 'لينك باسمكم' };
const extraOn = (x) => x.st === 'ok' || (x.st === 'pending' && x.auto);
const ownedAddons = (inv) => [...new Set([...(((inv.pay || {}).addons) || []), ...(inv.extras || []).filter(extraOn).flatMap((x) => x.ids || [])])];
// the hand work behind each add-on they own (the calls, the design, the video, the link):
// inv.work = { <add-on>: { st: todo | doing | done, at, by, note } }, no entry = not started yet. The hosts see it without
// who on the team updated it.
const WORK_ST = ['todo', 'doing', 'done'];
// 8 hours after the last party started (Cairo time), like «دعواتي»: news that an add-on is ready comes too late to matter
function eventOver(inv) {
  const d = inv.data || {};
  if (!d.date || (inv.news && inv.news.k !== 'moved')) return false;
  const parts = [[d.date, d.time], ...(d.split && d.split.date ? [[d.split.date, d.split.time || d.time]] : [])];
  const t = parts.map(([dt, tm]) => Date.parse(`${dt}T${/^\d\d:\d\d$/.test(tm || '') ? tm : '20:00'}:00+02:00`)).filter((n) => !Number.isNaN(n));
  return t.length > 0 && Date.now() > Math.max(...t) + 8 * 36e5;
}
function hostWork(inv) {
  const owned = ownedAddons(inv);
  const out = {};
  for (const k of ADDON_IDS) { const w = (inv.work || {})[k]; if (w && owned.includes(k)) out[k] = { st: w.st, at: w.at, note: w.note || '' }; }
  return out;
}
function whoOf(inv) {
  const d0 = inv.data || {};
  const two = ['wedding', 'engage', 'katb'].includes(d0.occ) && d0.n2 && !d0.hideBride;
  return `${OCC_AR[d0.occ] || 'دعوة'} ${d0.hideBride && d0.n2 ? d0.n2 : d0.n1 || ''}${two ? ' و' + d0.n2 : ''}`.trim();
}
function geo(req) {
  const h = req.headers;
  let city = '';
  try { city = decodeURIComponent(String(h['x-vercel-ip-city'] || '')); } catch (e) { city = String(h['x-vercel-ip-city'] || ''); }
  const cc = String(h['x-vercel-ip-country'] || '');
  const lat = parseFloat(h['x-vercel-ip-latitude']);
  const lon = parseFloat(h['x-vercel-ip-longitude']);
  if (!city && !cc) return '';
  return [city.replace(/\|/g, ' ').slice(0, 40) || '?', cc.slice(0, 3), isFinite(lat) ? lat.toFixed(1) : '', isFinite(lon) ? lon.toFixed(1) : ''].join('|');
}

// ------------------------------------------------------------------ actions
const A = {};

A.health = async () => {
  if (!DB_URL) return { ok: true, db: false };
  try { const p = await db(['PING']); return { ok: true, db: p === 'PONG' }; } catch (e) { return { ok: true, db: false, error: String(e.message || e) }; }
};

// host submits an invitation with the transfer screenshot (creates it on first submit)
A.submit = async (req, q, b) => {
  await limit(req, 'submit', 12);
  const data = cleanData(b.inv);
  const pay = b.pay || {};
  const p = {
    method: ['vf', 'intl'].includes(pay.method) ? pay.method : 'instapay', payer: str(pay.payer, 80), phone: str(pay.phone, 30),
    amount: Math.max(0, Math.round(Number(pay.amount) || 0)), cur: str(pay.cur || 'EGP', 4), addons: Array.isArray(pay.addons) ? pay.addons.slice(0, 12).map((x) => str(x, 20)) : [], at: Date.now()
  };
  const cfg = jparse(await db(['GET', K.config]), {}) || {};
  const partner = pay.ref ? partnerOf(cfg, pay.ref) : null;
  const promo = !partner && pay.ref ? await promoOf(cfg, pay.ref) : null;
  if (partner) { p.ref = partner.code; p.disc = partner.disc; p.comm = partner.comm; p.kind = 'partner'; }
  else if (promo) { p.ref = promo.code; p.disc = promo.disc; p.comm = 0; p.kind = 'promo'; }
  p.country = str(req.headers['x-vercel-ip-country'], 2).toUpperCase();
  p.base = Math.max(0, Math.round((Number(pay.base) || 0) * 100) / 100);
  const proof = typeof b.proof === 'string' ? b.proof : '';
  if (!/^data:image\/(png|jpe?g|webp|heic|heif);base64,/.test(proof) || proof.length > MAX_PROOF) fail(400, 'proof');
  const now = Date.now();
  let inv; let key = null; let dk = null;
  if (b.id) {
    inv = await loadInv(b.id);
    hostOk(inv, b.key);
    inv.data = data; inv.pay = p; inv.updated = now;
    if (inv.st !== 'live') { inv.st = 'pending'; inv.note = ''; }
  } else {
    key = rid(22, 'ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnpqrstuvwxyz23456789');
    dk = rid(10);
    let id = '';
    for (let i = 0; i < 6 && !id; i++) {
      const c = rid(7);
      const ok = await db(['SET', K.inv(c), JSON.stringify({ id: c }), 'NX']);
      if (ok) id = c;
    }
    if (!id) fail(500, 'id');
    inv = { id, hk: sha(key), dk: sha(dk), st: 'pending', note: '', created: now, updated: now, data, pay: p };
  }
  const autoNow = !!(cfg.auto && inv.st === 'pending');
  if (autoNow) { inv.st = 'live'; inv.paidAt = now; inv.auto = true; }
  const extra = promo && !b.id ? [['INCR', K.promoUses(promo.code)]] : [];
  await dbp([
    ['SET', K.inv(inv.id), JSON.stringify(inv)],
    ['SET', K.proof(inv.id), proof, 'EX', 200 * DAY],
    ['ZADD', K.orders, now, inv.id],
    ...extra
  ]);
  const who = whoOf(inv);
  await notifyStaff({
    title: autoNow ? 'طلب جديد واتفعّل تلقائي' : b.id ? 'صورة تحويل جديدة' : 'طلب جديد مستني مراجعة',
    body: `${who} · ${moneyAr(p.amount, p.cur)} ${PAY_AR[p.method] || ''}${p.ref ? ' · كود ' + p.ref : ''}`.trim(),
    url: '/admin#orders', tag: 'o-' + inv.id
  });
  return { id: inv.id, key, dk, status: inv.st };
};

// the host buys add-ons for an invitation that's already live, with a transfer screenshot like any order
A.more = async (req, q, b) => {
  await limit(req, 'submit', 12);
  const inv = await loadInv(b.id);
  hostOk(inv, b.key);
  if (inv.st !== 'live') fail(409, 'not live');
  const extras = inv.extras || [];
  // already owned, or waiting for its transfer to be checked: not on sale again
  const taken = new Set([...ownedAddons(inv), ...extras.filter((x) => x.st === 'pending').flatMap((x) => x.ids || [])]);
  const ids = [...new Set((Array.isArray(b.ids) ? b.ids : []).map((x) => str(x, 20)))].filter((x) => ADDON_IDS.includes(x) && !taken.has(x));
  if (!ids.length) fail(400, 'addons');
  const proof = typeof b.proof === 'string' ? b.proof : '';
  if (!/^data:image\/(png|jpe?g|webp|heic|heif);base64,/.test(proof) || proof.length > MAX_PROOF) fail(400, 'proof');
  const pay = b.pay || {};
  const cfg = jparse(await db(['GET', K.config]), {}) || {};
  const now = Date.now();
  const n = extras.reduce((m, x) => Math.max(m, x.n || 0), 0) + 1;
  const x = {
    n, ids, at: now, st: 'pending', auto: !!cfg.auto, note: '',
    method: ['vf', 'intl'].includes(pay.method) ? pay.method : 'instapay', payer: str(pay.payer, 80), phone: str(pay.phone, 30),
    amount: Math.max(0, Math.round((Number(pay.amount) || 0) * 100) / 100), cur: str(pay.cur || 'EGP', 4), country: str(req.headers['x-vercel-ip-country'], 2).toUpperCase()
  };
  // finished purchases beyond the last 20 drop off; anything still waiting is always kept
  const open_ = extras.filter((e) => e.st === 'pending');
  const done = extras.filter((e) => e.st !== 'pending');
  inv.extras = [...done.slice(-Math.max(0, 19 - open_.length)), ...open_, x].sort((a2, b2) => a2.n - b2.n);
  inv.updated = now;
  await dbp([
    ['SET', K.inv(inv.id), JSON.stringify(inv)],
    ['SET', K.mproof(inv.id, n), proof, 'EX', 200 * DAY],
    ['ZADD', K.orders, now, inv.id]
  ]);
  await notifyStaff({
    title: x.auto ? 'خدمة زيادة اتفعّلت تلقائي' : 'طلب خدمة زيادة مستني مراجعة',
    body: `${whoOf(inv)} · ${ids.map((i) => ADDON_AR[i]).join(' و')} · ${moneyAr(x.amount, x.cur)} ${PAY_AR[x.method] || ''}`.trim(),
    url: '/admin#orders', tag: 'm-' + inv.id + '-' + n
  });
  return { ...summary(inv), work: hostWork(inv) };
};

// public invitation for guests
A.inv = async (req, q) => {
  const inv = await loadInv(q.id);
  if (inv.st !== 'live') return { status: inv.st, design: (inv.data || {}).design || 'velvet' };
  const gid = str(q.g, 24);
  const cmds = [['HGETALL', K.gifts(inv.id)]];
  if (gid) cmds.push(['HGET', K.guests(inv.id), gid], ['HGET', K.rsvp(inv.id), gid]);
  const [giftsRaw, gRaw, rRaw] = await dbp(cmds);
  const gifts = {};
  for (const k of Object.keys(asObj(giftsRaw))) gifts[k] = true;
  const guest = gid && gRaw ? { gid, ...jparse(gRaw, {}) } : null;
  if (q.p !== '1') {
    const src = SRC.includes(q.s) ? q.s : 'link';
    const ops = [['HINCRBY', K.opens(inv.id), 'all', 1], ['HINCRBY', K.opens(inv.id), 's:' + src, 1]];
    const g = geo(req);
    if (g) ops.push(['HINCRBY', K.opens(inv.id), 'c:' + g, 1]);
    if (guest) ops.push(['HINCRBY', K.opens(inv.id), 'g:' + gid, 1], ['HSETNX', K.openAt(inv.id), gid, Date.now()]);
    dbp(ops).catch(() => {});
  }
  const gallery = (await db(['LRANGE', K.gallery(inv.id), 0, 11])) || [];
  // a postponed or cancelled event has no date until the hosts set one
  const news = inv.news || null;
  const data = news && news.k !== 'moved' ? { ...inv.data, date: '', time: '', ...(inv.data.split ? { split: { ...inv.data.split, date: '', time: '' } } : null) } : inv.data;
  return { status: 'live', id: inv.id, data, news, guest, gifts, mine: rRaw ? jparse(rRaw) : null, gallery };
};

A.rsvp = async (req, q, b) => {
  await limit(req, 'rsvp', 30);
  const inv = await loadInv(b.id);
  if (inv.st !== 'live') fail(409, 'not live');
  // the plan changed while this guest had the page open (v = the notice their page knows): they answer again, knowing it
  if ((inv.news && inv.news.k === 'off') || (b.v !== undefined && (Number(b.v) || 0) !== ((inv.news && inv.news.at) || 0))) fail(409, 'news');
  const s = ['yes', 'no', 'maybe'].includes(b.s) ? b.s : fail(400, 'status');
  const name = str(b.name, 60).trim();
  let gid = str(b.gid, 24);
  if (gid) { const ok = await db(['HEXISTS', K.guests(inv.id), gid]); if (!ok) gid = ''; }
  if (!gid && !name) fail(400, 'name');
  const field = gid || 'x:' + sha(name.toLowerCase()).slice(0, 12);
  const r = { n: name, s, c: s === 'yes' ? Math.min(20, Math.max(1, parseInt(b.c, 10) || 1)) : 0, note: str(b.note, 400), at: Date.now(), gid: gid || null };
  const ans = cleanAnswers(inv, b.a, s);
  if (Object.keys(ans).length) r.a = ans;
  const [oldRaw, , devs, gRaw] = await dbp([['HGET', K.rsvp(inv.id), field], ['HSET', K.rsvp(inv.id), field, JSON.stringify(r)], ['HGETALL', K.hpush(inv.id)], gid ? ['HGET', K.guests(inv.id), gid] : ['PING']]);
  // the hosts' phones hear about a new reply or a real change, not about the same answer sent twice
  const old = jparse(oldRaw);
  const same = old && old.s === r.s && old.c === r.c && (old.note || '') === r.note && JSON.stringify(old.a || {}) === JSON.stringify(ans);
  // except after a change of plans, when "still coming" is what they're waiting for
  const again = !!(old && inv.news && inv.news.k === 'moved' && (old.at || 0) < inv.news.at);
  if ((!same || again) && Object.keys(asObj(devs)).length) await hostsHear(inv, { kind: 'rsvp', r, old, again, who: (gid && (jparse(gRaw) || {}).n) || name }, devs);
  return { ok: true, at: r.at };
};

// The gift list: a guest reserves a gift so nobody else brings the same one. The reservation keeps who made it (and
// their guest id when they came from their own link) and a private token, handed only to the browser that reserved,
// that lets that guest take it back. The hosts hear about both, and can free a gift themselves from «دعواتي».
const giftName = (inv, id) => str((((inv.data && inv.data.gifts) || []).find((g) => g.id === id) || {}).name, 80);
// what the hosts see of each reservation: who, when and which guest (never the guest's token)
function hostGifts(raw) {
  const out = {};
  for (const [id, v] of Object.entries(asObj(raw))) {
    const x = jparse(v, {}) || {};
    out[id] = { by: x.by || '', at: Number(x.at) || 0, ...(x.gid ? { gid: x.gid } : null) };
  }
  return out;
}
A.gift = async (req, q, b) => {
  await limit(req, 'gift', 20);
  const inv = await loadInv(b.id);
  if (inv.st !== 'live') fail(409, 'not live');
  const gifts = (inv.data && inv.data.gifts) || [];
  const gift = str(b.gift, 24);
  if (!gifts.some((g) => g.id === gift)) fail(404, 'gift');
  const name = str(b.name, 60).trim();
  let gid = str(b.gid, 24);
  if (gid && !(await db(['HEXISTS', K.guests(inv.id), gid]))) gid = '';
  const k = crypto.randomBytes(12).toString('hex');
  const ok = await db(['HSETNX', K.gifts(inv.id), gift, JSON.stringify({ by: name, at: Date.now(), gid: gid || undefined, k })]);
  if (ok) await hostsHear(inv, { kind: 'gift', who: name, gift: giftName(inv, gift) });
  return ok ? { ok: true, taken: false, k } : { ok: false, taken: true };
};
// the guest who reserved changes their mind (only with the token their browser got when they reserved)
A.giftoff = async (req, q, b) => {
  await limit(req, 'gift', 20);
  const inv = await loadInv(b.id);
  if (inv.st !== 'live') fail(409, 'not live');
  const gift = str(b.gift, 24);
  const cur = jparse(await db(['HGET', K.gifts(inv.id), gift]));
  if (!cur) return { ok: true };
  const k = str(b.k, 40);
  if (!cur.k || !k || sha(cur.k) !== sha(k)) fail(403, 'not yours');
  await db(['HDEL', K.gifts(inv.id), gift]);
  await hostsHear(inv, { kind: 'giftoff', who: cur.by, gift: giftName(inv, gift) });
  return { ok: true };
};
// the hosts free a reserved gift (the guest changed their mind by phone, or reserved by mistake)
A.giftrel = async (req, q, b) => {
  const inv = await loadInv(b.id);
  hostOk(inv, b.key);
  await db(['HDEL', K.gifts(inv.id), str(b.gift, 24)]);
  return { ok: true, gifts: hostGifts(await db(['HGETALL', K.gifts(inv.id)])) };
};

A.media = async (req, q, b) => {
  await limit(req, 'media', 40);
  const inv = await loadInv(b.id);
  if (inv.st !== 'live') fail(409, 'not live');
  if (b.kind === 'w') {
    const text = str(b.text, 300).trim();
    const by = str(b.by, 60).trim();
    if (!text || !by) fail(400, 'text');
    const n0 = await db(['LLEN', K.album(inv.id)]);
    if (n0 >= MAX_ALBUM) fail(409, 'album full');
    const mid = inv.id + rid(8);
    const [, , devs] = await dbp([['HSET', K.albumMeta(inv.id), mid, JSON.stringify({ k: 'w', by, at: Date.now(), text })], ['LPUSH', K.album(inv.id), mid], ['HGETALL', K.hpush(inv.id)]]);
    if (Object.keys(asObj(devs)).length) await hostsHear(inv, { kind: 'wish', who: by, text }, devs);
    return { mid };
  }
  const kind = b.kind === 'v' ? 'v' : 'p';
  const mime = str(b.mime, 40);
  if (kind === 'p' && !/^image\/(jpeg|png|webp)$/.test(mime)) fail(400, 'mime');
  if (kind === 'v' && !/^audio\/(webm|mp4|mpeg|ogg|aac|x-m4a)/.test(mime)) fail(400, 'mime');
  const data = typeof b.data === 'string' ? b.data : '';
  if (!data || data.length > MAX_MEDIA || !/^[A-Za-z0-9+/=]+$/.test(data.slice(0, 200))) fail(413, 'size');
  const n = await db(['LLEN', K.album(inv.id)]);
  if (n >= MAX_ALBUM) fail(409, 'album full');
  const mid = inv.id + rid(8);
  const meta = { k: kind, by: str(b.by, 60), at: Date.now(), dur: Math.min(120, Math.max(0, Number(b.dur) || 0)) };
  const [, , , devs] = await dbp([
    ['SET', K.media(mid), JSON.stringify({ mime, d: data }), 'EX', 400 * DAY],
    ['HSET', K.albumMeta(inv.id), mid, JSON.stringify(meta)],
    ['LPUSH', K.album(inv.id), mid],
    ['HGETALL', K.hpush(inv.id)]
  ]);
  // a guest uploading a dozen photos is one alert, not twelve
  if (Object.keys(asObj(devs)).length && (await db(['SET', 't:hpq:' + inv.id + ':' + kind + sha(meta.by).slice(0, 10), '1', 'EX', 600, 'NX']))) await hostsHear(inv, { kind: kind === 'v' ? 'voice' : 'photo', who: meta.by }, devs);
  return { mid };
};

// the hosts' own photos, shown inside the invitation
const MAX_GALLERY = 12;
A.gput = async (req, q, b) => {
  await limit(req, 'media', 40);
  const inv = await loadInv(b.id);
  hostOk(inv, b.key);
  const mime = str(b.mime, 40);
  if (!/^image\/(jpeg|png|webp)$/.test(mime)) fail(400, 'mime');
  const data = typeof b.data === 'string' ? b.data : '';
  if (!data || data.length > MAX_MEDIA || !/^[A-Za-z0-9+/=]+$/.test(data.slice(0, 200))) fail(413, 'size');
  const n = await db(['LLEN', K.gallery(inv.id)]);
  if (n >= MAX_GALLERY) fail(409, 'gallery full');
  const mid = inv.id + rid(8);
  await dbp([['SET', K.media(mid), JSON.stringify({ mime, d: data }), 'EX', 500 * DAY], ['RPUSH', K.gallery(inv.id), mid]]);
  return { mid, gallery: (await db(['LRANGE', K.gallery(inv.id), 0, 11])) || [] };
};
A.gdel = async (req, q, b) => {
  const inv = await loadInv(b.id);
  hostOk(inv, b.key);
  const mid = str(b.mid, 40);
  await dbp([['LREM', K.gallery(inv.id), 0, mid], ['DEL', K.media(mid)]]);
  return { gallery: (await db(['LRANGE', K.gallery(inv.id), 0, 11])) || [] };
};

A.album = async (req, q) => {
  const inv = await loadInv(q.id);
  if (inv.st !== 'live') return { items: [] };
  // the guest page shows the newest 300; the hosts' album tab asks for all of it, to keep everything
  const ids = (await db(['LRANGE', K.album(inv.id), 0, q.all ? MAX_ALBUM - 1 : 299])) || [];
  if (!ids.length) return { items: [] };
  const metas = await db(['HMGET', K.albumMeta(inv.id), ...ids]);
  return { items: ids.map((mid, i) => ({ mid, ...jparse(metas[i], {}) })).filter((x) => x.k) };
};

A.m = async (req, q, b, res) => {
  const mid = str(q.mid, 40);
  if (!/^[a-z0-9]+$/.test(mid)) fail(404, 'nf');
  const m = jparse(await db(['GET', K.media(mid)]));
  if (!m) fail(404, 'nf');
  const buf = Buffer.from(m.d, 'base64');
  res.setHeader('Content-Type', m.mime);
  res.setHeader('Cache-Control', 'public, max-age=31536000, s-maxage=31536000, immutable');
  res.status(200).send(buf);
  return undefined;
};

// what a guest's entry code shows (door page) when opened without a door key
A.gate = async (req, q) => {
  const inv = await loadInv(q.id);
  const gid = str(q.g, 24);
  const [gRaw, rRaw] = await dbp([['HGET', K.guests(inv.id), gid], ['HGET', K.rsvp(inv.id), gid]]);
  const g = jparse(gRaw);
  if (!g) fail(404, 'guest');
  const r = jparse(rRaw);
  return { name: g.n, table: g.t || '', count: r && r.s === 'yes' ? r.c : 0, occ: (inv.data || {}).occ, n1: (inv.data || {}).n1, n2: (inv.data || {}).n2 };
};

// guest page HTML with the invitation's own title and preview image (for WhatsApp / social previews)
const esc = (v) => String(v || '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const OCC_AR = { wedding: 'فرح', engage: 'خطوبة', katb: 'كتب كتاب', henna: 'حنّة', sebou: 'سبوع', bday: 'عيد ميلاد', grad: 'تخرّج', gather: 'لمّة' };
let PAGE = null;
A.page = async (req, q, b, res) => {
  const host = String(req.headers['x-forwarded-host'] || req.headers.host || '');
  const proto = String(req.headers['x-forwarded-proto'] || 'https').split(',')[0];
  const origin = proto + '://' + host;
  if (!PAGE) {
    try { PAGE = require('fs').readFileSync(require('path').join(process.cwd(), 'i.html'), 'utf8'); } catch (e) { PAGE = null; }
    if (!PAGE) { const r = await fetch(origin + '/i.html'); PAGE = await r.text(); }
  }
  let html = PAGE;
  try {
    const inv = await loadInv(str(q.id, 16));
    if (inv.st === 'live' && inv.data) {
      const d = inv.data;
      const two = ['wedding', 'engage', 'katb'].includes(d.occ) && !d.hideBride && d.n2;
      const title = `${OCC_AR[d.occ] || 'دعوة'} ${d.hideBride && d.n2 ? d.n2 : d.n1 || ''}${two ? ' و' + d.n2 : ''}`.trim();
      let guestName = '';
      if (q.g) { const g = jparse(await db(['HGET', K.guests(inv.id), str(q.g, 24)])); if (g) guestName = g.n; }
      const nk = inv.news ? inv.news.k : '';
      const plan = [d.date, d.venue].filter(Boolean).join(' · ');
      const desc = (guestName ? `دعوة خاصة لـ ${guestName}. ` : '') + (nk === 'off' ? 'المناسبة اتلغت.' : nk === 'wait' ? 'الميعاد اتأجل، والميعاد الجديد هيتبلّغ قريب.' : nk === 'moved' ? `تحديث: ${plan} — افتح الدعوة وأكّد حضورك من جديد.` : plan + ' — افتح الدعوة وأكّد حضورك.');
      const img = `${origin}/assets/art/${/^[a-z_]+$/.test(d.design || '') ? d.design : 'velvet'}-sm.jpg`;
      html = html
        .replace(/<title>[^<]*<\/title>/, `<title>${esc(title)} | طلّة</title>`)
        .replace(/(<meta property="og:title" content=")[^"]*/, `$1${esc(title)}`)
        .replace(/(<meta property="og:description" content=")[^"]*/, `$1${esc(desc)}`)
        .replace(/(<meta name="description" content=")[^"]*/, `$1${esc(desc)}`)
        .replace(/(<meta property="og:image" content=")[^"]*/, `$1${img}`)
        .replace(/(<meta property="og:image:width" content=")[^"]*/, '$1450')
        .replace(/(<meta property="og:image:height" content=")[^"]*/, '$1800');
    }
  } catch (e) { /* fall back to the plain page */ }
  res.setHeader('Content-Type', 'text/html; charset=utf-8');
  res.setHeader('Cache-Control', 'public, max-age=0, s-maxage=60, stale-while-revalidate=600');
  res.status(200).send(html);
  return undefined;
};

// a customer checks a partner code before paying
A.ref = async (req, q) => {
  await limit(req, 'ref', 40);
  const cfg = jparse(await db(['GET', K.config]), {}) || {};
  const p = partnerOf(cfg, q.code);
  if (p) return { ok: true, code: p.code, name: p.name, disc: p.disc, kind: 'partner' };
  const pr = await promoOf(cfg, q.code);
  return pr ? { ok: true, code: pr.code, name: pr.note || 'كود خصم', disc: pr.disc, kind: 'promo' } : { ok: false };
};

// the full settings for the admin page, partners included
A.adminconfig = async (req) => {
  await adminOk(req);
  return jparse(await db(['GET', K.config]), {}) || {};
};

// site settings the owner edits from /admin (payment numbers, ad pixels)
A.config = async (req, q, b, res) => {
  const c = jparse(await db(['GET', K.config]), {}) || {};
  res.setHeader('Cache-Control', 'public, max-age=60, s-maxage=120, stale-while-revalidate=600');
  return { meta: c.meta || '', tiktok: c.tiktok || '', pay: c.pay || null, wa: !!(process.env.WA_TOKEN && process.env.WA_PHONE_ID && process.env.WA_TEMPLATE) };
};

// official WhatsApp Business (Cloud API) sending, active once WA_TOKEN, WA_PHONE_ID and WA_TEMPLATE are set.
// Template body variables: {{1}} guest name, {{2}} occasion title, {{3}} personal link.
const waTo = (p) => { let d = String(p || '').replace(/[^\d+]/g, ''); if (d.startsWith('+')) d = d.slice(1); if (d.startsWith('00')) d = d.slice(2); if (d.startsWith('0')) d = '20' + d.slice(1); return d; };
A.wasend = async (req, q, b) => {
  const token = process.env.WA_TOKEN; const phoneId = process.env.WA_PHONE_ID; const tpl = process.env.WA_TEMPLATE;
  if (!token || !phoneId || !tpl) fail(501, 'wa off');
  const inv = await loadInv(b.id);
  hostOk(inv, b.key);
  if (inv.st !== 'live') fail(409, 'not live');
  if (inv.news && inv.news.k !== 'moved') fail(409, 'on hold');     // postponed or cancelled: no invitations go out
  const guests = jparse(await db(['GET', K.hostGuests(inv.id)]), []) || [];
  const want = new Set((Array.isArray(b.gids) ? b.gids : []).slice(0, 20));
  const host = String(req.headers['x-forwarded-host'] || req.headers.host || '');
  const d = inv.data || {};
  const two = ['wedding', 'engage', 'katb'].includes(d.occ) && !d.hideBride && d.n2;
  const title = `${OCC_AR[d.occ] || 'دعوة'} ${d.hideBride && d.n2 ? d.n2 : d.n1 || ''}${two ? ' و' + d.n2 : ''}`.trim();
  const sent = [];
  for (const g of guests) {
    if (!want.has(g.id) || !g.phone) continue;
    const link = `https://${host}/i/${inv.id}?g=${g.id}&s=wa`;
    try {
      const r = await fetch(`https://graph.facebook.com/v21.0/${phoneId}/messages`, {
        method: 'POST', headers: { Authorization: 'Bearer ' + token, 'Content-Type': 'application/json' },
        body: JSON.stringify({ messaging_product: 'whatsapp', to: waTo(g.phone), type: 'template', template: { name: tpl, language: { code: process.env.WA_LANG || 'ar' }, components: [{ type: 'body', parameters: [{ type: 'text', text: g.name }, { type: 'text', text: title }, { type: 'text', text: link }] }] } })
      });
      sent.push({ gid: g.id, ok: r.ok });
    } catch (e) { sent.push({ gid: g.id, ok: false }); }
  }
  return { sent };
};

// the hosts' own song, stored in chunks
A.song = async (req, q, b, res) => {
  const id = str(q.id, 16);
  const meta = jparse(await db(['GET', K.songMeta(id)]));
  if (!meta || !meta.n) fail(404, 'nf');
  const parts = await dbp(Array.from({ length: meta.n }, (_, i) => ['GET', K.song(id, i)]));
  if (parts.some((x) => !x)) fail(404, 'nf');
  const buf = Buffer.from(parts.join(''), 'base64');
  res.setHeader('Content-Type', meta.mime || 'audio/mpeg');
  res.setHeader('Cache-Control', 'public, max-age=86400, s-maxage=31536000');
  res.status(200).send(buf);
  return undefined;
};

// ------------------------------------------------------------------ host
A.songput = async (req, q, b) => {
  const inv = await loadInv(b.id);
  hostOk(inv, b.key);
  const i = parseInt(b.i, 10); const n = parseInt(b.n, 10);
  if (!(n > 0 && n <= 9 && i >= 0 && i < n)) fail(400, 'chunk');
  const data = typeof b.data === 'string' ? b.data : '';
  if (!data || data.length > 620000) fail(413, 'size');
  const ops = [['SET', K.song(inv.id, i), data, 'EX', 400 * DAY]];
  if (i === n - 1) {
    const mime = /^audio\/(mpeg|mp3|mp4|aac|x-m4a|ogg|wav|webm)$/.test(String(b.mime)) ? String(b.mime) : 'audio/mpeg';
    ops.push(['SET', K.songMeta(inv.id), JSON.stringify({ n, mime, v: Date.now() }), 'EX', 400 * DAY]);
  }
  await dbp(ops);
  return { ok: true, v: i === n - 1 ? Date.now() : null };
};

A.host = async (req, q) => {
  const inv = await loadInv(q.id);
  hostOk(inv, q.key);
  const id = inv.id;
  const [hd, rs, op, oa, ci, gf, al, gal] = await dbp([
    ['GET', K.hostGuests(id)], ['HGETALL', K.rsvp(id)], ['HGETALL', K.opens(id)], ['HGETALL', K.openAt(id)],
    ['HGETALL', K.checkin(id)], ['HGETALL', K.gifts(id)], ['LLEN', K.album(id)], ['LRANGE', K.gallery(id), 0, 11]
  ]);
  const rsvps = {};
  for (const [k, v] of Object.entries(asObj(rs))) rsvps[k] = jparse(v, {});
  const gifts = hostGifts(gf);
  const opens = {};
  for (const [k, v] of Object.entries(asObj(op))) opens[k] = Number(v) || 0;
  const checkins = {};
  for (const [k, v] of Object.entries(asObj(ci))) checkins[k] = Number(v) || 0;
  const openAt = {};
  for (const [k, v] of Object.entries(asObj(oa))) openAt[k] = Number(v) || 0;
  const fam = famHost(inv, (inv.helpers || []).length ? await db(['HGETALL', K.fam(id)]) : []);
  return { ...summary(inv), work: hostWork(inv), data: inv.data, prev: inv.prev || null, guests: jparse(hd, null), seating: inv.seating || null, rsvps, opens, openAt, checkins, gifts, albumCount: Number(al) || 0, gallery: gal || [], fam };
};

// the hosts tell their guests about a change of plans. k: moved (with the new date or place in `to`, or the edit already saved),
// wait, off, clear (take the notice down; a postponed or cancelled event is back on) or skip (an edit nobody needs to hear about)
const NEWS_AR = { moved: 'ميعاد أو مكان مناسبة اتغيّر', wait: 'مناسبة اتأجلت', off: 'مناسبة اتلغت' };
A.news = async (req, q, b) => {
  await limit(req, 'news', 30);
  const inv = await loadInv(b.id);
  hostOk(inv, b.key);
  if (inv.st !== 'live') fail(409, 'not live');
  const d = inv.data || {};
  const cur = inv.news || null;
  const back = !!(cur && cur.k !== 'moved');
  const was = back ? cur.was : inv.prev ? inv.prev.was : planOf(d);
  const was0 = cur ? cur.at : 0;
  if (b.k === 'skip') inv.prev = null;
  else if (b.k === 'clear') { inv.news = null; inv.prev = null; }
  else if (b.k === 'wait' || b.k === 'off') {
    if (cur && cur.k === b.k) cur.note = str(b.note, 240).trim(); // the same notice again: only the hosts' words change
    else setNews(inv, { k: b.k, note: b.note, was });
  } else if (b.k === 'moved') {
    const put = (x, to) => {
      const o = { ...x };
      if (/^\d{4}-\d{2}-\d{2}$/.test(to.date || '')) o.date = to.date;
      if (/^(\d{2}:\d{2})?$/.test(to.time === undefined ? '-' : to.time)) o.time = to.time;
      for (const [f, max] of [['venue', 120], ['address', 160], ['map', 400]]) if (typeof to[f] === 'string') o[f] = to[f].trim().slice(0, max);
      return o;
    };
    const to = b.to && typeof b.to === 'object' ? b.to : {};
    const next = put(d, to);
    if (d.split && to.split && typeof to.split === 'object') next.split = put(d.split, to.split);
    if (!next.date) fail(400, 'date');
    if (!back && samePlan(was, planOf(next))) {
      if (!cur) fail(400, 'same');
      cur.note = str(b.note, 240).trim();
      inv.data = cleanData(next); // the map link may still be new
    } else {
      inv.data = cleanData(next);
      setNews(inv, { k: 'moved', note: b.note, was, from: back ? cur.k : '' });
    }
  } else fail(400, 'kind');
  inv.updated = Date.now();
  await saveInv(inv);
  // our own team has work with this date on it: guests to call, a design or a video to redo
  const svc = ownedAddons(inv).filter((x) => ['vip', 'custom', 'video'].includes(x));
  if (svc.length && inv.news && inv.news.at !== was0) {
    const n = inv.data || {};
    await notifyStaff({ title: NEWS_AR[inv.news.k], body: `${whoOf(inv)}${inv.news.k === 'moved' ? ' · ' + [n.date, n.time, n.venue].filter(Boolean).join(' ') : ''} · عندهم ${svc.map((i) => ADDON_AR[i]).join(' و')}`, url: '/admin#orders', tag: 'n-' + inv.id });
  }
  return { news: inv.news || null, prev: inv.prev || null, data: inv.data };
};

A.save = async (req, q, b) => {
  const inv = await loadInv(b.id);
  hostOk(inv, b.key);
  const ops = [];
  let dirty = false;
  if (b.inv) {
    const next = cleanData(b.inv);
    // after activation the names and occasion stay as paid for; date, place and everything else can change
    if (inv.st === 'live' && inv.data) { next.n1 = inv.data.n1; next.n2 = inv.data.n2; next.occ = inv.data.occ; trackMove(inv, next); }
    inv.data = next; inv.updated = Date.now(); dirty = true;
  }
  // the host's seating plan settings (chairs per table, empty tables); only the host ever sees these.
  // A device with older settings (a second phone that hasn't refreshed yet) doesn't overwrite newer ones.
  const olderSeating = b.seating && inv.seating && Number(b.seating.at) > 0 && Number(b.seating.at) < (inv.seating.at || 0);
  if (b.seating && typeof b.seating === 'object' && !olderSeating) {
    const sp = b.seating;
    const cap = {};
    for (const [k, v] of Object.entries(sp.cap && typeof sp.cap === 'object' ? sp.cap : {}).slice(0, 300)) {
      const n = parseInt(v, 10);
      if (str(k, 12) && n > 0) cap[str(k, 12)] = Math.min(60, n);
    }
    inv.seating = {
      per: Math.min(30, Math.max(1, parseInt(sp.per, 10) || 10)), cap,
      extra: (Array.isArray(sp.extra) ? sp.extra : []).slice(0, 300).map((x) => str(x, 12)).filter(Boolean),
      at: Math.min(Date.now() + 6e4, Number(sp.at) || Date.now())
    };
    dirty = true;
  }
  if (dirty) ops.push(['SET', K.inv(inv.id), JSON.stringify(inv)]);
  if (Array.isArray(b.guests)) {
    const guests = b.guests.slice(0, 3000).map((g) => ({
      id: str(g.id, 24), name: str(g.name, 60), phone: str(g.phone, 30), group: str(g.group, 40), table: str(g.table, 12), max: Math.min(20, Math.max(0, parseInt(g.max, 10) || 0)), status: str(g.status, 10), count: Math.min(20, Math.max(0, parseInt(g.count, 10) || 0)), sentAt: Number(g.sentAt) || 0, party: [1, 2].includes(Number(g.party)) ? Number(g.party) : 0, thankedAt: Number(g.thankedAt) || 0, eveAt: Number(g.eveAt) || 0, liveAt: Number(g.liveAt) || 0, askAt: Number(g.askAt) || 0, newsAt: Number(g.newsAt) || 0
    })).filter((g) => g.id && g.name);
    const s = JSON.stringify(guests);
    if (s.length > 900000) fail(413, 'too many');
    ops.push(['SET', K.hostGuests(inv.id), s], ['DEL', K.guests(inv.id)]);
    if (guests.length) {
      const flat = [];
      for (const g of guests) flat.push(g.id, JSON.stringify({ n: g.name, t: g.table || undefined, m: g.max || undefined, p: g.party || undefined }));
      ops.push(['HSET', K.guests(inv.id), ...flat]);
    }
  }
  await dbp(ops);
  return { ok: true, news: inv.news || null, prev: inv.prev || null };
};

A.mdel = async (req, q, b) => {
  const inv = await loadInv(b.id);
  hostOk(inv, b.key);
  const mid = str(b.mid, 40);
  await dbp([['LREM', K.album(inv.id), 0, mid], ['HDEL', K.albumMeta(inv.id), mid], ['DEL', K.media(mid)]]);
  return { ok: true };
};

A.checkin = async (req, q, b) => {
  const inv = await loadInv(b.id);
  doorOk(inv, b.key);
  const gid = str(b.gid, 24);
  const g = jparse(await db(['HGET', K.guests(inv.id), gid]));
  if (!g) fail(404, 'guest');
  if (b.v === false) await db(['HDEL', K.checkin(inv.id), gid]);
  else await db(['HSET', K.checkin(inv.id), gid, Date.now()]);
  const r = jparse(await db(['HGET', K.rsvp(inv.id), gid]));
  return { ok: true, name: g.n, table: g.t || '', count: r && r.s === 'yes' ? r.c : 1 };
};

A.door = async (req, q) => {
  const inv = await loadInv(q.id);
  doorOk(inv, q.key);
  const [gs, rs, ci] = await dbp([['HGETALL', K.guests(inv.id)], ['HGETALL', K.rsvp(inv.id)], ['HGETALL', K.checkin(inv.id)]]);
  const r = asObj(rs);
  const c = asObj(ci);
  const guests = Object.entries(asObj(gs)).map(([gid, v]) => {
    const g = jparse(v, {}); const rr = jparse(r[gid], null);
    return { gid, n: g.n, t: g.t || '', s: rr ? rr.s : '', c: rr && rr.s === 'yes' ? rr.c : 0, ci: Number(c[gid]) || 0 };
  });
  const d = inv.data || {};
  return { occ: d.occ, n1: d.n1, n2: d.n2, date: d.date, guests };
};

// ------------------------------------------------------------------ admin
A.orders = async (req, q) => {
  await adminOk(req);
  const ids = (await db(['ZRANGE', K.orders, 0, 299, 'REV'])) || [];
  if (!ids.length) return { orders: [] };
  const raw = await db(['MGET', ...ids.map(K.inv)]);
  const orders = raw.map((x) => jparse(x)).filter((x) => x && x.st).map(summary);
  return { orders: q.st ? orders.filter((o) => o.status === q.st) : orders };
};

A.proof = async (req, q) => {
  await adminOk(req);
  const n = parseInt(q.n, 10);
  const p = await db(['GET', n > 0 ? K.mproof(str(q.id, 16), n) : K.proof(str(q.id, 16))]);
  return { proof: p || null };
};

// add-ons bought after payment: approve (or confirm an automatic one), or refuse with a reason the host sees
A.mdecide = async (req, q, b) => {
  await adminOk(req);
  const inv = await loadInv(b.id);
  const x = (inv.extras || []).find((e) => e.n === parseInt(b.n, 10));
  if (!x) fail(404, 'extra');
  const wasOn = extraOn(x);
  if (b.action === 'approve') { x.st = 'ok'; x.auto = false; x.note = ''; }
  else if (b.action === 'reject') { x.st = 'no'; x.auto = false; x.note = str(b.note, 300) || 'التحويل مش واضح، ابعت صورة تانية.'; }
  else fail(400, 'action');
  x.done = Date.now();
  await saveInv(inv);
  if (!(b.action === 'approve' && wasOn)) await hostsHear(inv, { kind: 'extra', ok: b.action === 'approve', ids: x.ids || [], note: x.note });
  return summary(inv);
};

// the team moves a paid add-on along: not started, being worked on, delivered. The note is for the hosts (left out, the
// last one stays); the hosts' phones hear when it's delivered, unless the event is already over.
A.work = async (req, q, b) => {
  const me = await adminOk(req);
  const inv = await loadInv(b.id);
  const k = str(b.k, 20);
  if (!ADDON_IDS.includes(k) || !ownedAddons(inv).includes(k)) fail(400, 'addon');
  if (!WORK_ST.includes(b.st)) fail(400, 'status');
  if (inv.st !== 'live') fail(409, 'not live');
  const was = (inv.work || {})[k] || null;
  const note = b.note == null ? (was && was.note) || '' : str(b.note, 2000).trim().slice(0, 240);
  inv.work = { ...(inv.work || {}), [k]: { st: b.st, at: Date.now(), by: str(me.name, 60) || (me.role === 'owner' ? 'المالك' : 'الفريق'), note } };
  await saveInv(inv);
  if (b.st === 'done' && !(was && was.st === 'done') && !eventOver(inv)) await hostsHear(inv, { kind: 'work', k, note });
  return summary(inv);
};

A.decide = async (req, q, b) => {
  await adminOk(req);
  const inv = await loadInv(b.id);
  const was = inv.st;
  if (b.action === 'approve') { inv.st = 'live'; inv.paidAt = inv.paidAt || Date.now(); inv.note = ''; inv.auto = false; }
  else if (b.action === 'reject') { inv.st = 'rejected'; inv.note = str(b.note, 300) || 'التحويل مش واضح، ابعت صورة تانية.'; }
  else fail(400, 'action');
  await saveInv(inv);
  if (inv.st !== was) await hostsHear(inv, { kind: 'status', was });
  return summary(inv);
};

A.setconfig = async (req, q, b) => {
  const me = await adminOk(req);
  if ((b.pay || b.auto !== undefined) && me.role !== 'owner') fail(403, 'owner only');
  const c = jparse(await db(['GET', K.config]), {}) || {};
  if (b.meta !== undefined) c.meta = str(b.meta, 30).replace(/\D/g, '');
  if (b.tiktok !== undefined) c.tiktok = str(b.tiktok, 40).replace(/[^A-Za-z0-9]/g, '');
  if (b.pay) c.pay = { instapay: str(b.pay.instapay, 60), vf: str(b.pay.vf, 20), name: str(b.pay.name, 60), intl: str(b.pay.intl, 600) };
  if (b.auto !== undefined) c.auto = !!b.auto;
  if (Array.isArray(b.promos)) {
    const seen = new Set();
    c.promos = b.promos.slice(0, 300).map((x) => ({ code: pcode(x && x.code), disc: pint(x && x.disc, 1, 60), max: pint(x && x.max, 0, 100000), until: /^\d{4}-\d{2}-\d{2}$/.test((x && x.until) || '') ? x.until : '', note: str(x && x.note, 60), on: !(x && x.on === false) }))
      .filter((x) => x.code.length >= 3 && !seen.has(x.code) && seen.add(x.code));
  }
  if (Array.isArray(b.hidden)) c.hidden = b.hidden.slice(0, 200).map((x) => str(x, 20)).filter((x) => /^[a-z0-9_]+$/.test(x));
  if (Array.isArray(b.partners)) {
    const seen = new Set();
    c.partners = b.partners.slice(0, 300).map((x) => ({ code: pcode(x && x.code), name: str(x && x.name, 60), phone: str(x && x.phone, 30), email: str(x && x.email, 200).toLowerCase(), disc: pint(x && x.disc, 0, 60), comm: pint(x && x.comm, 0, 60), on: !(x && x.on === false), since: Number(x && x.since) || Date.now() }))
      .filter((x) => x.code.length >= 3 && !seen.has(x.code) && seen.add(x.code));
  }
  await db(['SET', K.config, JSON.stringify(c)]);
  return c;
};

A.stats = async (req) => {
  await adminOk(req);
  const ids = (await db(['ZRANGE', K.orders, 0, -1])) || [];
  const raw = ids.length ? await db(['MGET', ...ids.map(K.inv)]) : [];
  const all = raw.map((x) => jparse(x)).filter((x) => x && x.st);
  const by = { pending: 0, live: 0, rejected: 0 };
  let revenue = 0;
  for (const i of all) { by[i.st] = (by[i.st] || 0) + 1; if (i.st === 'live' && i.pay && i.pay.cur === 'EGP') revenue += i.pay.amount || 0; }
  return { total: all.length, ...by, revenueEGP: revenue };
};

// ------------------------------------------------------------------ accounts (owner, team, partners)
async function startSession(u) {
  const tok = rid(40, ABC62);
  u.last = Date.now();
  await dbp([['SET', 't:ses:' + sha(tok), u.email, 'EX', 30 * DAY], ['SET', K.user(u.email), JSON.stringify(u)]]);
  return { token: tok, user: pubUser(u) };
}
// first owner account (or a reset), proven with the admin key
A.setup = async (req, q, b) => {
  await limit(req, 'login', 10);
  if (!b.key || sha(String(b.key).trim()) !== ADMIN_HASH) fail(403, 'wrong admin key');
  const email = emailOf(b.email);
  if (str(b.password, 200).length < 8) fail(400, 'password');
  const old = jparse(await db(['GET', K.user(email)])) || {};
  const salt = rid(16);
  const u = { ...old, email, name: str(b.name, 60) || old.name || 'المالك', role: 'owner', salt, ph: hashPw(b.password, salt), created: old.created || Date.now(), off: false };
  await db(['ZADD', K.users, u.created, email]);
  return startSession(u);
};
// the owner's starting password, applied once to the owner account; changing it from /admin replaces it
const OWNER = { email: 'privsheko@gmail.com', salt: '8458de4b05334f06ce71d20d36fb1845', ph: '7170dc831573e1707526aecdb9861c59ebd030027cf6a95731b51160f260381d' };
A.login = async (req, q, b) => {
  await limit(req, 'login', 12);
  const email = emailOf(b.email);
  let u = jparse(await db(['GET', K.user(email)]));
  if (email === OWNER.email && !(u && u.boot1)) {
    u = { ...(u || {}), email, name: (u && u.name) || 'المالك', role: 'owner', salt: OWNER.salt, ph: OWNER.ph, created: (u && u.created) || Date.now(), off: false, boot1: true };
    await dbp([['SET', K.user(email), JSON.stringify(u)], ['ZADD', K.users, u.created, email]]);
  }
  if (!u || !u.ph || hashPw(str(b.password, 200), u.salt) !== u.ph) fail(403, 'wrong login');
  if (u.off) fail(403, 'account off');
  return startSession(u);
};
A.me = async (req) => {
  const u = await sessionUser(req);
  if (!u) fail(403, 'login');
  return { ...pubUser(u), viaKey: !!u.viaKey };
};
A.logout = async (req) => {
  const tok = bearer(req);
  if (tok && /^[A-Za-z0-9]{30,60}$/.test(tok)) await db(['DEL', 't:ses:' + sha(tok)]);
  return { ok: true };
};
A.passwd = async (req, q, b) => {
  const u = await sessionUser(req);
  if (!u || u.viaKey) fail(403, 'login');
  if (hashPw(str(b.old, 200), u.salt) !== u.ph) fail(403, 'wrong password');
  if (str(b.password, 200).length < 8) fail(400, 'password');
  u.salt = rid(16); u.ph = hashPw(b.password, u.salt);
  await db(['SET', K.user(u.email), JSON.stringify(u)]);
  return { ok: true };
};
A.users = async (req) => {
  await adminOk(req);
  const emails = (await db(['ZRANGE', K.users, 0, -1])) || [];
  const raw = emails.length ? await db(['MGET', ...emails.map(K.user)]) : [];
  return { users: raw.map((x) => jparse(x)).filter(Boolean).map(pubUser) };
};
A.useradd = async (req, q, b) => {
  const me = await adminOk(req);
  const role = ['staff', 'partner'].includes(b.role) ? b.role : fail(400, 'role');
  if (role === 'staff' && me.role !== 'owner') fail(403, 'owner only');
  const email = emailOf(b.email);
  const u = jparse(await db(['GET', K.user(email)])) || { email, created: Date.now() };
  if (u.role === 'owner') fail(400, 'owner');
  u.name = str(b.name, 60) || u.name || email;
  u.role = role;
  if (role === 'partner') u.code = pcode(b.code) || u.code || '';
  if (b.password) { if (str(b.password, 200).length < 8) fail(400, 'password'); u.salt = rid(16); u.ph = hashPw(b.password, u.salt); }
  if (!u.ph) fail(400, 'password');
  u.off = !!b.off;
  await dbp([['SET', K.user(email), JSON.stringify(u)], ['ZADD', K.users, u.created, email]]);
  return pubUser(u);
};
A.userdel = async (req, q, b) => {
  await adminOk(req, true);
  const email = emailOf(b.email);
  const u = jparse(await db(['GET', K.user(email)]));
  if (!u || u.role === 'owner') fail(400, 'cannot');
  await dbp([['DEL', K.user(email)], ['ZREM', K.users, email]]);
  return { ok: true };
};

// a partner with a login: settings entry + account in one step
A.partnerput = async (req, q, b) => {
  await adminOk(req);
  const code = pcode(b.code);
  if (code.length < 3) fail(400, 'code');
  const c = jparse(await db(['GET', K.config]), {}) || {};
  const list = c.partners || [];
  const old = list.find((x) => x.code === code) || {};
  const row = { ...old, code, name: str(b.name, 60) || old.name || code, phone: str(b.phone, 30), email: b.email ? emailOf(b.email) : old.email || '', disc: pint(b.disc, 0, 60), comm: pint(b.comm, 0, 60), on: b.on !== false, since: old.since || Date.now() };
  c.partners = [...list.filter((x) => x.code !== code), row];
  const cmds = [['SET', K.config, JSON.stringify(c)]];
  if (row.email) {
    const u = jparse(await db(['GET', K.user(row.email)])) || { email: row.email, created: Date.now() };
    if (u.role === 'owner' || u.role === 'staff') fail(400, 'email taken');
    u.role = 'partner'; u.code = code; u.name = row.name; u.off = !row.on;
    if (b.password) { if (str(b.password, 200).length < 8) fail(400, 'password'); u.salt = rid(16); u.ph = hashPw(b.password, u.salt); }
    if (!u.ph) fail(400, 'password');
    cmds.push(['SET', K.user(row.email), JSON.stringify(u)], ['ZADD', K.users, u.created, row.email]);
  }
  await dbp(cmds);
  return row;
};
A.partnerdel = async (req, q, b) => {
  await adminOk(req);
  const code = pcode(b.code);
  const c = jparse(await db(['GET', K.config]), {}) || {};
  const row = (c.partners || []).find((x) => x.code === code);
  c.partners = (c.partners || []).filter((x) => x.code !== code);
  const cmds = [['SET', K.config, JSON.stringify(c)]];
  if (row && row.email) cmds.push(['DEL', K.user(row.email)], ['ZREM', K.users, row.email]);
  await dbp(cmds);
  return { ok: true };
};
A.payout = async (req, q, b) => {
  await adminOk(req);
  const code = pcode(b.code);
  if (!code) fail(400, 'code');
  const list = jparse(await db(['GET', K.payouts(code)]), []) || [];
  list.unshift({ amt: Math.max(0, Math.round((Number(b.amt) || 0) * 100) / 100), cur: str(b.cur || 'EGP', 4), note: str(b.note, 120), at: Date.now() });
  await db(['SET', K.payouts(code), JSON.stringify(list.slice(0, 300))]);
  return { payouts: list };
};

async function partnerReport(code, days = 30) {
  const c = jparse(await db(['GET', K.config]), {}) || {};
  const p = (c.partners || []).find((x) => x.code === code) || { code, name: code, disc: 0, comm: 0 };
  const ds = lastDays(days);
  const r = await dbp(ds.map((d) => ['HMGET', 't:ar:' + d, code, code + ':start', code + ':submit']));
  const clicks = ds.map((d, i) => ({ d, views: Number((r[i] || [])[0]) || 0, start: Number((r[i] || [])[1]) || 0 }));
  const ids = (await db(['ZRANGE', K.orders, 0, 999, 'REV'])) || [];
  const raw = ids.length ? await db(['MGET', ...ids.map(K.inv)]) : [];
  const now = Date.now();
  const orders = raw.map((x) => jparse(x)).filter((i) => i && i.pay && i.pay.ref === code).map((i) => {
    const pay = i.pay; const d = i.data || {};
    const ev = d.date ? Date.parse(d.date + 'T23:59:59+02:00') : 0;
    return { id: i.id, at: i.created, st: i.st, amount: pay.amount || 0, cur: pay.cur || 'EGP', comm: Math.round((pay.amount || 0) * (pay.comm || 0)) / 100, rate: pay.comm || 0, event: d.date || '', occ: d.occ || '', country: pay.country || '', ready: i.st === 'live' && ev > 0 && ev < now };
  });
  const payouts = jparse(await db(['GET', K.payouts(code)]), []) || [];
  return { partner: { code, name: p.name, disc: p.disc, comm: p.comm, on: p.on !== false }, clicks, orders, payouts };
}
A.pstats = async (req, q) => {
  const u = await sessionUser(req);
  if (!u) fail(403, 'login');
  const code = u.role === 'partner' ? u.code : (u.role === 'owner' || u.role === 'staff') ? pcode(q.code) : '';
  if (!code) fail(400, 'code');
  return partnerReport(code, pint(q.days || 30, 7, 90));
};

// ------------------------------------------------------------------ visits and the sales funnel
A.hit = async (req, q, b) => {
  await limit(req, 'hit', 90);
  const e = ['view', 'start', 'pay', 'submit'].includes(b.e) ? b.e : 'view';
  const d = cairoDay();
  const ex = 120 * DAY;
  const v = str(b.v, 40).replace(/[^A-Za-z0-9]/g, '') || 'x';
  const cc = str(req.headers['x-vercel-ip-country'], 2).toUpperCase().replace(/[^A-Z]/g, '') || 'XX';
  const page = str(b.p, 60).replace(/[^a-z0-9/_-]/gi, '') || '/';
  const src = str(b.s, 24).toLowerCase().replace(/[^a-z0-9._-]/g, '') || 'direct';
  const ref = pcode(b.r);
  const cmds = [['HINCRBY', 't:a:' + d, e, 1], ['EXPIRE', 't:a:' + d, ex], ['PFADD', 't:au:' + d + ':' + e, v], ['EXPIRE', 't:au:' + d + ':' + e, ex]];
  if (e === 'view') {
    for (const [k, f] of [['t:ac:', cc], ['t:as:', src], ['t:ap:', page]]) cmds.push(['HINCRBY', k + d, f, 1], ['EXPIRE', k + d, ex]);
    if (ref) cmds.push(['HINCRBY', 't:ar:' + d, ref, 1], ['EXPIRE', 't:ar:' + d, ex]);
  } else if (ref) cmds.push(['HINCRBY', 't:ar:' + d, ref + ':' + e, 1], ['EXPIRE', 't:ar:' + d, ex]);
  await dbp(cmds);
  return { ok: true };
};
A.analytics = async (req, q) => {
  await adminOk(req);
  const ds = lastDays(pint(q.days || 30, 1, 90));
  const cmds = [];
  for (const d of ds) cmds.push(['HGETALL', 't:a:' + d], ['PFCOUNT', 't:au:' + d + ':view'], ['HGETALL', 't:ac:' + d], ['HGETALL', 't:as:' + d], ['HGETALL', 't:ap:' + d], ['HGETALL', 't:ar:' + d]);
  cmds.push(['PFCOUNT', ...ds.map((d) => 't:au:' + d + ':view')]);
  const r = await dbp(cmds);
  const add = (into, o) => { for (const [k, v] of Object.entries(asObj(o))) into[k] = (into[k] || 0) + (Number(v) || 0); };
  const countries = {}; const sources = {}; const pages = {}; const refs = {};
  const series = ds.map((d, i) => {
    const a = asObj(r[i * 6]);
    add(countries, r[i * 6 + 2]); add(sources, r[i * 6 + 3]); add(pages, r[i * 6 + 4]); add(refs, r[i * 6 + 5]);
    return { d, views: Number(a.view) || 0, uniq: Number(r[i * 6 + 1]) || 0, start: Number(a.start) || 0, pay: Number(a.pay) || 0, submit: Number(a.submit) || 0 };
  });
  return { series, uniq: Number(r[r.length - 1]) || 0, countries, sources, pages, refs };
};

// ------------------------------------------------------------------ admin: one invitation in full
A.ainv = async (req, q) => {
  await adminOk(req);
  const inv = await loadInv(q.id);
  const [rs, op, ci, gl] = await dbp([['HGETALL', K.rsvp(inv.id)], ['HGETALL', K.opens(inv.id)], ['HLEN', K.checkin(inv.id)], ['GET', K.hostGuests(inv.id)]]);
  const rsvp = { yes: 0, no: 0, maybe: 0, people: 0 };
  for (const v of Object.values(asObj(rs))) { const x = jparse(v, {}) || {}; if (rsvp[x.s] !== undefined) rsvp[x.s]++; if (x.s === 'yes') rsvp.people += Number(x.c) || 1; }
  const opens = Object.values(asObj(op)).reduce((t, v) => t + (Number(v) || 0), 0);
  const guests = (jparse(gl, []) || []).length;
  return { ...summary(inv), data: inv.data, rsvp, opens, checkins: Number(ci) || 0, guests };
};
A.aedit = async (req, q, b) => {
  await adminOk(req);
  const inv = await loadInv(b.id);
  const was = inv.st;
  if (b.data && typeof b.data === 'object') { const next = cleanData({ ...inv.data, ...b.data }); if (was === 'live') trackMove(inv, next); inv.data = next; }
  if (['live', 'pending', 'rejected'].includes(b.st)) { inv.st = b.st; if (b.st === 'live' && !inv.paidAt) inv.paidAt = Date.now(); if (b.st === 'live') inv.auto = false; }
  if (b.note !== undefined) inv.note = str(b.note, 300);
  inv.updated = Date.now();
  await saveInv(inv);
  if (inv.st !== was && inv.st !== 'pending') await hostsHear(inv, { kind: 'status', was });
  return summary(inv);
};
A.adel = async (req, q, b) => {
  await adminOk(req, true);
  const id = str(b.id, 16);
  const gone = await loadInv(id);
  await dbp([...(gone.extras || []).map((x) => ['DEL', K.mproof(id, x.n)]), ['DEL', K.inv(id)], ['DEL', K.proof(id)], ['ZREM', K.orders, id], ['DEL', K.guests(id)], ['DEL', K.hostGuests(id)], ['DEL', K.rsvp(id)], ['DEL', K.opens(id)], ['DEL', K.openAt(id)], ['DEL', K.checkin(id)], ['DEL', K.album(id)], ['DEL', K.albumMeta(id)], ['DEL', K.gifts(id)], ['DEL', K.gallery(id)], ['DEL', K.hpush(id)], ['DEL', K.fam(id)]]);
  return { ok: true };
};

// ------------------------------------------------------------------ designs added or hidden from /admin
A.designs = async (req, q, b, res) => {
  const [c, dz] = await dbp([['GET', K.config], ['GET', K.designs]]);
  res.setHeader('Cache-Control', 'public, max-age=30, s-maxage=30, stale-while-revalidate=300');
  return { hidden: (jparse(c, {}) || {}).hidden || [], custom: jparse(dz, []) || [] };
};
const IMG_RE = /^data:image\/jpeg;base64,/;
A.dzput = async (req, q, b) => {
  await adminOk(req);
  const list = jparse(await db(['GET', K.designs]), []) || [];
  const id = /^c[a-z0-9]{6,12}$/.test(b.id || '') ? b.id : 'c' + rid(8);
  const old = list.find((x) => x.id === id) || {};
  const cmds = [];
  let v = old.v || Date.now();
  if (b.img) {
    if (!IMG_RE.test(b.img) || b.img.length > 950000 || !IMG_RE.test(b.sm || '') || b.sm.length > 160000) fail(400, 'image');
    v = Date.now();
    cmds.push(['SET', K.dzimg(id), b.img.slice(23)], ['SET', K.dzimg(id, true), b.sm.slice(23)]);
  } else if (!old.id) fail(400, 'image');
  const z = Array.isArray(b.zone) ? b.zone : old.zone || [30, 75];
  const d = {
    id, ar: str(b.ar, 40) || old.ar || 'تصميم جديد', en: str(b.en, 40) || old.en || 'New design',
    occ: (Array.isArray(b.occ) ? b.occ : old.occ || []).filter((x) => OCCS.includes(x)),
    opener: ['curtain', 'seal', 'door', 'ribbon', 'none'].includes(b.opener) ? b.opener : old.opener || 'seal',
    foil: ['gold', 'silver', 'rose', 'none'].includes(b.foil) ? b.foil : old.foil || 'gold',
    ink: color(b.ink, old.ink), soft: color(b.soft, old.soft || '#6E655B'), base: color(b.base, old.base || '#EDEBE7'),
    zone: [pint(z[0], 0, 85), pint(z[1], 15, 100)], seal: ['wine', 'gold', 'blush', 'navy'].includes(b.seal) ? b.seal : old.seal || 'gold',
    tone: b.tone === 'dark' ? 'dark' : b.tone === 'light' ? 'light' : old.tone || 'light', v, custom: true
  };
  if (!d.occ.length) d.occ = [...OCCS];
  d.img = '/api/t?a=dzimg&id=' + id + '&v=' + v;
  cmds.push(['SET', K.designs, JSON.stringify([...list.filter((x) => x.id !== id), d])]);
  await dbp(cmds);
  return d;
};
A.dzdel = async (req, q, b) => {
  await adminOk(req);
  const list = jparse(await db(['GET', K.designs]), []) || [];
  await dbp([['SET', K.designs, JSON.stringify(list.filter((x) => x.id !== b.id))], ['DEL', K.dzimg(b.id)], ['DEL', K.dzimg(b.id, true)]]);
  return { ok: true };
};
A.dzimg = async (req, q, b, res) => {
  const id = str(q.id, 16);
  if (!/^c[a-z0-9]{6,12}$/.test(id)) fail(404, 'nf');
  const d = await db(['GET', K.dzimg(id, q.s === '1')]);
  if (!d) fail(404, 'nf');
  res.setHeader('Content-Type', 'image/jpeg');
  res.setHeader('Cache-Control', 'public, max-age=31536000, s-maxage=31536000, immutable');
  res.status(200).send(Buffer.from(d, 'base64'));
  return undefined;
};

// ------------------------------------------------------------------ handler
/* ================================================================== websites (/s/<handle>) */
const SITE_RX = /^[a-z0-9][a-z0-9._-]{2,29}$/;
const SITE_RESERVED = new Set(['admin', 'api', 'www', 'talla', 'support', 'help', 'login', 'partner', 'partners', 'sites', 'mysite', 'about', 'contact', 'terms', 'privacy', 'refund']);
const SK = { site: (h) => 't:site:' + h, all: 't:sites', proof: (h) => 't:sproof:' + h, inbox: (h) => 't:sinb:' + h, views: (h) => 't:sviews:' + h };
const handleOf = (v) => { const h = str(v, 40).trim().toLowerCase().replace(/^@/, ''); if (!SITE_RX.test(h) || SITE_RESERVED.has(h)) fail(400, 'handle'); return h; };
const SITE_THEMES = ['warm', 'bold', 'calm', 'rose', 'gulf', 'mono'];
function cleanSite(b, old) {
  const s = { ...(old || {}) };
  s.type = b.type === 'me' ? 'me' : 'biz';
  s.theme = SITE_THEMES.includes(b.theme) ? b.theme : 'warm';
  s.lang = b.lang === 'en' ? 'en' : 'ar';
  s.name = str(b.name, 60); s.bio = str(b.bio, 400); s.about = str(b.about, 1500);
  s.phone = str(b.phone, 30); s.hours = str(b.hours, 200); s.address = str(b.address, 200); s.map = str(b.map, 400);
  const L = b.links || {};
  s.links = {};
  for (const k of ['instagram', 'tiktok', 'facebook', 'snapchat', 'x', 'youtube', 'website']) if (L[k]) s.links[k] = str(L[k], 200);
  s.videos = (Array.isArray(b.videos) ? b.videos : []).map((v) => str(v, 300)).filter((v) => /^https:\/\/(www\.|m\.|vm\.)?(tiktok\.com|instagram\.com|youtube\.com|youtu\.be)\//.test(v)).slice(0, 12);
  s.services = (Array.isArray(b.services) ? b.services : []).map((x) => ({ t: str(x && x.t, 80), p: str(x && x.p, 40), d: str(x && x.d, 200) })).filter((x) => x.t).slice(0, 30);
  return s;
}
async function siteOwned(req, h) {
  const u = await sessionUser(req);
  if (!u) fail(403, 'login');
  const s = jparse(await db(['GET', SK.site(h)]));
  if (!s) fail(404, 'nf');
  if (s.owner !== u.email && !['owner', 'staff'].includes(u.role)) fail(403, 'not yours');
  return { u, s };
}
const siteLive = (s) => s && s.status === 'live' && (!s.until || s.until > Date.now());
const YEAR_MS = 365 * DAY * 1000;
A.signup = async (req, q, b) => {
  await limit(req, 'login', 8);
  const email = emailOf(b.email);
  const pw = str(b.password, 200);
  if (pw.length < 8) fail(400, 'password');
  if (await db(['EXISTS', K.user(email)])) fail(409, 'exists');
  const salt = rid(16);
  const u = { email, name: str(b.name, 60) || email.split('@')[0], role: 'customer', salt, ph: hashPw(pw, salt), created: Date.now(), off: false, sites: [] };
  await db(['ZADD', K.users, u.created, email]);
  return startSession(u);
};
A.smine = async (req) => {
  const u = await sessionUser(req);
  if (!u) fail(403, 'login');
  const hs = u.sites || [];
  const rows = hs.length ? await dbp(hs.map((h) => ['GET', SK.site(h)])) : [];
  return { user: pubUser(u), sites: rows.map(jparse).filter(Boolean) };
};
A.shandle = async (req, q) => {
  let h;
  try { h = handleOf(q.h); } catch (e) { return { ok: false, why: 'format' }; }
  return { ok: !(await db(['EXISTS', SK.site(h)])) };
};
A.ssave = async (req, q, b) => {
  const u = await sessionUser(req);
  if (!u) fail(403, 'login');
  const h = handleOf(b.h);
  let s = jparse(await db(['GET', SK.site(h)]));
  if (s && s.owner !== u.email && !['owner', 'staff'].includes(u.role)) fail(409, 'taken');
  if (!s) {
    if ((u.sites || []).length >= 3) fail(409, 'max sites');
    const ok = await db(['SET', SK.site(h), '{}', 'NX']);
    if (!ok) fail(409, 'taken');
    s = { handle: h, owner: u.email, status: 'draft', created: Date.now(), photos: [], avatar: '' };
    u.sites = [...(u.sites || []), h];
    await dbp([['SET', K.user(u.email), JSON.stringify(u)], ['ZADD', SK.all, s.created, h]]);
  }
  s = cleanSite(b.site || {}, s);
  s.updated = Date.now();
  await db(['SET', SK.site(h), JSON.stringify(s)]);
  return s;
};
A.sphoto = async (req, q, b) => {
  await limit(req, 'media', 40);
  const h = handleOf(b.h);
  const { s } = await siteOwned(req, h);
  const mime = str(b.mime, 40);
  if (!/^image\/(jpeg|png|webp)$/.test(mime)) fail(400, 'mime');
  const data = typeof b.data === 'string' ? b.data : '';
  if (!data || data.length > MAX_MEDIA || !/^[A-Za-z0-9+/=]+$/.test(data.slice(0, 200))) fail(413, 'size');
  if (b.kind !== 'avatar' && (s.photos || []).length >= 12) fail(409, 'photos full');
  const mid = 's' + rid(14);
  const ops = [['SET', K.media(mid), JSON.stringify({ mime, d: data })]];
  // with the profile photo comes a small copy for the contact card visitors save («احفظ رقمي»)
  const thumb = b.kind === 'avatar' && typeof b.thumb === 'string' && b.thumb.length <= 90000 && /^[A-Za-z0-9+/=]+$/.test(b.thumb) ? b.thumb : '';
  if (thumb) ops.push(['SET', K.media(mid + 'v'), JSON.stringify({ mime: 'image/jpeg', d: thumb })]);
  if (b.kind === 'avatar') { if (s.avatar) ops.push(['DEL', K.media(s.avatar)], ['DEL', K.media(s.avatar + 'v')]); s.avatar = mid; } else s.photos = [...(s.photos || []), mid];
  s.updated = Date.now();
  ops.push(['SET', SK.site(h), JSON.stringify(s)]);
  await dbp(ops);
  return s;
};
A.sphdel = async (req, q, b) => {
  const h = handleOf(b.h);
  const { s } = await siteOwned(req, h);
  const mid = str(b.mid, 40);
  s.photos = (s.photos || []).filter((x) => x !== mid);
  const ops = [['DEL', K.media(mid)]];
  if (s.avatar === mid) { s.avatar = ''; ops.push(['DEL', K.media(mid + 'v')]); }
  await dbp([...ops, ['SET', SK.site(h), JSON.stringify(s)]]);
  return s;
};
A.spay = async (req, q, b) => {
  await limit(req, 'submit', 10);
  const h = handleOf(b.h);
  const { s } = await siteOwned(req, h);
  const proof = typeof b.proof === 'string' ? b.proof : '';
  if (!/^data:image\/(png|jpeg|webp);base64,/.test(proof) || proof.length > MAX_PROOF) fail(400, 'proof');
  const p = b.pay || {};
  // A site that was published before is renewing. It stays up while the transfer is checked,
  // and the new year starts from the end of the current one, so no days are lost.
  const renew = s.status === 'live';
  const waiting = s.renew && !s.renew.auto; // a new screenshot for a renewal that is still being checked replaces it
  if (renew && s.pay && s.pay.amount && !waiting) s.paid = [...(s.paid || []), s.pay].slice(-10);
  s.plan = s.type === 'me' ? 'per' : 'biz';
  s.pay = { method: str(p.method, 20), payer: str(p.payer, 60), phone: str(p.phone, 30), amount: Number(p.amount) || 0, cur: str(p.cur, 5) || 'EGP', at: Date.now(), country: str(req.headers['x-vercel-ip-country'], 2) };
  const cfg = jparse(await db(['GET', K.config]), {}) || {};
  if (renew) {
    const prev = s.renew && s.renew.auto ? s.renew.prev : s.until;
    s.renew = { at: Date.now(), auto: false };
    s.rnote = '';
    if (cfg.auto) { s.renew = { at: Date.now(), auto: true, prev: prev || 0 }; s.until = Math.max(Date.now(), prev || 0) + YEAR_MS; }
  } else {
    s.status = 'pending'; s.note = '';
    if (cfg.auto) { s.status = 'live'; s.until = Date.now() + YEAR_MS; s.auto = true; }
  }
  await dbp([['SET', SK.proof(h), proof, 'EX', 120 * DAY], ['SET', SK.site(h), JSON.stringify(s)]]);
  const title = renew ? (s.renew.auto ? 'موقع اتجدّد تلقائي' : 'تجديد موقع مستني موافقة') : s.status === 'live' ? 'موقع جديد واتفعّل تلقائي' : 'موقع جديد مستني موافقة';
  await notifyStaff({ title, body: `${s.name || h} (${h}) · ${moneyAr(s.pay.amount, s.pay.cur)}`, url: '/admin#sites', tag: 's-' + h });
  return s;
};
A.sget = async (req, q) => {
  const h = handleOf(q.h);
  const s = jparse(await db(['GET', SK.site(h)]));
  if (!s || !s.handle) fail(404, 'nf');
  if (!siteLive(s)) {
    const u = await sessionUser(req).catch(() => null);
    if (!u || (u.email !== s.owner && !['owner', 'staff'].includes(u.role))) return { status: s.status === 'live' ? 'expired' : 'soon', name: s.name || '' };
    return { status: 'preview', site: s };
  }
  const day = cairoDay();
  // visits that came from scanning the printed QR card are also counted on their own
  if (q.s === 'qr') dbp([['HINCRBY', SK.views(h), day, 1], ['HINCRBY', SK.views(h), 'qr', 1]]).catch(() => {});
  else db(['HINCRBY', SK.views(h), day, 1]).catch(() => {});
  const { owner, pay, paid, note, renew, rnote, ...pub } = s;
  return { status: 'live', site: pub };
};
A.smsg = async (req, q, b) => {
  await limit(req, 'rsvp', 10);
  const h = handleOf(b.h);
  const s = jparse(await db(['GET', SK.site(h)]));
  if (!siteLive(s)) fail(404, 'nf');
  const m = { n: str(b.name, 60), p: str(b.phone, 30), t: str(b.text, 800), at: Date.now() };
  if (!m.t || !(m.n || m.p)) fail(400, 'empty');
  await dbp([['LPUSH', SK.inbox(h), JSON.stringify(m)], ['LTRIM', SK.inbox(h), 0, 299]]);
  return { ok: true };
};
// «احفظ رقمي»: the site's owner as a contact card (vCard 3.0) a visitor saves to their phone in one tap: name, number,
// the site's link, address, accounts, and a small photo. Each save is counted for the owner, apart from the visits.
const vEsc = (v) => String(v || '').replace(/\\/g, '\\\\').replace(/\r?\n/g, '\\n').replace(/[,;]/g, (c) => '\\' + c);
function vFold(line) {
  // lines longer than 75 bytes are folded (CRLF and a space), never inside a character
  const out = [];
  let cur = '';
  let n = 0;
  for (const ch of line) {
    const b = Buffer.byteLength(ch);
    if (n + b > (out.length ? 74 : 75)) { out.push(cur); cur = ''; n = 0; }
    cur += ch; n += b;
  }
  out.push(cur);
  return out.join('\r\n ');
}
const SOCIAL = { instagram: 'https://instagram.com/', tiktok: 'https://www.tiktok.com/@', facebook: 'https://facebook.com/', snapchat: 'https://snapchat.com/add/', x: 'https://x.com/', youtube: 'https://youtube.com/@' };
const linkHref = (k, v) => (/^https?:\/\//i.test(v) ? v : k === 'website' ? 'https://' + v : SOCIAL[k] + v.replace(/^@/, ''));
function waIntl(p) {
  let d = String(p || '').replace(/\D/g, '');
  if (d.startsWith('00')) d = d.slice(2);
  if (/^01\d{9}$/.test(d)) d = '2' + d;
  return d.length >= 8 ? '+' + d : '';
}
function siteCard(s, url, photo) {
  const name = s.name || s.handle;
  const L = ['BEGIN:VCARD', 'VERSION:3.0', 'N:;' + vEsc(name) + ';;;', 'FN:' + vEsc(name)];
  if (s.type !== 'me') L.push('ORG:' + vEsc(name), 'X-ABShowAs:COMPANY');
  const tel = waIntl(s.phone);
  if (tel) L.push('TEL;TYPE=CELL,VOICE:' + tel);
  L.push('URL:' + url);
  const links = s.links || {};
  if (links.website) L.push('URL:' + linkHref('website', links.website));
  for (const k of Object.keys(SOCIAL)) if (links[k]) L.push('X-SOCIALPROFILE;TYPE=' + k + ':' + linkHref(k, links[k]));
  if (s.type !== 'me' && s.address) L.push('ADR;TYPE=WORK:;;' + vEsc(s.address) + ';;;;');
  const note = [s.bio, s.type !== 'me' ? s.hours : ''].filter(Boolean).join('\n');
  if (note) L.push('NOTE:' + vEsc(note));
  if (photo) L.push('PHOTO;ENCODING=b;TYPE=' + (photo.mime === 'image/png' ? 'PNG' : 'JPEG') + ':' + photo.d);
  L.push('END:VCARD');
  return L.map(vFold).join('\r\n') + '\r\n';
}
A.svcf = async (req, q, b, res) => {
  const h = handleOf(q.h);
  const s = jparse(await db(['GET', SK.site(h)]));
  if (!siteLive(s)) fail(404, 'nf');
  await limit(req, 'vcf', 30);
  // the small copy made when the photo was uploaded; an older photo goes in only if it is small enough
  let photo = null;
  if (s.avatar) {
    const [t, big] = await dbp([['GET', K.media(s.avatar + 'v')], ['GET', K.media(s.avatar)]]);
    const m = jparse(t) || jparse(big);
    if (m && /^image\/(jpeg|png)$/.test(m.mime) && typeof m.d === 'string' && m.d.length <= 160000) photo = m;
  }
  db(['HINCRBY', SK.views(h), 'vcf', 1]).catch(() => {});
  const host = String(req.headers['x-forwarded-host'] || req.headers.host || '');
  const proto = String(req.headers['x-forwarded-proto'] || 'https').split(',')[0];
  const file = (h.replace(/[^a-z0-9-]/g, '') || 'contact') + '.vcf';
  const nice = (s.name || '').replace(/[\\/:*?"<>|;,\u0000-\u001f]+/g, ' ').replace(/\s+/g, ' ').trim().slice(0, 60) || file.slice(0, -4);
  res.setHeader('Content-Type', 'text/vcard; charset=utf-8');
  // iPhone opens the card straight in Contacts when it is shown inline; elsewhere it is a file named after the site
  res.setHeader('Content-Disposition', `${q.i === '1' ? 'inline' : 'attachment'}; filename="${file}"; filename*=UTF-8''${encodeURIComponent(nice)}.vcf`);
  res.setHeader('Cache-Control', 'no-store');
  res.status(200).send(siteCard(s, `${proto}://${host}/s/${h}`, photo));
  return undefined;
};
// «طلبك»: a visitor picked several services with quantities and sent them to the owner as one WhatsApp message.
// The message itself goes from the visitor's phone; the server only counts the orders, apart from the visits.
A.sord = async (req, q, b) => {
  const h = handleOf(b.h);
  const s = jparse(await db(['GET', SK.site(h)]));
  if (!siteLive(s)) fail(404, 'nf');
  await limit(req, 'sord', 20);
  await db(['HINCRBY', SK.views(h), 'ord', 1]);
  return { ok: true };
};
A.sinbox = async (req, q) => {
  const h = handleOf(q.h);
  await siteOwned(req, h);
  const [msgs, views] = await dbp([['LRANGE', SK.inbox(h), 0, 99], ['HGETALL', SK.views(h)]]);
  const v = {};
  let qr = 0;
  let vcf = 0;
  let ord = 0;
  for (let i = 0; i + 1 < (views || []).length; i += 2) {
    if (views[i] === 'qr') qr = Number(views[i + 1]) || 0;
    else if (views[i] === 'vcf') vcf = Number(views[i + 1]) || 0;
    else if (views[i] === 'ord') ord = Number(views[i + 1]) || 0;
    else v[views[i]] = Number(views[i + 1]);
  }
  return { msgs: (msgs || []).map(jparse).filter(Boolean), views: v, qr, vcf, ord };
};
// admin
A.asites = async (req) => {
  await adminOk(req);
  const hs = (await db(['ZRANGE', SK.all, 0, 499, 'REV'])) || [];
  const rows = hs.length ? await dbp(hs.map((h) => ['GET', SK.site(h)])) : [];
  return { sites: rows.map(jparse).filter((s) => s && s.handle).map(({ about, services, videos, links, ...x }) => ({ ...x, nvid: (videos || []).length, nsvc: (services || []).length })) };
};
A.sproof = async (req, q) => {
  await adminOk(req);
  return { proof: await db(['GET', SK.proof(handleOf(q.h))]) };
};
A.sdecide = async (req, q, b) => {
  await adminOk(req);
  const h = handleOf(b.h);
  const s = jparse(await db(['GET', SK.site(h)]));
  if (!s) fail(404, 'nf');
  const a = b.action;
  if (a === 'approve' && s.renew) {
    // renewal: a year on top of the current end date (an automatic renewal already added it)
    if (!s.renew.auto) s.until = Math.max(Date.now(), s.until || 0) + YEAR_MS;
    s.renew = null; s.rnote = ''; s.status = 'live'; s.auto = false;
  } else if (a === 'reject' && s.renew) {
    // a refused renewal leaves the site running until its current end date
    if (s.renew.auto) s.until = s.renew.prev || s.until;
    if (s.paid && s.paid.length) s.pay = s.paid.pop(); // the last accepted payment stays on record
    s.renew = null; s.rnote = str(b.note, 300);
  } else if (a === 'approve') { s.status = 'live'; s.until = Math.max(Date.now(), s.until || 0) + (s.auto ? 0 : YEAR_MS); s.auto = false; s.note = ''; }
  else if (a === 'reject') { s.status = 'rejected'; s.note = str(b.note, 300); }
  else if (a === 'off') { s.status = 'off'; s.note = str(b.note, 300); }
  else if (a === 'on') { s.status = 'live'; if (!s.until || s.until < Date.now()) s.until = Date.now() + YEAR_MS; }
  else fail(400, 'action');
  await db(['SET', SK.site(h), JSON.stringify(s)]);
  return s;
};

// ------------------------------------------------------------------ order alerts: Web Push to the owner's and team's own devices
// The VAPID key pair is made on first use and kept in the database (never in the code).
// Payloads are encrypted for each device (RFC 8291, aes128gcm) and signed with VAPID (RFC 8292).
const WP = require('./_push.js');
const PK = { vapid: 't:vapid', subs: 't:push' }; // subs: hash of id -> { email, sub, at, ua }
const PUSH_CONTACT = 'https://talla-ochre.vercel.app'; // VAPID "sub": the site, not a person
const pushEndpointOk = (ep) => WP.endpointOk(ep, process.env.TALLA_DEV === '1');
async function vapidKeys() {
  const have = jparse(await db(['GET', PK.vapid]));
  if (have && have.pub && have.jwk) return have;
  const v = WP.newVapid();
  const ok = await db(['SET', PK.vapid, JSON.stringify(v), 'NX']);
  return ok ? v : jparse(await db(['GET', PK.vapid]));
}
const pushSend = (v, sub, msg) => WP.send(v, sub, msg, PUSH_CONTACT);
async function pushList() {
  const raw = (await db(['HGETALL', PK.subs])) || [];
  const out = [];
  for (let i = 0; i + 1 < raw.length; i += 2) out.push([raw[i], jparse(raw[i + 1])]);
  return out;
}
// send to every device the owner and team switched on; drops devices that are gone or whose account is off
async function pushTo(msg, onlyEmail) {
  const list = (await pushList()).filter(([, r]) => !onlyEmail || (r && r.email === onlyEmail));
  if (!list.length) return { devices: 0, ok: 0, gone: 0 };
  const emails = [...new Set(list.map(([, r]) => (r && r.email) || ''))].filter(Boolean);
  const users = emails.length ? await db(['MGET', ...emails.map(K.user)]) : [];
  const staff = new Set(emails.filter((e, i) => { const u = jparse(users[i]); return u && !u.off && (u.role === 'owner' || u.role === 'staff'); }));
  const v = await vapidKeys();
  const dead = [];
  let ok = 0;
  let tried = 0;
  await Promise.all(list.map(async ([id, r]) => {
    if (!r || !r.sub || !staff.has(r.email) || !pushEndpointOk(r.sub.endpoint)) { dead.push(id); return; }
    tried++;
    const st = await pushSend(v, r.sub, msg);
    if (st >= 200 && st < 300) ok++;
    else if (st === 404 || st === 410) dead.push(id); // the device unsubscribed or the browser data was cleared
  }));
  if (dead.length) await db(['HDEL', PK.subs, ...dead]);
  return { devices: tried, ok, gone: dead.length };
}
async function notifyStaff(msg) {
  try { await pushTo(msg); } catch (e) { console.error('push', e); }
}
const CUR_AR = { EGP: 'ج.م', SAR: 'ر.س', AED: 'د.إ', KWD: 'د.ك', QAR: 'ر.ق', OMR: 'ر.ع', BHD: 'د.ب', USD: '$', EUR: '€', GBP: '£' };
const PAY_AR = { instapay: 'إنستاباي', vf: 'فودافون كاش', intl: 'تحويل دولي' };
const moneyAr = (n, cur) => `${(Math.round((Number(n) || 0) * 100) / 100).toLocaleString('en-US')} ${CUR_AR[cur] || cur || ''}`.trim();

A.pushkey = async (req) => {
  const me = await adminOk(req);
  const v = await vapidKeys();
  const mine = (await pushList()).filter(([, r]) => r && r.email === me.email).length;
  return { key: v.pub, mine };
};
A.pushsub = async (req, q, b) => {
  const me = await adminOk(req);
  if (!me.email) fail(400, 'account');
  const sub = b.sub || {};
  const keys = sub.keys || {};
  if (!pushEndpointOk(sub.endpoint) || String(sub.endpoint).length > 800) fail(400, 'endpoint');
  if (WP.unb64u(keys.p256dh).length !== 65 || WP.unb64u(keys.auth).length !== 16) fail(400, 'push keys');
  const list = await pushList();
  const id = sha(sub.endpoint).slice(0, 24);
  const mine = list.filter(([k, r]) => k !== id && r && r.email === me.email).sort((x, y) => (x[1].at || 0) - (y[1].at || 0));
  const drop = mine.slice(0, Math.max(0, mine.length - 9)).map(([k]) => k); // up to 10 devices per person
  if (list.length - drop.length >= 60 && !list.some(([k]) => k === id)) fail(429, 'too many devices');
  await dbp([
    ['HSET', PK.subs, id, JSON.stringify({ email: me.email, sub: { endpoint: String(sub.endpoint), keys: { p256dh: String(keys.p256dh), auth: String(keys.auth) } }, at: Date.now(), ua: str(req.headers['user-agent'], 160) })],
    ...(drop.length ? [['HDEL', PK.subs, ...drop]] : [])
  ]);
  return { ok: true, mine: mine.length - drop.length + 1 };
};
A.pushdel = async (req, q, b) => {
  const me = await adminOk(req);
  const id = sha(String(b.endpoint || '')).slice(0, 24);
  const r = jparse(await db(['HGET', PK.subs, id]));
  if (r && (r.email === me.email || me.role === 'owner')) await db(['HDEL', PK.subs, id]);
  return { ok: true };
};
A.pushtest = async (req) => {
  const me = await adminOk(req);
  if (!me.email) fail(400, 'account');
  const r = await pushTo({ title: 'طلّة: التنبيهات شغالة', body: 'كل طلب جديد أو صورة تحويل هتوصلك كده على طول.', url: '/admin#orders', tag: 'test' }, me.email);
  return r;
};

// ------------------------------------------------------------------ alerts for the hosts: guest replies, the album, and where their order stands
// Each invitation keeps its own short list of devices (t:hp:<id>): device id -> { sub, al, en, at }.
// al = also tell this device about wishes, photos and voice notes; en = its messages are in English.
const arN = (n) => String(n).replace(/\d/g, (c) => '٠١٢٣٤٥٦٧٨٩'[+c]);
const peopleAr = (n) => (n === 1 ? 'فرد واحد' : n === 2 ? 'فردين' : arN(n) + (n % 100 >= 3 && n % 100 <= 10 ? ' أفراد' : ' فرد'));
const namesAr = (n) => (n === 1 ? 'اسم واحد' : n === 2 ? 'اسمين' : arN(n) + (n % 100 >= 3 && n % 100 <= 10 ? ' أسامي' : ' اسم'));
const ADDON_EN = { vip: 'VIP team', custom: 'Custom design', video: 'Story video', domain: 'Your own link' };
const WORK_DONE = { vip: ['فريقنا خلّص مكالمات ضيوفكم', 'Our team has finished calling your guests'], custom: ['تصميمكم المخصوص جاهز', 'Your custom design is ready'], video: ['فيديو الستوري جاهز', 'Your story video is ready'], domain: ['لينك باسمكم جاهز', 'Your own link is ready'] };
function hostText(inv, e, en, total) {
  const at = (tab) => `/dashboard?id=${inv.id}${tab ? '&tab=' + tab : ''}`;
  const who = str(e.who, 60) || (en ? 'A guest' : 'ضيف');
  const m = { lang: en ? 'en' : 'ar' };
  if (e.kind === 'rsvp') {
    const { r, old } = e;
    const note = r.note ? (en ? `“${r.note.slice(0, 140)}”` : `«${r.note.slice(0, 140)}»`) : '';
    m.title = e.again ? (en
      ? { yes: `${who} is still coming after the change`, maybe: `${who} isn't sure yet after the change`, no: `${who} can't make it after the change` }[r.s]
      : { yes: `تأكيد بعد التغيير من ${who}`, maybe: `رد بعد التغيير من ${who}: لسه مش متأكد`, no: `اعتذار بعد التغيير من ${who}` }[r.s])
      : en
      ? (old ? `${who} changed their reply: ${{ yes: 'coming', maybe: 'not sure yet', no: 'can\'t make it' }[r.s]}` : { yes: `${who} is coming`, maybe: `${who} isn't sure yet`, no: `${who} can't make it` }[r.s])
      : (old ? `تعديل في رد ${who}: ${{ yes: 'تأكيد حضور', maybe: 'لسه مش متأكد', no: 'اعتذار' }[r.s]}` : { yes: `تأكيد حضور من ${who}`, maybe: `رد من ${who}: لسه مش متأكد`, no: `اعتذار من ${who}` }[r.s]);
    const said = cleanAsks((inv.data || {}).asks).filter((q) => r.a && r.a[q.id]).map((q) => `${q.q} ${r.a[q.id]}`).join(' · ').slice(0, 220);
    m.body = [r.s === 'yes' ? (en ? (r.c === 1 ? '1 person' : r.c + ' people') : peopleAr(r.c)) : '', total ? (en ? `${total} confirmed so far` : `أكدوا لحد دلوقتي ${arN(total)}`) : '', said, note].filter(Boolean).join(' · ');
    m.url = at('rp'); m.tag = 'r-' + inv.id + '-' + sha(r.gid || who).slice(0, 8);
  } else if (e.kind === 'wish') {
    m.title = en ? `${who} wrote in your guestbook` : `تهنئة من ${who}`; m.body = str(e.text, 200); m.url = at('al');
  } else if (e.kind === 'photo' || e.kind === 'voice') {
    m.title = en ? (e.kind === 'voice' ? 'A voice message in your album' : 'New photos in your album') : e.kind === 'voice' ? 'رسالة صوتية جديدة في الألبوم' : 'صور جديدة في الألبوم';
    m.body = en ? 'From ' + who : 'من ' + who; m.url = at('al'); m.tag = 'a-' + inv.id;
  } else if (e.kind === 'gift' || e.kind === 'giftoff') {
    const g = str(e.gift, 80) || (en ? 'A gift' : 'هدية');
    if (e.kind === 'gift') {
      m.title = en ? `“${g}” was reserved from your gift list` : `اتحجزت «${g}» من قايمة الهدايا`;
      m.body = en ? 'By ' + who : 'باسم ' + who;
    } else {
      m.title = en ? `“${g}” is free again on your gift list` : `«${g}» رجعت متاحة في قايمة الهدايا`;
      m.body = en ? `${who} cancelled the reservation` : `الحجز اللي باسم ${who} اتلغى`;
    }
    m.url = at('ov') + '#gifts'; m.tag = 'g-' + inv.id + '-' + sha(g).slice(0, 8);
  } else if (e.kind === 'extra') {
    const names = e.ids.map((i) => (en ? ADDON_EN[i] : ADDON_AR[i]) || i).join(en ? ', ' : ' و');
    m.title = e.ok ? (en ? `Switched on: ${names}` : `الخدمة اتفعّلت: ${names}`) : en ? 'Your add-on transfer needs another look' : 'تحويل الخدمة محتاج مراجعة';
    m.body = e.ok ? (en ? 'Open your invitation to see what happens next.' : 'افتح دعوتك تشوف الخطوة الجاية.') : `${names}: ${e.note || ''}`; m.url = at('ov'); m.tag = 's-' + inv.id;
  } else if (e.kind === 'fam') {
    // «أسامي من أهلكم»: the names this relative sent that are still waiting, one alert per link that updates itself
    const n = Math.max(1, Number(e.n) || 1);
    m.title = en ? `${who} sent ${n === 1 ? 'a name' : n + ' names'} for your guest list` : `وصلكم ${namesAr(n)} من ${who} لضيوفكم`;
    m.body = en ? 'Review them in Guests and add them with one tap.' : 'راجعوهم في «الضيوف» وضيفوهم بدوسة.';
    m.url = at('gs'); m.tag = 'f-' + inv.id + '-' + str(e.h, 12);
  } else if (e.kind === 'work') {
    m.title = WORK_DONE[e.k][en ? 1 : 0];
    m.body = str(e.note, 200) || (en ? 'Open your invitation to see the details.' : 'افتح دعوتك تشوف التفاصيل.');
    m.url = at('ov'); m.tag = 'w-' + inv.id + '-' + e.k;
  } else {
    const d = inv.data || {};
    const live = inv.st === 'live';
    m.title = live ? (en ? 'Your invitation is live 🤍' : 'دعوتكم اتفعّلت 🤍') : e.was === 'live' ? (en ? 'Your invitation is paused' : 'الدعوة وقفت مؤقتًا') : en ? 'Your transfer needs another look' : 'التحويل محتاج مراجعة';
    m.body = live ? (en ? `${[d.n1, d.n2].filter(Boolean).join(' & ')}: send it to your guests now.` : `${whoOf(inv)} شغالة دلوقتي. ابعتوها لضيوفكم من «دعواتي».`) : str(inv.note, 200);
    m.url = at(live ? 'gs' : ''); m.tag = 's-' + inv.id;
  }
  return m;
}
async function hostsHear(inv, e, raw) {
  try {
    const list = Object.entries(asObj(raw || (await db(['HGETALL', K.hpush(inv.id)])))).map(([id, v]) => [id, jparse(v)]);
    const want = list.filter(([, d]) => d && d.sub && (d.al || !['wish', 'photo', 'voice'].includes(e.kind)));
    if (!want.length) return;
    let total = 0;
    let quiet = !!e.quiet;
    if (e.kind === 'rsvp') {
      for (const v of Object.values(asObj(await db(['HGETALL', K.rsvp(inv.id)])))) { const x = jparse(v, {}) || {}; if (x.s === 'yes') total += Number(x.c) || 1; }
      // right after the invitations go out replies pour in: the first one rings, the ones on its heels arrive silently
      quiet = !(await db(['SET', 't:hpq:' + inv.id + ':r', '1', 'EX', 45, 'NX']));
    }
    const v = await vapidKeys();
    const dead = [];
    const sent = Promise.all(want.map(async ([id, d]) => {
      if (!pushEndpointOk(d.sub.endpoint)) { dead.push(id); return; }
      const st = await pushSend(v, d.sub, { ...hostText(inv, e, !!d.en, total), ...(quiet ? { quiet: 1 } : null) });
      if (st === 404 || st === 410) dead.push(id);
    }));
    // a slow push service never keeps the guest (or the admin) waiting
    let t;
    await Promise.race([sent, new Promise((ok) => { t = setTimeout(ok, 2500); })]);
    clearTimeout(t);
    if (dead.length) await db(['HDEL', K.hpush(inv.id), ...dead]);
  } catch (x) { console.error('host push', x); }
}
const devId = (endpoint) => sha(String(endpoint || '')).slice(0, 24);
const hostInv = async (b) => { const inv = await loadInv(b.id); hostOk(inv, b.key); return inv; };
// is this device on for this invitation? also hands the browser the public key it subscribes with
A.hpushq = async (req, q, b) => {
  await limit(req, 'hpush', 60);
  const inv = await hostInv(b);
  const v = await vapidKeys();
  const d = b.endpoint ? jparse(await db(['HGET', K.hpush(inv.id), devId(b.endpoint)])) : null;
  return { key: v.pub, on: !!d, album: !!(d && d.al) };
};
A.hpush = async (req, q, b) => {
  await limit(req, 'hpush', 60);
  const inv = await hostInv(b);
  const sub = b.sub || {};
  const keys = sub.keys || {};
  if (!pushEndpointOk(sub.endpoint) || String(sub.endpoint).length > 800) fail(400, 'endpoint');
  if (WP.unb64u(keys.p256dh).length !== 65 || WP.unb64u(keys.auth).length !== 16) fail(400, 'push keys');
  const id = devId(sub.endpoint);
  const others = Object.entries(asObj(await db(['HGETALL', K.hpush(inv.id)]))).filter(([k]) => k !== id).map(([k, v]) => [k, jparse(v, {}) || {}]).sort((x, y) => (x[1].at || 0) - (y[1].at || 0));
  const drop = others.slice(0, Math.max(0, others.length - 7)).map(([k]) => k); // up to 8 devices: the couple, the parents, the planner
  await dbp([
    ...(drop.length ? [['HDEL', K.hpush(inv.id), ...drop]] : []),
    ['HSET', K.hpush(inv.id), id, JSON.stringify({ sub: { endpoint: String(sub.endpoint), keys: { p256dh: String(keys.p256dh), auth: String(keys.auth) } }, al: b.album ? 1 : 0, en: b.en ? 1 : 0, at: Date.now() })],
    ['EXPIRE', K.hpush(inv.id), 500 * DAY]
  ]);
  return { on: true, album: !!b.album };
};
A.hpushdel = async (req, q, b) => {
  const inv = await hostInv(b);
  await db(['HDEL', K.hpush(inv.id), devId(b.endpoint)]);
  return { on: false };
};
A.hpushtest = async (req, q, b) => {
  await limit(req, 'hpusht', 10);
  const inv = await hostInv(b);
  const id = devId(b.endpoint);
  const d = jparse(await db(['HGET', K.hpush(inv.id), id]));
  if (!d || !d.sub) fail(404, 'device');
  const st = await pushSend(await vapidKeys(), d.sub, d.en
    ? { title: 'Alerts are on 🤍', body: 'Every reply from your guests will reach you like this.', url: `/dashboard?id=${inv.id}`, tag: 't-' + inv.id, lang: 'en' }
    : { title: 'التنبيهات شغالة 🤍', body: 'كل رد من ضيوفكم هيوصلك كده على طول.', url: `/dashboard?id=${inv.id}`, tag: 't-' + inv.id, lang: 'ar' });
  if (st === 404 || st === 410) await db(['HDEL', K.hpush(inv.id), id]);
  return { ok: st >= 200 && st < 300 };
};
// On iPhone alerts only reach a home-screen app, and that app doesn't share Safari's storage, so the one added from
// «دعواتي» opens on this invitation's own management link.
A.hman = async (req, q, b, res) => {
  const inv = await loadInv(q.id);
  hostOk(inv, q.key);
  res.setHeader('Content-Type', 'application/manifest+json; charset=utf-8');
  res.setHeader('Cache-Control', 'no-store');
  res.status(200).send(JSON.stringify({
    name: 'دعواتي | طلّة', short_name: 'دعواتي', lang: 'ar', dir: 'rtl', id: '/dashboard', start_url: `/dashboard#k=${inv.id}.${q.key}`, scope: '/', display: 'standalone',
    background_color: '#140A33', theme_color: '#140A33', icons: [{ src: '/assets/icon-180.png', sizes: '180x180', type: 'image/png' }, { src: '/assets/icon-512.png', sizes: '512x512', type: 'image/png' }]
  }));
  return undefined;
};

// ------------------------------------------------------------------ «أسامي من أهلكم»: relatives add their own guests by link
// Each side of the family brings its own guests. The hosts make a link for one person (the groom's mother, an aunt…):
// inv.helpers = [{ id, name, group, max, th, at, off }], up to 10. th is the sha256 of the link's secret; the secret itself
// goes back to the hosts once and lives only in the link, after the # (never in a server log or a referrer), and the
// relative's page sends it in POST bodies. The names they add wait in t:hx:<id>: entry id -> { h: link id, n, p (+ and
// digits), c (people, 0 = like other guests), at, st: new | in (added to the guest list) | no (the hosts passed) }.
// A relative sees the invitation's names, occasion and date and their own entries, nothing else.
const FAM_LINKS = 10;
const FAM_PER_LINK = 400;
const FAM_MAX = 1500;
// the same number written differently (+20 10…, 010…, 0020 10…) is one number, like the dashboard's own guest list
const famPhoneKey = (p) => { const d = String(p || '').replace(/\D/g, ''); return d.length > 9 ? d.slice(-9) : d; };
// the link's secret: 24 characters from the CSPRNG, without modulo bias (56 letters and digits, no look-alikes)
function famSecret(n = 24) {
  let s = '';
  while (s.length < n) for (const x of crypto.randomBytes(n * 2)) if (x < 224 && s.length < n) s += ABC62[x % 56];
  return s;
}
const famRows = (raw) => Object.entries(asObj(raw)).map(([id, v]) => ({ id, ...(jparse(v, {}) || {}) })).filter((x) => x.h && x.n);
const famPub = (l) => ({ id: l.id, name: l.name, group: l.group || '', max: l.max || 0, at: l.at || 0, off: l.off || 0 });
// what the hosts see: each link (never its hash) with how many names it sent and how many wait, and the waiting names
function famHost(inv, raw) {
  const rows = famRows(raw);
  const links = (inv.helpers || []).map((l) => {
    const mine = rows.filter((x) => x.h === l.id);
    return { ...famPub(l), sent: mine.length, wait: mine.filter((x) => x.st === 'new').length, added: mine.filter((x) => x.st === 'in').length };
  });
  const ids = new Set(links.map((l) => l.id));
  const wait = rows.filter((x) => x.st === 'new' && ids.has(x.h)).sort((a, b) => a.at - b.at).map((x) => ({ id: x.id, h: x.h, n: x.n, p: x.p || '', c: x.c || 0, at: x.at || 0 }));
  return { links, wait };
}
// what the relative sees of their own names: waiting («وصل», and they can take it back) or on the guest list («اتضاف»).
// A name the hosts passed on still reads as received.
const famMine = (raw, hid) => famRows(raw).filter((x) => x.h === hid).sort((a, b) => a.at - b.at)
  .map((x) => ({ id: x.id, n: x.n, p: x.p || '', c: x.c || 0, st: x.st === 'in' ? 'in' : 'new', rm: x.st === 'new' }));
// the invitation as the relative's page shows it: names (the bride's left out when the hosts hide it), occasion and date
function famInv(inv) {
  const d = inv.data || {};
  const two = ['wedding', 'engage', 'katb'].includes(d.occ) && !!d.n2;
  const hide = !!(d.hideBride && d.n2);
  const k = inv.news ? inv.news.k : '';
  return { occ: OCCS.includes(d.occ) ? d.occ : 'wedding', n1: str(hide ? d.n2 : d.n1, 60), n2: two && !hide ? str(d.n2, 60) : '', date: k === 'wait' || k === 'off' ? '' : str(d.date, 10), lang: d.lang === 'en' ? 'en' : 'ar', design: str(d.design, 30) };
}
const famClosed = (inv) => eventOver(inv) || !!(inv.news && inv.news.k === 'off');
// a relative's link: the invitation, the link, and its secret checked by hash in constant time. Unknown, wrong or stopped: 403
async function famLink(req, b, lim) {
  await limit(req, lim, lim === 'famr' ? 90 : 60);
  let inv;
  try { inv = await loadInv(str(b.id, 16)); } catch (e) { fail(403, 'closed'); }
  const l = (inv.helpers || []).find((x) => x.id === str(b.h, 12));
  const tok = str(b.t, 80);
  const want = Buffer.from(String((l && l.th) || ''), 'hex');
  const got = Buffer.from(sha(tok), 'hex');
  if (!l || !tok || want.length !== got.length || !crypto.timingSafeEqual(want, got) || l.off) fail(403, 'closed');
  return { inv, l };
}
A.famget = async (req, q, b) => {
  const { inv, l } = await famLink(req, b, 'famr');
  const raw = await db(['HGETALL', K.fam(inv.id)]);
  return { inv: famInv(inv), name: l.name, max: l.max || 0, over: eventOver(inv), off: !!(inv.news && inv.news.k === 'off'), mine: famMine(raw, l.id) };
};
A.famadd = async (req, q, b) => {
  const { inv, l } = await famLink(req, b, 'famw');
  if (famClosed(inv)) fail(409, 'over');
  const rows = famRows(await db(['HGETALL', K.fam(inv.id)]));
  const mine = rows.filter((x) => x.h === l.id);
  // a number they already sent, or a name they already sent without a number, isn't added twice
  const phones = new Set(mine.map((x) => famPhoneKey(x.p)).filter(Boolean));
  const names = new Set(mine.map((x) => x.n));
  let room = Math.min(FAM_PER_LINK - mine.length, FAM_MAX - rows.length);
  const now = Date.now();
  const flat = [];
  let added = 0; let dup = 0; let full = 0;
  for (const x of Array.isArray(b.list) ? b.list.slice(0, FAM_PER_LINK) : []) {
    const p = telOf(x && x.p);
    const n = line1(x && x.n, 60) || p;
    if (!n) continue;
    const k = famPhoneKey(p);
    if (k ? phones.has(k) : names.has(n)) { dup++; continue; }
    if (room <= 0) { full++; continue; }
    if (k) phones.add(k);
    names.add(n);
    flat.push(rid(10), JSON.stringify({ h: l.id, n, p, c: pint(x.c, 0, 20), at: now + added, st: 'new' }));
    added++; room--;
  }
  if (flat.length) {
    await dbp([['HSET', K.fam(inv.id), ...flat], ['EXPIRE', K.fam(inv.id), 400 * DAY]]);
    // the hosts' phones: how many of this relative's names wait now; the first rings, the next ten minutes update it quietly
    const quiet = !(await db(['SET', 't:hpq:' + inv.id + ':f' + l.id, '1', 'EX', 600, 'NX']));
    await hostsHear(inv, { kind: 'fam', who: l.name, h: l.id, n: mine.filter((x) => x.st === 'new').length + added, quiet });
  }
  const raw = await db(['HGETALL', K.fam(inv.id)]);
  return { added, dup, full, mine: famMine(raw, l.id) };
};
// a relative takes back a name that is still waiting (their own only)
A.famdel = async (req, q, b) => {
  const { inv, l } = await famLink(req, b, 'famw');
  if (famClosed(inv)) fail(409, 'over');
  const eid = str(b.e, 16);
  const cur = jparse(await db(['HGET', K.fam(inv.id), eid]));
  if (cur && cur.h === l.id) {
    if (cur.st !== 'new') fail(409, 'added');
    await db(['HDEL', K.fam(inv.id), eid]);
  }
  return { mine: famMine(await db(['HGETALL', K.fam(inv.id)]), l.id) };
};
// the hosts make a link for one person: their name as the hosts call them, the group their names go into, and how many
// people each of their guests may bring (0 = like other guests). The secret comes back this once.
A.famnew = async (req, q, b) => {
  await limit(req, 'famh', 30);
  const inv = await hostInv(b);
  if (famClosed(inv)) fail(409, 'over');
  const name = line1(b.name, 40);
  if (!name) fail(400, 'name');
  let list = inv.helpers || [];
  if (list.filter((x) => !x.off).length >= FAM_LINKS) fail(409, 'max links');
  let rows = null;
  if (list.length >= FAM_LINKS) {
    // a stopped link with nothing left to review makes room (its names go with it)
    rows = famRows(await db(['HGETALL', K.fam(inv.id)]));
    const drop = list.filter((x) => x.off && !rows.some((r) => r.h === x.id && r.st === 'new')).sort((a2, b2) => a2.off - b2.off).slice(0, list.length - FAM_LINKS + 1);
    if (list.length - drop.length >= FAM_LINKS) fail(409, 'max links');
    const gone = new Set(drop.map((x) => x.id));
    list = list.filter((x) => !gone.has(x.id));
    const dead = rows.filter((r) => gone.has(r.h)).map((r) => r.id);
    if (dead.length) await db(['HDEL', K.fam(inv.id), ...dead]);
  }
  let id = '';
  while (!id || list.some((x) => x.id === id)) id = rid(6);
  const tok = famSecret(24);
  const l = { id, name, group: line1(b.group, 40), max: pint(b.max, 0, 20), th: sha(tok), at: Date.now(), off: 0 };
  inv.helpers = [...list, l];
  await saveInv(inv);
  return { link: famPub(l), t: tok, fam: famHost(inv, await db(['HGETALL', K.fam(inv.id)])) };
};
// the hosts stop a link: it takes no more names and its page shows a polite closed message
A.famoff = async (req, q, b) => {
  await limit(req, 'famh', 30);
  const inv = await hostInv(b);
  const l = (inv.helpers || []).find((x) => x.id === str(b.h, 12));
  if (!l) fail(404, 'link');
  if (!l.off) { l.off = Date.now(); await saveInv(inv); }
  return { fam: famHost(inv, await db(['HGETALL', K.fam(inv.id)])) };
};
// the hosts reviewed the names: the ones they added to their guest list (in) and the ones they passed on (no)
A.famset = async (req, q, b) => {
  await limit(req, 'famh', 30);
  const inv = await hostInv(b);
  const raw = asObj(await db(['HGETALL', K.fam(inv.id)]));
  const flat = [];
  for (const [st, ids] of [['in', b.in], ['no', b.no]]) {
    for (const eid of new Set((Array.isArray(ids) ? ids.slice(0, FAM_MAX) : []).map((x) => str(x, 16)))) {
      const cur = Object.prototype.hasOwnProperty.call(raw, eid) ? jparse(raw[eid]) : null;
      if (cur && cur.st === 'new') { cur.st = st; flat.push(eid, JSON.stringify(cur)); raw[eid] = flat[flat.length - 1]; }
    }
  }
  if (flat.length) await db(['HSET', K.fam(inv.id), ...flat]);
  return { fam: famHost(inv, raw) };
};

const WRITE = new Set(['famnew', 'famoff', 'famset', 'famget', 'famadd', 'famdel', 'news', 'hpushq', 'hpush', 'hpushdel', 'hpushtest', 'pushsub', 'pushdel', 'pushtest','submit', 'more', 'mdecide', 'work', 'rsvp', 'gift', 'giftoff', 'giftrel', 'media', 'save', 'mdel', 'checkin', 'decide', 'setconfig', 'songput', 'wasend', 'setup', 'login', 'logout', 'passwd', 'useradd', 'userdel', 'partnerput', 'partnerdel', 'payout', 'hit', 'aedit', 'adel', 'dzput', 'dzdel', 'gput', 'gdel', 'signup', 'ssave', 'sphoto', 'sphdel', 'spay', 'smsg', 'sdecide']);

module.exports = async function handler(req, res) {
  const q = req.query || {};
  const a = String(q.a || '');
  res.setHeader('X-Robots-Tag', 'noindex');
  try {
    const fn = Object.prototype.hasOwnProperty.call(A, a) ? A[a] : null;
    if (!fn) fail(404, 'unknown action');
    if (WRITE.has(a) && req.method !== 'POST') fail(405, 'POST only');
    let b = req.body || {};
    if (typeof b === 'string') b = jparse(b, {});
    const out = await fn(req, q, b, res);
    if (out === undefined) return;
    if (!res.getHeader('Cache-Control')) res.setHeader('Cache-Control', 'no-store');
    res.status(200).json(out);
  } catch (e) {
    const code = e instanceof HttpError ? e.code : 500;
    if (code === 500) console.error(a, e);
    res.setHeader('Cache-Control', 'no-store');
    res.status(code).json({ error: e instanceof HttpError ? e.message : 'server' });
  }
};
