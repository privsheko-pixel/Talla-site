// Data layer. Drafts live in this browser; once submitted, invitations live on the server
// (id = sid) and this browser keeps the host key that unlocks them.
import { api } from './api.js';
import { musicFor, musicForDesign, DESIGNS, styleOf, homeStyle } from './designs.js';
import { LINES, MESSAGES } from './wording.js';
import { EN } from './i18n.js';
import { cleanAsks } from './asks.js';
import { cleanColors } from './partycolors.js';

const KEY = 'talla.invites.v1';
const ABC = 'abcdefghijkmnpqrstuvwxyz23456789';
export const newId = (n = 8) => { const a = new Uint8Array(n); crypto.getRandomValues(a); return Array.from(a, (x) => ABC[x % ABC.length]).join(''); };

const read = (k, d) => { try { return JSON.parse(localStorage.getItem(k)) ?? d; } catch (e) { return d; } };
const write = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); return true; } catch (e) { return false; } };
export const ls = { read, write };

export const listInvites = () => read(KEY, []);
export const getInvite = (id) => listInvites().find((x) => x.id === id || (x.sid && x.sid === id)) || null;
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
    id: newId(), occ, n1: '', n2: '', design: 'velvet', opener: 'curtain', still: false, music: musicFor(occ), font: '', hijri: !EN, hideBride: false,
    date: defaultDate(), time: '20:00', venue: '', address: '', map: '', stream: '', stay: [], ride: '', message: '', hosts: '', dress: '', contact: '',
    program: [], story: [], faq: [], asks: [], gifts: [], cash: '', album: true, rsvpBy: '', lang: EN ? 'en' : 'ar', addons: [],
    status: 'draft', guests: [], createdAt: Date.now()
  };
}

export const CONTENT = ['occ', 'n1', 'n2', 'design', 'opener', 'still', 'music', 'songV', 'font', 'hijri', 'hideBride', 'date', 'time', 'venue', 'address', 'map', 'stream', 'stay', 'ride', 'message', 'hosts', 'program', 'story', 'lang', 'faq', 'asks', 'gifts', 'cash', 'contact', 'dress', 'colors', 'album', 'rsvpBy', 'line', 'lineEn', 'split'];
export const content = (inv) => {
  const o = {};
  for (const k of CONTENT) if (inv[k] !== undefined) o[k] = inv[k];
  o.program = (o.program || []).filter((p) => p && (p.title || p.time));
  o.story = (o.story || []).filter((p) => p && (p.text || p.year));
  o.faq = (o.faq || []).filter((p) => p && p.q && p.a);
  o.asks = cleanAsks(o.asks);
  o.gifts = (o.gifts || []).filter((g) => g && g.name);
  o.stay = cleanStay(o.stay);
  if (o.ride !== undefined) o.ride = cleanRide(o.ride);
  // «ألوان الحفلة»: nothing when no colour is picked
  if (o.colors !== undefined) { const c = cleanColors(o.colors); if (c) o.colors = c; else delete o.colors; }
  return o;
};

/* ---------- guests ---------- */
const PHONE_RE = /((?:\+|00)?\d[\d\s-]{7,}\d)/;
export function parseGuests(text) {
  const out = [];
  String(text || '').split(/\r?\n/).forEach((raw) => {
    const line = raw.trim();
    if (!line) return;
    let cells = line.includes('\t') ? line.split('\t') : line.includes(',') && line.split(',').length > 1 && PHONE_RE.test(line) ? line.split(',') : null;
    let name = ''; let phone = ''; let group = ''; let table = '';
    if (cells) {
      cells = cells.map((c) => c.trim());
      const pi = cells.findIndex((c) => PHONE_RE.test(c) && c.replace(/\D/g, '').length >= 8);
      if (pi >= 0) { phone = cells[pi].replace(/[\s-]/g, ''); cells.splice(pi, 1); }
      [name = '', group = '', table = ''] = cells;
    } else {
      const m = line.match(/^(.*?)[\s,،:\-]*((?:\+|00)?\d[\d\s-]{7,})$/);
      name = (m ? m[1] : line).trim() || line;
      phone = m ? m[2].replace(/[\s-]/g, '') : '';
    }
    if (!name || /^(name|الاسم|اسم)$/i.test(name)) return;
    out.push({ id: newId(6), name: name.slice(0, 60), phone, group: group.slice(0, 40), table: table.slice(0, 12), max: 0, status: 'pending', count: 0 });
  });
  return out;
}
export function addGuests(inv, text) {
  const add = parseGuests(text);
  const have = new Set((inv.guests || []).map((g) => g.name + '|' + g.phone));
  return { ...inv, guests: [...(inv.guests || []), ...add.filter((g) => !have.has(g.name + '|' + g.phone))] };
}

