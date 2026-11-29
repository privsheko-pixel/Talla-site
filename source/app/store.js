// Local data layer. Everything lives in this browser for now; swap these functions for API calls
// when a backend (accounts, RSVP collection, payments) is connected.
const KEY = 'talla.invites.v1';
export const newId = () => Math.random().toString(36).slice(2, 10);

const read = (k, d) => { try { return JSON.parse(localStorage.getItem(k)) ?? d; } catch (e) { return d; } };
const write = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) { /* storage full or blocked */ } };

export const listInvites = () => read(KEY, []);
export const getInvite = (id) => listInvites().find((x) => x.id === id) || null;
export function saveInvite(inv) {
  const all = listInvites();
  const i = all.findIndex((x) => x.id === inv.id);
  const next = { ...inv, updatedAt: Date.now() };
  if (i >= 0) all[i] = next; else all.unshift(next);
  write(KEY, all);
  return next;
}
export function deleteInvite(id) { write(KEY, listInvites().filter((x) => x.id !== id)); }

export function defaultDate() {
  const d = new Date(Date.now() + 1000 * 60 * 60 * 24 * 75);
  return d.toISOString().slice(0, 10);
}

export function blankInvite(occ = 'wedding') {
  return {
    id: newId(), occ, n1: '', n2: '', design: 'velvet', opener: 'curtain', date: defaultDate(), time: '20:00',
    venue: '', address: '', map: '', message: '', hosts: '', program: [], story: [], lang: 'ar', addons: [],
    status: 'draft', guests: [], createdAt: Date.now()
  };
}

/* ---------- guests & replies (local) ---------- */
export function addGuests(inv, lines) {
  const out = [];
  lines.forEach((raw) => {
    const t = raw.trim();
    if (!t) return;
    const m = t.match(/^(.*?)[\s,،:\-]*((?:\+|00)?\d[\d\s-]{7,})$/);
    const name = (m ? m[1] : t).trim() || t;
    const phone = m ? m[2].replace(/[\s-]/g, '') : '';
    out.push({ id: newId(), name, phone, group: '', status: 'pending', count: 0, checkedIn: false });
  });
  return { ...inv, guests: [...(inv.guests || []), ...out] };
}

export const rsvpKey = (id) => 'talla.rsvp.' + id;
export const getMyRsvp = (id) => read(rsvpKey(id), null);
export const saveMyRsvp = (id, r) => write(rsvpKey(id), { ...r, at: Date.now() });

/* ---------- share links: invitation packed into the URL ---------- */
const FIELDS = [['occ', 'o'], ['n1', 'a'], ['n2', 'b'], ['design', 'd'], ['opener', 'p'], ['date', 't'], ['time', 'h'], ['venue', 'v'], ['address', 'ad'], ['map', 'm'], ['message', 'ms'], ['hosts', 'ho'], ['program', 'pr'], ['story', 'st'], ['lang', 'l'], ['id', 'i'], ['phone', 'ph']];

const b64u = (u8) => { let s = ''; for (let i = 0; i < u8.length; i++) s += String.fromCharCode(u8[i]); return btoa(s).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, ''); };
const unb64u = (s) => { s = s.replace(/-/g, '+').replace(/_/g, '/'); while (s.length % 4) s += '='; const bin = atob(s); const u = new Uint8Array(bin.length); for (let i = 0; i < bin.length; i++) u[i] = bin.charCodeAt(i); return u; };
async function pipe(u8, Stream) { const s = new Stream('deflate-raw'); const w = s.writable.getWriter(); w.write(u8); w.close(); return new Uint8Array(await new Response(s.readable).arrayBuffer()); }

export async function encodeInvite(inv) {
  const o = {};
  FIELDS.forEach(([k, s]) => { const v = inv[k]; if (v !== undefined && v !== '' && !(Array.isArray(v) && !v.length)) o[s] = v; });
  const u8 = new TextEncoder().encode(JSON.stringify(o));
  if (typeof CompressionStream !== 'undefined') {
    try { return 'z' + b64u(await pipe(u8, CompressionStream)); } catch (e) { /* fall through */ }
  }
  return 'p' + b64u(u8);
}
export async function decodeInvite(code) {
  if (!code) return null;
  try {
    let u8 = unb64u(code.slice(1));
    if (code[0] === 'z') u8 = await pipe(u8, DecompressionStream);
    const o = JSON.parse(new TextDecoder().decode(u8));
    const inv = {};
    FIELDS.forEach(([k, s]) => { if (o[s] !== undefined) inv[k] = o[s]; });
    return inv;
  } catch (e) { return null; }
}
export async function shareUrl(inv, guest) {
  const code = await encodeInvite(inv);
  const base = (typeof location !== 'undefined' ? location.origin : '') + '/i#' + code;
  return guest ? base + '~' + encodeURIComponent(guest) : base;
}

/* ---------- demo data for an empty dashboard ---------- */
const DEMO_NAMES = ['خالتو منى', 'عمرو وهبة', 'دينا وجوزها', 'عم صلاح', 'مروة صاحبة سلمى', 'كريم ومراته', 'تيتا فاطمة', 'هند', 'محمود عبد الله', 'سارة', 'أحمد سمير', 'ريم', 'عائلة الشافعي', 'نهى', 'باسم', 'ليلى', 'يوسف', 'جيران الدور التالت', 'شيرين', 'حسام'];
export function demoInvite() {
  const st = ['yes', 'yes', 'yes', 'maybe', 'yes', 'opened', 'yes', 'no', 'sent', 'yes', 'yes', 'pending', 'yes', 'opened', 'yes', 'maybe', 'yes', 'sent', 'yes', 'yes'];
  return {
    ...blankInvite('wedding'), id: 'demo', n1: 'سلمى', n2: 'آدم', design: 'velvet', opener: 'curtain', date: '2027-05-13', time: '20:00',
    venue: 'قاعة النيل، المعادي', address: 'كورنيش المعادي، القاهرة', status: 'published', demo: true,
    guests: DEMO_NAMES.map((n, i) => ({ id: 'g' + i, name: n, phone: '', group: i < 7 ? 'العيلة' : i < 14 ? 'الصحاب' : 'الجيران', status: st[i], count: st[i] === 'yes' ? 1 + (i % 4) : 0, checkedIn: i % 5 === 0 && st[i] === 'yes' }))
  };
}
