// Data layer. Drafts live in this browser; once submitted, invitations live on the server
// (id = sid) and this browser keeps the host key that unlocks them.
import { api } from './api.js';
import { musicFor } from './designs.js';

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
    id: newId(), occ, n1: '', n2: '', design: 'velvet', opener: 'curtain', still: false, music: musicFor(occ), font: '', hijri: true, hideBride: false,
    date: defaultDate(), time: '20:00', venue: '', address: '', map: '', message: '', hosts: '', dress: '', contact: '',
    program: [], story: [], faq: [], gifts: [], cash: '', album: true, rsvpBy: '', lang: 'ar', addons: [],
    status: 'draft', guests: [], createdAt: Date.now()
  };
}

export const CONTENT = ['occ', 'n1', 'n2', 'design', 'opener', 'still', 'music', 'songV', 'font', 'hijri', 'hideBride', 'date', 'time', 'venue', 'address', 'map', 'message', 'hosts', 'program', 'story', 'lang', 'faq', 'gifts', 'cash', 'contact', 'dress', 'album', 'rsvpBy'];
export const content = (inv) => {
  const o = {};
  for (const k of CONTENT) if (inv[k] !== undefined) o[k] = inv[k];
  o.program = (o.program || []).filter((p) => p && (p.title || p.time));
  o.story = (o.story || []).filter((p) => p && (p.text || p.year));
  o.faq = (o.faq || []).filter((p) => p && p.q && p.a);
  o.gifts = (o.gifts || []).filter((g) => g && g.name);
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

/* ---------- links ---------- */
const origin = () => (typeof location !== 'undefined' ? location.origin : '');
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
export const pushGuests = (inv) => api('save', { body: { id: inv.sid, key: inv.key, guests: (inv.guests || []).map(({ id, name, phone, group, table, max, status, count, sentAt }) => ({ id, name, phone, group, table, max, status, count, sentAt })) } });

/* ---------- preview of a draft on the real guest page ---------- */
export const setPreview = (inv) => write('talla.preview', content(inv));
export const getPreview = () => read('talla.preview', null);

/* ---------- this guest's own reply (kept on their phone too) ---------- */
export const rsvpKey = (id) => 'talla.rsvp.' + id;
export const getMyRsvp = (id) => read(rsvpKey(id), null);
export const saveMyRsvp = (id, r) => write(rsvpKey(id), { ...r, at: Date.now() });

/* ---------- sample content ---------- */
export function demoContent(design = 'velvet', occ = 'wedding', music) {
  const two = ['wedding', 'engage', 'katb'].includes(occ);
  const names = { wedding: ['سلمى', 'آدم'], engage: ['مريم', 'يوسف'], katb: ['نور', 'عمر'], henna: ['سلمى', ''], sebou: ['يونس', ''], bday: ['ملك', ''], grad: ['زياد', ''], gather: ['لمّة العيلة', ''] }[occ] || ['سلمى', 'آدم'];
  return {
    occ, n1: names[0], n2: two ? names[1] : '', design, opener: '', music: music || musicFor(occ), date: '2027-05-13', time: '20:00',
    venue: 'قاعة النيل، المعادي', address: 'كورنيش المعادي، القاهرة', lang: 'both', dress: 'سواريه',
    hosts: two ? 'عائلتي الشافعي والمصري' : '', message: 'بكل الحب، بندعوكم تشاركونا فرحتنا. وجودكم هو أحلى هدية.',
    program: [{ time: '18:00', title: 'كتب الكتاب' }, { time: '20:00', title: 'الزفّة' }, { time: '21:30', title: 'العشا' }],
    story: two ? [{ year: '2019', text: 'اتقابلنا أول مرة في الجامعة' }, { year: '2024', text: 'آدم طلبها على البحر في إسكندرية' }, { year: '2027', text: 'والليلة الكبيرة جاية' }] : [],
    faq: [{ q: 'الدريس كود إيه؟', a: 'سواريه، والألوان الفاتحة منورة.' }, { q: 'فيه مكان للعربيات؟', a: 'أيوه، فيه جراج قدام القاعة ببلاش.' }, { q: 'ينفع أجيب الأطفال؟', a: 'الأطفال منورين، وفيه ركن ليهم.' }],
    gifts: [{ id: 'g1', name: 'طقم فناجين قهوة', link: '' }, { id: 'g2', name: 'خلاط كهربائي', link: '' }, { id: 'g3', name: 'سجادة للصالة', link: '' }],
    cash: '', album: true, demo: true
  };
}

const DEMO_NAMES = ['خالتو منى', 'عمرو وهبة', 'دينا وجوزها', 'عم صلاح', 'مروة صاحبة سلمى', 'كريم ومراته', 'تيتا فاطمة', 'هند', 'محمود عبد الله', 'سارة', 'أحمد سمير', 'ريم', 'عائلة الشافعي', 'نهى', 'باسم', 'ليلى', 'يوسف', 'جيران الدور التالت', 'شيرين', 'حسام'];
export function demoInvite() {
  const st = ['yes', 'yes', 'yes', 'maybe', 'yes', 'opened', 'yes', 'no', 'sent', 'yes', 'yes', 'pending', 'yes', 'opened', 'yes', 'maybe', 'yes', 'sent', 'yes', 'yes'];
  return {
    ...blankInvite('wedding'), ...demoContent('velvet', 'wedding'), id: 'demo', opener: 'curtain', status: 'live', demo: true,
    guests: DEMO_NAMES.map((n, i) => ({ id: 'g' + i, name: n, phone: '', group: i < 7 ? 'العيلة' : i < 14 ? 'الصحاب' : 'الجيران', table: String(1 + (i % 6)), max: 0, status: st[i], count: st[i] === 'yes' ? 1 + (i % 4) : 0, checkedIn: i % 5 === 0 && st[i] === 'yes' }))
  };
}