/* ---------- guests straight from the phone: the contact picker, a contacts file (vCard), or another invitation ---------- */
export const MAX_GUESTS = 3000;
// the same number written differently (+20 10…, 010…, 0020 10…) counts as one guest
export const phoneKey = (p) => { const d = String(p || '').replace(/\D/g, ''); return d.length > 9 ? d.slice(-9) : d; };
const cleanPhone = (p) => String(p || '').trim().replace(/[\s().\-\u200e\u200f\u202a-\u202e]/g, '').slice(0, 20);
// add {name, phone, group, max} people to the list, skipping anyone already on it (same number, or same name when there's no number)
export function mergeGuests(inv, people, group = '') {
  const have = inv.guests || [];
  const phones = new Set(have.map((g) => phoneKey(g.phone)).filter(Boolean));
  const names = new Set(have.map((g) => String(g.name || '').trim()));
  const add = [];
  for (const x of people) {
    if (have.length + add.length >= MAX_GUESTS) break;
    const phone = cleanPhone(x.phone);
    const name = String(x.name || '').replace(/\s+/g, ' ').trim().slice(0, 60) || phone;
    if (!name) continue;
    const k = phoneKey(phone);
    if (k ? phones.has(k) : names.has(name)) continue;
    if (k) phones.add(k);
    names.add(name);
    add.push({ id: newId(6), name, phone, group: String(x.group || group || '').trim().slice(0, 40), table: '', max: Math.min(20, Math.max(0, parseInt(x.max, 10) || 0)), status: 'pending', count: 0 });
  }
  return { ...inv, guests: [...have, ...add] };
}

// Android Chrome lets the page open the phone's own contact list and pick many at once
export const canPickContacts = () => typeof navigator !== 'undefined' && 'contacts' in navigator && typeof window !== 'undefined' && 'ContactsManager' in window;
export async function pickContacts() {
  const list = await navigator.contacts.select(['name', 'tel'], { multiple: true });
  return (list || []).map((c) => {
    const tels = (c.tel || []).map(cleanPhone).filter(Boolean);
    return { name: (c.name || []).find((n) => n && n.trim()) || '', phone: tels.find((t) => /^(\+|00)?(20)?0?1[0125]\d{8}$/.test(t)) || tels[0] || '' };
  }).filter((c) => c.name || c.phone);
}

