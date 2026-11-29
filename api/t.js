// Talla backend: one Vercel Node function, no dependencies.
// Storage: Upstash Redis over its REST API (env KV_REST_API_URL / KV_REST_API_TOKEN,
// set automatically when the Upstash integration is connected to the Vercel project).
//
//   /api/t?a=<action>
//
// Public:  health, inv, rsvp, gift, media, album, m, gate
// Host:    submit, host, save, mdel, checkin (host key or door key), door
// Admin:   orders, proof, decide, stats   (Authorization: Bearer <admin key>)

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
const SRC = ['wa', 'ig', 'tt', 'fb', 'sms', 'qr', 'link', 'x'];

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

const K = {
  inv: (id) => 't:inv:' + id,
  proof: (id) => 't:proof:' + id,
  guests: (id) => 't:g:' + id, // public: gid -> {n, t, m}
  hostGuests: (id) => 't:hd:' + id, // private full guest list
  rsvp: (id) => 't:rsvp:' + id,
  opens: (id) => 't:open:' + id,
  openAt: (id) => 't:openat:' + id,
  checkin: (id) => 't:ci:' + id,
  album: (id) => 't:al:' + id,
  albumMeta: (id) => 't:mm:' + id,
  media: (mid) => 't:m:' + mid,
  gifts: (id) => 't:gf:' + id,
  song: (id, i) => 't:song:' + id + ':' + i,
  songMeta: (id) => 't:songm:' + id,
  orders: 't:orders',
  config: 't:cfg'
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
function adminOk(req) {
  const h = String(req.headers.authorization || '');
  const key = h.startsWith('Bearer ') ? h.slice(7) : '';
  if (!key || sha(key) !== ADMIN_HASH) fail(403, 'wrong admin key');
}

async function limit(req, action, max) {
  const ip = String(req.headers['x-forwarded-for'] || req.headers['x-real-ip'] || 'ip').split(',')[0].trim();
  const k = `t:rl:${action}:${ip}:${Math.floor(Date.now() / 60000)}`;
  const [n] = await dbp([['INCR', k], ['EXPIRE', k, 120]]);
  if (n > max) fail(429, 'slow down');
}

function cleanData(d) {
  if (!d || typeof d !== 'object') fail(400, 'no data');
  const keep = ['occ', 'n1', 'n2', 'design', 'opener', 'still', 'music', 'songV', 'font', 'hijri', 'hideBride', 'date', 'time', 'venue', 'address', 'map', 'message', 'hosts', 'program', 'story', 'lang', 'faq', 'gifts', 'cash', 'contact', 'dress', 'album', 'rsvpBy'];
  const out = {};
  for (const k of keep) if (d[k] !== undefined) out[k] = d[k];
  const s = JSON.stringify(out);
  if (s.length > MAX_DATA) fail(413, 'too big');
  return out;
}
function summary(inv) {
  const d = inv.data || {};
  return { id: inv.id, status: inv.st, note: inv.note || '', created: inv.created, paidAt: inv.paidAt || null, occ: d.occ, n1: d.n1, n2: d.n2, date: d.date, design: d.design, pay: inv.pay || null };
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
  const partner = pay.ref ? partnerOf(jparse(await db(['GET', K.config]), {}) || {}, pay.ref) : null;
  if (partner) { p.ref = partner.code; p.disc = partner.disc; p.comm = partner.comm; }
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
  await dbp([
    ['SET', K.inv(inv.id), JSON.stringify(inv)],
    ['SET', K.proof(inv.id), proof, 'EX', 200 * DAY],
    ['ZADD', K.orders, now, inv.id]
  ]);
  return { id: inv.id, key, dk, status: inv.st };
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
  return { status: 'live', id: inv.id, data: inv.data, guest, gifts, mine: rRaw ? jparse(rRaw) : null };
};

A.rsvp = async (req, q, b) => {
  await limit(req, 'rsvp', 30);
  const inv = await loadInv(b.id);
  if (inv.st !== 'live') fail(409, 'not live');
  const s = ['yes', 'no', 'maybe'].includes(b.s) ? b.s : fail(400, 'status');
  const name = str(b.name, 60).trim();
  let gid = str(b.gid, 24);
  if (gid) { const ok = await db(['HEXISTS', K.guests(inv.id), gid]); if (!ok) gid = ''; }
  if (!gid && !name) fail(400, 'name');
  const field = gid || 'x:' + sha(name.toLowerCase()).slice(0, 12);
  const r = { n: name, s, c: s === 'yes' ? Math.min(20, Math.max(1, parseInt(b.c, 10) || 1)) : 0, note: str(b.note, 400), at: Date.now(), gid: gid || null };
  await db(['HSET', K.rsvp(inv.id), field, JSON.stringify(r)]);
  return { ok: true };
};

A.gift = async (req, q, b) => {
  await limit(req, 'gift', 20);
  const inv = await loadInv(b.id);
  if (inv.st !== 'live') fail(409, 'not live');
  const gifts = (inv.data && inv.data.gifts) || [];
  const gift = str(b.gift, 24);
  if (!gifts.some((g) => g.id === gift)) fail(404, 'gift');
  const ok = await db(['HSETNX', K.gifts(inv.id), gift, JSON.stringify({ by: str(b.name, 60), at: Date.now() })]);
  return { ok: !!ok, taken: !ok };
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
    await dbp([['HSET', K.albumMeta(inv.id), mid, JSON.stringify({ k: 'w', by, at: Date.now(), text })], ['LPUSH', K.album(inv.id), mid]]);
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
  await dbp([
    ['SET', K.media(mid), JSON.stringify({ mime, d: data }), 'EX', 400 * DAY],
    ['HSET', K.albumMeta(inv.id), mid, JSON.stringify(meta)],
    ['LPUSH', K.album(inv.id), mid]
  ]);
  return { mid };
};

A.album = async (req, q) => {
  const inv = await loadInv(q.id);
  if (inv.st !== 'live') return { items: [] };
  const ids = (await db(['LRANGE', K.album(inv.id), 0, 299])) || [];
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
      const desc = (guestName ? `دعوة خاصة لـ ${guestName}. ` : '') + [d.date, d.venue].filter(Boolean).join(' · ') + ' — افتح الدعوة وأكّد حضورك.';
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
  const p = partnerOf(jparse(await db(['GET', K.config]), {}) || {}, q.code);
  return p ? { ok: true, code: p.code, name: p.name, disc: p.disc } : { ok: false };
};

// the full settings for the admin page, partners included
A.adminconfig = async (req) => {
  adminOk(req);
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
  const [hd, rs, op, oa, ci, gf, al] = await dbp([
    ['GET', K.hostGuests(id)], ['HGETALL', K.rsvp(id)], ['HGETALL', K.opens(id)], ['HGETALL', K.openAt(id)],
    ['HGETALL', K.checkin(id)], ['HGETALL', K.gifts(id)], ['LLEN', K.album(id)]
  ]);
  const rsvps = {};
  for (const [k, v] of Object.entries(asObj(rs))) rsvps[k] = jparse(v, {});
  const gifts = {};
  for (const [k, v] of Object.entries(asObj(gf))) gifts[k] = jparse(v, {});
  const opens = {};
  for (const [k, v] of Object.entries(asObj(op))) opens[k] = Number(v) || 0;
  const checkins = {};
  for (const [k, v] of Object.entries(asObj(ci))) checkins[k] = Number(v) || 0;
  const openAt = {};
  for (const [k, v] of Object.entries(asObj(oa))) openAt[k] = Number(v) || 0;
  return { ...summary(inv), data: inv.data, guests: jparse(hd, null), rsvps, opens, openAt, checkins, gifts, albumCount: Number(al) || 0 };
};

A.save = async (req, q, b) => {
  const inv = await loadInv(b.id);
  hostOk(inv, b.key);
  const ops = [];
  if (b.inv) {
    const next = cleanData(b.inv);
    // after activation the names and occasion stay as paid for; date, place and everything else can change
    if (inv.st === 'live' && inv.data) { next.n1 = inv.data.n1; next.n2 = inv.data.n2; next.occ = inv.data.occ; }
    inv.data = next; inv.updated = Date.now(); ops.push(['SET', K.inv(inv.id), JSON.stringify(inv)]);
  }
  if (Array.isArray(b.guests)) {
    const guests = b.guests.slice(0, 3000).map((g) => ({
      id: str(g.id, 24), name: str(g.name, 60), phone: str(g.phone, 30), group: str(g.group, 40), table: str(g.table, 12), max: Math.min(20, Math.max(0, parseInt(g.max, 10) || 0)), status: str(g.status, 10), count: Math.min(20, Math.max(0, parseInt(g.count, 10) || 0)), sentAt: Number(g.sentAt) || 0
    })).filter((g) => g.id && g.name);
    const s = JSON.stringify(guests);
    if (s.length > 900000) fail(413, 'too many');
    ops.push(['SET', K.hostGuests(inv.id), s], ['DEL', K.guests(inv.id)]);
    if (guests.length) {
      const flat = [];
      for (const g of guests) flat.push(g.id, JSON.stringify({ n: g.name, t: g.table || undefined, m: g.max || undefined }));
      ops.push(['HSET', K.guests(inv.id), ...flat]);
    }
  }
  await dbp(ops);
  return { ok: true };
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
  adminOk(req);
  const ids = (await db(['ZRANGE', K.orders, 0, 299, 'REV'])) || [];
  if (!ids.length) return { orders: [] };
  const raw = await db(['MGET', ...ids.map(K.inv)]);
  const orders = raw.map((x) => jparse(x)).filter((x) => x && x.st).map(summary);
  return { orders: q.st ? orders.filter((o) => o.status === q.st) : orders };
};

A.proof = async (req, q) => {
  adminOk(req);
  const p = await db(['GET', K.proof(str(q.id, 16))]);
  return { proof: p || null };
};

A.decide = async (req, q, b) => {
  adminOk(req);
  const inv = await loadInv(b.id);
  if (b.action === 'approve') { inv.st = 'live'; inv.paidAt = Date.now(); inv.note = ''; }
  else if (b.action === 'reject') { inv.st = 'rejected'; inv.note = str(b.note, 300) || 'التحويل مش واضح، ابعت صورة تانية.'; }
  else fail(400, 'action');
  await saveInv(inv);
  return summary(inv);
};

A.setconfig = async (req, q, b) => {
  adminOk(req);
  const c = jparse(await db(['GET', K.config]), {}) || {};
  if (b.meta !== undefined) c.meta = str(b.meta, 30).replace(/\D/g, '');
  if (b.tiktok !== undefined) c.tiktok = str(b.tiktok, 40).replace(/[^A-Za-z0-9]/g, '');
  if (b.pay) c.pay = { instapay: str(b.pay.instapay, 60), vf: str(b.pay.vf, 20), name: str(b.pay.name, 60), intl: str(b.pay.intl, 600) };
  if (Array.isArray(b.partners)) {
    const seen = new Set();
    c.partners = b.partners.slice(0, 300).map((x) => ({ code: pcode(x && x.code), name: str(x && x.name, 60), phone: str(x && x.phone, 30), disc: pint(x && x.disc, 0, 50), comm: pint(x && x.comm, 0, 60), on: !(x && x.on === false), since: Number(x && x.since) || Date.now() }))
      .filter((x) => x.code.length >= 3 && !seen.has(x.code) && seen.add(x.code));
  }
  await db(['SET', K.config, JSON.stringify(c)]);
  return c;
};

A.stats = async (req) => {
  adminOk(req);
  const ids = (await db(['ZRANGE', K.orders, 0, -1])) || [];
  const raw = ids.length ? await db(['MGET', ...ids.map(K.inv)]) : [];
  const all = raw.map((x) => jparse(x)).filter((x) => x && x.st);
  const by = { pending: 0, live: 0, rejected: 0 };
  let revenue = 0;
  for (const i of all) { by[i.st] = (by[i.st] || 0) + 1; if (i.st === 'live' && i.pay && i.pay.cur === 'EGP') revenue += i.pay.amount || 0; }
  return { total: all.length, ...by, revenueEGP: revenue };
};

// ------------------------------------------------------------------ handler
const WRITE = new Set(['submit', 'rsvp', 'gift', 'media', 'save', 'mdel', 'checkin', 'decide', 'setconfig', 'songput', 'wasend']);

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