// contacts exported as a .vcf file (iPhone: Contacts > Lists > Export; Android: Contacts > Export)
const qpDecode = (s) => {
  const bytes = [];
  for (let i = 0; i < s.length; i++) {
    if (s[i] === '=' && /^[0-9A-Fa-f]{2}$/.test(s.substr(i + 1, 2))) { bytes.push(parseInt(s.substr(i + 1, 2), 16)); i += 2; } else bytes.push(s.charCodeAt(i) & 255);
  }
  try { return new TextDecoder('utf-8').decode(new Uint8Array(bytes)); } catch (e) { return s; }
};
const vUnesc = (s) => String(s || '').replace(/\\n/gi, ' ').replace(/\\([,;:\\])/g, '$1').replace(/\s+/g, ' ').trim();
// split a structured value on ; that isn't escaped (no regex lookbehind: older iPhones can't parse it)
const vSplit = (v) => {
  const out = [''];
  for (let i = 0; i < v.length; i++) {
    if (v[i] === '\\' && i + 1 < v.length) { out[out.length - 1] += v[i] + v[i + 1]; i++; } else if (v[i] === ';') out.push(''); else out[out.length - 1] += v[i];
  }
  return out;
};
export const isVcf = (text) => /BEGIN:VCARD/i.test(String(text || '').slice(0, 4000));
export function parseVcf(text) {
  const lines = [];
  for (const l of String(text || '').replace(/\r\n?/g, '\n').split('\n')) {
    const last = lines.length - 1;
    if (last >= 0 && /^[ \t]/.test(l)) lines[last] += l.slice(1);
    else if (last >= 0 && /QUOTED-PRINTABLE/i.test(lines[last].split(':')[0]) && /=$/.test(lines[last])) lines[last] = lines[last].slice(0, -1) + l.trim();
    else lines.push(l);
  }
  const out = [];
  let cur = null;
  for (const l of lines) {
    if (/^BEGIN:VCARD/i.test(l)) { cur = { fn: '', n: '', org: '', tels: [] }; continue; }
    if (/^END:VCARD/i.test(l)) {
      if (cur) {
        const tel = cur.tels.find((t) => t.cell) || cur.tels[0];
        const name = cur.fn || cur.n || cur.org;
        if (name || tel) out.push({ name, phone: tel ? tel.v : '' });
      }
      cur = null;
      continue;
    }
    const i = l.indexOf(':');
    if (!cur || i < 0) continue;
    const [prop, ...params] = l.slice(0, i).split(';');
    const key = prop.replace(/^item\d+\./i, '').toUpperCase();
    const p = params.join(';').toUpperCase();
    let v = l.slice(i + 1);
    if (/QUOTED-PRINTABLE/.test(p)) v = qpDecode(v);
    if (key === 'FN') cur.fn = vUnesc(v);
    else if (key === 'N') { const [fam, giv, mid, pre, suf] = vSplit(v).map(vUnesc); cur.n = [pre, giv, mid, fam, suf].filter(Boolean).join(' '); }
    else if (key === 'ORG') cur.org = vUnesc(vSplit(v)[0]);
    else if (key === 'TEL') { const t = cleanPhone(v.replace(/^tel:/i, '')); if (t) cur.tels.push({ v: t, cell: /CELL|MOBILE|IPHONE/.test(p) }); }
  }
  return out;
}

// the other invitations on this device that already have a guest list
export const guestListsBesides = (id) => listInvites().filter((x) => x.id !== id && !x.demo && (x.guests || []).length > 0);

/* ---------- links ---------- */
const origin = () => (typeof location !== 'undefined' ? location.origin : '');
/* ---------- live stream link: for guests who can't make it ---------- */
export const streamOk = (u) => /^https?:\/\/[^\s<>"'`]+\.[^\s<>"'`]+$/i.test(String(u || '').trim()) && String(u).trim().length <= 400;
const PLATFORMS = [[/(^|\.)(youtube\.com|youtu\.be)$/, 'يوتيوب', 'YouTube'], [/(^|\.)(facebook\.com|fb\.watch|fb\.com)$/, 'فيسبوك', 'Facebook'], [/(^|\.)instagram\.com$/, 'إنستجرام', 'Instagram'],
  [/(^|\.)tiktok\.com$/, 'تيك توك', 'TikTok'], [/(^|\.)zoom\.(us|com)$/, 'زووم', 'Zoom'], [/^meet\.google\.com$/, 'جوجل ميت', 'Google Meet'], [/(^|\.)snapchat\.com$/, 'سناب شات', 'Snapchat'], [/(^|\.)twitch\.tv$/, 'تويتش', 'Twitch']];
export function platformOf(u, lang = 'ar') {
  let host = '';
  try { host = new URL(String(u || '').trim()).hostname.toLowerCase(); } catch (e) { return ''; }
  const p = PLATFORMS.find(([re]) => re.test(host));
  return p ? (lang === 'en' ? p[2] : p[1]) : '';
}
// a link typed without https:// (youtube.com/live/...) gets it added
export const fixStream = (u) => { const v = String(u || '').trim(); return v && !/^[a-z]+:/i.test(v) && /^[\w-]+(\.[\w-]+)+(\/|$)/.test(v) ? 'https://' + v : v; };

/* ---------- «جايين من بعيد؟»: places to stay and getting there, for guests coming from another city or country ---------- */
// inv.stay = [{ name, note, link, phone }], up to STAY_MAX places; inv.ride = a few lines on the bus, parking or the nearest
// station. What guests see (and the server keeps) is a named place, a plain web link and a phone of + and digits.
export const STAY_MAX = 4;
const one = (v, max) => (typeof v === 'string' || typeof v === 'number' ? String(v).replace(/\s+/g, ' ').trim().slice(0, max) : '');
// + and digits (Arabic digits typed on an Arabic keyboard count); too short or too long is no number. +20 010… is +20 10…
export function telOf(p) {
  const s = String(p == null ? '' : p).replace(/[٠-٩]/g, (c) => String(c.charCodeAt(0) - 0x660)).replace(/[۰-۹]/g, (c) => String(c.charCodeAt(0) - 0x6f0)).trim();
  const d = s.replace(/\D/g, '');
  if (d.length < 5 || d.length > 15) return '';
  return ((/^\(?\+/.test(s) ? '+' : '') + d).replace(/^(\+|00)200(?=1[0125]\d{8}$)/, (m, a) => a + '20');
}
// the number for wa.me when it's a mobile WhatsApp can reach: an Egyptian one (010, 011, 012, 015, with or without +20),
// or one written with its country code in the Gulf and around; '' for a landline, a hotline or a local number from abroad
const MOBILE = /^(?:201[0125]\d{8}|9665\d{8}|9715\d{8}|965[569]\d{7}|974[3567]\d{7}|973[36]\d{7}|968[79]\d{7}|9627[789]\d{7}|961(?:3\d{6}|7[01689]\d{6}|81\d{6})|905\d{9}|212[67]\d{8}|447\d{9})$/;
export function waMobile(p) {
  let x = telOf(p);
  if (x.startsWith('+')) x = x.slice(1); else if (x.startsWith('00')) x = x.slice(2); else if (x.startsWith('0')) x = '20' + x.slice(1);
  return MOBILE.test(x) ? x : '';
}
export function cleanStay(list) {
  const out = [];
  for (const x of Array.isArray(list) ? list.slice(0, 20) : []) {
    const name = one(x && x.name, 80);
    if (!name) continue;
    const link = fixStream(typeof x.link === 'string' ? x.link : '');
    out.push({ name, note: one(x.note, 160), link: streamOk(link) ? link : '', phone: telOf(x.phone) });
    if (out.length >= STAY_MAX) break;
  }
  return out;
}
export const cleanRide = (v) => (typeof v === 'string' ? v.replace(/\r\n?/g, '\n').replace(/[^\S\n]+/g, ' ').replace(/ ?\n ?/g, '\n').replace(/\n{3,}/g, '\n\n').trim().slice(0, 500) : '');
// what an invitation has for guests from out of town, or null
export const farOf = (d) => { const stay = cleanStay(d && d.stay); const ride = cleanRide(d && d.ride); return stay.length || ride ? { stay, ride } : null; };

export const inviteUrl = (inv, g, src) => {
  if (!inv || !inv.sid) return '';
  const q = [];
  if (g) q.push('g=' + g.id);
  if (src) q.push('s=' + src);
  return `${origin()}/i/${inv.sid}${q.length ? '?' + q.join('&') : ''}`;
};
export const entryUrl = (inv, g) => `${origin()}/q/${inv.sid}/${g.id}`;
export const doorUrl = (inv) => `${origin()}/door#${inv.sid}.${inv.dk || ''}`;
export const wallUrl = (inv) => `${origin()}/w/${inv.sid}`;

/* ---------- server sync ---------- */
export async function submitInvite(inv, pay, proof) {
  const r = await api('submit', { body: { inv: content(inv), pay, proof, id: inv.sid || undefined, key: inv.sid ? inv.key : undefined } });
  const next = saveInvite({ ...inv, sid: r.id, key: r.key || inv.key, dk: r.dk || inv.dk, status: r.status, note: '', pay: { ...pay, at: Date.now() } });
  if (next.guests && next.guests.length) pushGuests(next).catch(() => {});
  return next;
}
export const pullHost = (inv) => api('host', { q: { id: inv.sid, key: inv.key } });
export const pushContent = (inv) => api('save', { body: { id: inv.sid, key: inv.key, inv: content(inv) } });
export const pushGuests = (inv) => api('save', { body: { id: inv.sid, key: inv.key, guests: (inv.guests || []).map(({ id, name, phone, group, table, max, status, count, sentAt, party, thankedAt, eveAt, liveAt, askAt, newsAt }) => ({ id, name, phone, group, table, max, status, count, sentAt, party, thankedAt, eveAt, liveAt, askAt, newsAt })), ...(inv.seating ? { seating: inv.seating } : null) } });

/* ---------- preview of a draft on the real guest page ---------- */
export const setPreview = (inv) => write('talla.preview', content(inv));
export const getPreview = () => read('talla.preview', null);

/* ---------- this guest's own reply (kept on their phone too) ---------- */
export const rsvpKey = (id) => 'talla.rsvp.' + id;
export const getMyRsvp = (id) => read(rsvpKey(id), null);
export const saveMyRsvp = (id, r) => write(rsvpKey(id), { ...r, at: r.at || Date.now() });

/* ---------- sample content ---------- */
const DEMO_EN = (design, occ, music, two) => {
  const names = { wedding: ['Salma', 'Adam'], engage: ['Mariam', 'Youssef'], katb: ['Nour', 'Omar'], henna: ['Salma', ''], sebou: ['Younis', ''], bday: ['Malak', ''], grad: ['Ziad', ''], gather: ['Family gathering', ''] }[occ] || ['Salma', 'Adam'];
  return {
    occ, n1: names[0], n2: two ? names[1] : '', design, opener: '', music: music || musicForDesign(DESIGNS.find((x) => x.id === design), occ), date: '2027-05-13', time: '20:00',
    venue: 'Nile Hall, Maadi', address: 'Maadi Corniche, Cairo', lang: 'en', dress: 'Evening wear',
    hosts: two ? 'The Shafei and Masry families' : '', message: 'With all our love, we invite you to share our joy. Your presence is the best gift.',
    program: [{ time: '18:00', title: 'Ceremony' }, { time: '20:00', title: 'Zaffa' }, { time: '21:30', title: 'Dinner' }],
    story: two ? [{ year: '2019', text: 'We first met at university' }, { year: '2024', text: 'Adam proposed by the sea in Alexandria' }, { year: '2027', text: 'And the big night is coming' }] : [],
    faq: [{ q: 'What is the dress code?', a: 'Evening wear, and light colors are welcome.' }, { q: 'Is there parking?', a: 'Yes, there is a free garage in front of the venue.' }, { q: 'Can I bring the kids?', a: 'Kids are welcome, and there is a corner for them.' }],
    asks: [two ? { id: 'a1', q: 'Do you need a seat on the bus?', o: ['Yes', 'No, we\'ll drive'] } : { id: 'a1', q: 'Are you bringing children?', o: ['Yes', 'No'] }],
    gifts: [{ id: 'g1', name: 'Coffee cup set', link: '' }, { id: 'g2', name: 'Electric blender', link: '' }, { id: 'g3', name: 'Living room rug', link: '' }],
    stream: 'https://www.youtube.com/live', cash: '', album: true, demo: true
  };
};
/* the Gulf demo: for a Gulf design, for a Gulf visitor on a classic design, or with ?v=gulf (?v=eg keeps it Egyptian).
   Names common in the design's country (a pan-Gulf or classic design takes the visitor's, else Saudi), a made-up hall in a
   real district, and the program, story, questions and gifts of a Gulf celebration. */
const GULF_ST = ['sa', 'kw', 'ae', 'gulf'];
const GULF_NAMES = {
  sa: { wedding: ['لمى', 'فارس'], engage: ['جود', 'ريان'], katb: ['نورة', 'بدر'], henna: ['دانة', ''], sebou: ['مالك', ''], bday: ['لين', ''], grad: ['مهند', ''], gather: ['جمعة العائلة', ''] },
  kw: { wedding: ['دانة', 'يوسف'], engage: ['نوف', 'طلال'], katb: ['شيخة', 'يعقوب'], henna: ['دلال', ''], sebou: ['بدر', ''], bday: ['لولوة', ''], grad: ['عبدالوهاب', ''], gather: ['جمعة العائلة', ''] },
  ae: { wedding: ['ميثاء', 'سيف'], engage: ['عفراء', 'مطر'], katb: ['ميرة', 'سعيد'], henna: ['شمسة', ''], sebou: ['حارب', ''], bday: ['حصة', ''], grad: ['عبيد', ''], gather: ['جمعة العائلة', ''] }
};
const GULF_PLACE = {
  sa: { venue: 'قاعة ليالي الخزامى', address: 'حي الملقا، الرياض', en: ['Lavender Nights Hall', 'Al Malqa, Riyadh'], hosts: 'عائلتي الصالح والعمر', sea: 'على بحر جدة' },
  kw: { venue: 'قاعة نسيم الخليج', address: 'منطقة الروضة، الكويت', en: ['Gulf Breeze Hall', 'Al Rawda, Kuwait City'], hosts: 'عائلتي النجار والخليل', sea: 'على بحر الخيران' },
  ae: { venue: 'قاعة لؤلؤة الخور', address: 'البرشاء، دبي', en: ['Creek Pearl Hall', 'Al Barsha, Dubai'], hosts: 'عائلتي الحداد والخياط', sea: 'على بحر الفجيرة' }
};
// Gulf celebrations start late: the guests arrive, then the zaffa, then dinner near midnight
const GULF_PROGRAM = {
  wedding: [['20:30', 'الاستقبال'], ['22:00', 'الزفّة'], ['23:00', 'العشاء']],
  engage: [['20:30', 'الاستقبال'], ['21:30', 'تلبيس الشبكة'], ['22:30', 'العشاء']],
  katb: [['20:00', 'عقد القران'], ['20:30', 'القهوة والضيافة'], ['22:00', 'العشاء']],
  henna: [['20:00', 'الاستقبال'], ['21:00', 'نقش الحنّاء'], ['22:30', 'العشاء']],
  sebou: [['20:00', 'الاستقبال'], ['20:30', 'القهوة والحلا'], ['21:30', 'العشاء']],
  bday: [['20:00', 'الاستقبال'], ['21:00', 'قص الكيكة'], ['21:30', 'العشاء']],
  grad: [['20:00', 'الاستقبال'], ['21:00', 'تكريم الخرّيج'], ['22:00', 'العشاء']],
  gather: [['20:00', 'القهوة والتمر'], ['21:00', 'السوالف'], ['22:00', 'العشاء']]
};
// the first Gulf line or message for the occasion, never a Ramadan-only one, nor «جنة الأطفال منازلهم» (the demo welcomes children)
const gulfPick = (list) => ((list || []).find(([k, a]) => k === 'gulf' && !/رمضان|غبقة|سحور|العام الجديد|الأطفال/.test(a)) || [])[1] || '';
// the voice of a demo: 'gulf' or 'eg', and for Gulf the country whose names and city it uses
export function demoVoice(design, v = '') {
  const st = styleOf(DESIGNS.find((x) => x.id === design) || {});
  const home = homeStyle();
  const by = ['sa', 'kw', 'ae'].includes(v) ? v : ['sa', 'kw', 'ae'].includes(home) ? home : 'sa';
  const gulf = v === 'eg' ? false : ['gulf', 'sa', 'kw', 'ae'].includes(v) || GULF_ST.includes(st) || (st === 'intl' && GULF_ST.includes(home));
  return gulf ? { voice: 'gulf', country: ['sa', 'kw', 'ae'].includes(st) ? st : by } : { voice: 'eg', country: 'eg' };
}
function demoGulf(design, occ, music, two, country) {
  const P = GULF_PLACE[country];
  const names = GULF_NAMES[country][occ] || GULF_NAMES[country].wedding;
  const program = (GULF_PROGRAM[occ] || GULF_PROGRAM.wedding).map(([time, title]) => ({ time, title }));
  return {
    occ, n1: names[0], n2: two ? names[1] : '', design, opener: '', music: music || musicForDesign(DESIGNS.find((x) => x.id === design), occ), date: '2027-05-13', time: program[0].time,
    venue: P.venue, address: P.address, lang: 'both', dress: 'رسمي', line: gulfPick(LINES[occ]), voice: 'gulf',
    hosts: two ? P.hosts : '', message: gulfPick(MESSAGES[occ]) || 'يسعدنا ويشرفنا حضوركم، فحضوركم يكمّل فرحتنا.',
    program,
    story: two ? [{ year: '2019', text: 'كان أول لقاء بين العائلتين' }, { year: '2024', text: 'تمّت الخطوبة ' + P.sea }, { year: '2027', text: 'وليلة العمر قرّبت' }] : [],
    faq: [{ q: 'وش الدريس كود؟', a: 'رسمي، والألوان الفاتحة تليق بالحفل.' }, { q: 'فيه مواقف للسيارات؟', a: 'إيه، فيه مواقف مجانية جنب القاعة، وخدمة صف السيارات عند المدخل.' }, { q: 'أقدر أجيب الأطفال؟', a: 'حيّاهم الله، وفيه ركن خاص لهم.' }],
    asks: [two ? { id: 'a1', q: 'تحتاجون مواصلات للقاعة؟', o: ['نعم', 'لا، بنجي بسيارتنا'] } : { id: 'a1', q: 'بيكون معكم أطفال؟', o: ['نعم', 'لا'] }],
    gifts: [{ id: 'g1', name: 'طقم دلّة وفناجين', link: '' }, { id: 'g2', name: 'مبخرة كهربائية', link: '' }, { id: 'g3', name: 'سجادة للمجلس', link: '' }],
    stream: 'https://www.youtube.com/live', cash: '', album: true, demo: true
  };
}
export function demoContent(design = 'velvet', occ = 'wedding', music, lang, v) {
  const two = ['wedding', 'engage', 'katb'].includes(occ);
  const gv = demoVoice(design, v);
  if (lang === 'en' || (lang === undefined && EN)) {
    const en = DEMO_EN(design, occ, music, two);
    // an English demo of a Gulf design keeps its words, in a Gulf city
    return gv.voice === 'gulf' ? { ...en, venue: GULF_PLACE[gv.country].en[0], address: GULF_PLACE[gv.country].en[1] } : en;
  }
  if (gv.voice === 'gulf') return demoGulf(design, occ, music, two, gv.country);
  const names = { wedding: ['سلمى', 'آدم'], engage: ['مريم', 'يوسف'], katb: ['نور', 'عمر'], henna: ['سلمى', ''], sebou: ['يونس', ''], bday: ['ملك', ''], grad: ['زياد', ''], gather: ['لمّة العيلة', ''] }[occ] || ['سلمى', 'آدم'];
  return {
    occ, n1: names[0], n2: two ? names[1] : '', design, opener: '', music: music || musicForDesign(DESIGNS.find((x) => x.id === design), occ), date: '2027-05-13', time: '20:00',
    venue: 'قاعة النيل، المعادي', address: 'كورنيش المعادي، القاهرة', lang: 'both', dress: 'سواريه',
    hosts: two ? 'عائلتي الشافعي والمصري' : '', message: 'بكل الحب، بندعوكم تشاركونا فرحتنا. وجودكم هو أحلى هدية.',
    program: [{ time: '18:00', title: 'كتب الكتاب' }, { time: '20:00', title: 'الزفّة' }, { time: '21:30', title: 'العشا' }],
    story: two ? [{ year: '2019', text: 'اتقابلنا أول مرة في الجامعة' }, { year: '2024', text: 'آدم طلبها على البحر في إسكندرية' }, { year: '2027', text: 'والليلة الكبيرة جاية' }] : [],
    faq: [{ q: 'الدريس كود إيه؟', a: 'سواريه، والألوان الفاتحة منورة.' }, { q: 'فيه مكان للعربيات؟', a: 'أيوه، فيه جراج قدام القاعة ببلاش.' }, { q: 'ينفع أجيب الأطفال؟', a: 'الأطفال منورين، وفيه ركن ليهم.' }],
    asks: [two ? { id: 'a1', q: 'محتاجين أوتوبيس للقاعة؟', o: ['أيوه', 'لأ، هنيجي لوحدنا'] } : { id: 'a1', q: 'معاكم أطفال؟', o: ['أيوه', 'لأ'] }],
    gifts: [{ id: 'g1', name: 'طقم فناجين قهوة', link: '' }, { id: 'g2', name: 'خلاط كهربائي', link: '' }, { id: 'g3', name: 'سجادة للصالة', link: '' }],
    stream: 'https://www.youtube.com/live', cash: '', album: true, demo: true, ...(v === 'eg' ? { voice: 'eg' } : null)
  };
}

const DEMO_NAMES_EN = ['Aunt Mona', 'Amr Wahba', 'Dina and her husband', 'Uncle Salah', 'Marwa, Salma\'s friend', 'Karim and his wife', 'Grandma Fatma', 'Hend', 'Mahmoud Abdallah', 'Sara', 'Ahmed Samir', 'Reem', 'The Shafei family', 'Noha', 'Bassem', 'Laila', 'Youssef', 'Third-floor neighbors', 'Sherine', 'Hossam'];
const DEMO_NAMES = ['خالتو منى', 'عمرو وهبة', 'دينا وجوزها', 'عم صلاح', 'مروة صاحبة سلمى', 'كريم ومراته', 'تيتا فاطمة', 'هند', 'محمود عبد الله', 'سارة', 'أحمد سمير', 'ريم', 'عائلة الشافعي', 'نهى', 'باسم', 'ليلى', 'يوسف', 'جيران الدور التالت', 'شيرين', 'حسام'];
const DEMO_NAMES_GULF = ['أم محمد', 'عبدالله وأهله', 'خالتي نورة', 'أبو سعد', 'ريم صديقة العروس', 'ناصر وزوجته', 'جدتي حصة', 'هيا', 'عبدالرحمن الصالح', 'سارة', 'أحمد العلي', 'مها', 'عائلة العمر', 'العنود', 'بدر', 'الجوهرة', 'يوسف', 'جيران الحي', 'منيرة', 'حمد'];
// a Gulf visitor's sample is a wedding on a design of their country, with Gulf guests
const GULF_SAMPLE = { sa: 'najdi', kw: 'pearl_sea', ae: 'talli', gulf: 'girih' };
export function demoInvite() {
  const st = ['yes', 'yes', 'yes', 'maybe', 'yes', 'opened', 'yes', 'no', 'sent', 'yes', 'yes', 'pending', 'yes', 'opened', 'yes', 'maybe', 'yes', 'sent', 'yes', 'yes'];
  const gulf = !EN && GULF_ST.includes(homeStyle());
  const design = gulf ? GULF_SAMPLE[homeStyle()] : 'velvet';
  return {
    ...blankInvite('wedding'), ...demoContent(design, 'wedding'), id: 'demo', opener: 'curtain', status: 'live', demo: true,
    guests: (EN ? DEMO_NAMES_EN : gulf ? DEMO_NAMES_GULF : DEMO_NAMES).map((n, i) => ({ id: 'g' + i, name: n, phone: '', group: EN ? (i < 7 ? 'Family' : i < 14 ? 'Friends' : 'Neighbors') : gulf ? (i < 7 ? 'الأهل' : i < 14 ? 'الأصدقاء' : 'الجيران') : i < 7 ? 'العيلة' : i < 14 ? 'الصحاب' : 'الجيران', table: String(1 + (i % 6)), max: 0, status: st[i], count: st[i] === 'yes' ? 1 + (i % 4) : 0, checkedIn: i % 5 === 0 && st[i] === 'yes' }))
  };
}
