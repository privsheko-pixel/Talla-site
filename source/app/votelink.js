// Asking someone to pick between shortlisted designs: the link the host shares (it opens /i?vote=…) and the link in
// the reply that brings the pick back to the create page. Everything rides in the link; nothing is stored on the server.
import { DESIGNS, OCCASIONS, occById } from './designs.js';

export const FAV_MAX = 4;
const cut = (s, n) => String(s || '').trim().slice(0, n);

export function voteLink({ origin, ids, occ, n1, n2, hideBride, lang, gulf, from, draft }) {
  const q = new URLSearchParams();
  q.set('vote', ids.join('.'));
  q.set('occ', occ);
  if (cut(n1, 28)) q.set('n1', cut(n1, 28));
  if (cut(n2, 28)) q.set('n2', cut(n2, 28));
  if (hideBride) q.set('hb', '1');
  if (lang === 'en') q.set('lang', 'en');
  else if (gulf) q.set('d', 'g');
  if (cut(from, 24)) q.set('from', cut(from, 24));
  if (draft) q.set('k', draft);
  q.set('src', 'vote');
  return `${origin}/i?${q.toString()}`;
}

export function readVote(search) {
  const q = new URLSearchParams(search);
  const occ = OCCASIONS.some((o) => o.id === q.get('occ')) ? q.get('occ') : 'wedding';
  const ids = [...new Set((q.get('vote') || '').split(/[.,]/))].filter((id) => DESIGNS.some((d) => d.id === id)).slice(0, FAV_MAX);
  const k = /^[a-z0-9]{4,16}$/i.test(q.get('k') || '') ? q.get('k') : '';
  return { ids, occ, n1: cut(q.get('n1'), 28), n2: cut(q.get('n2'), 28), hideBride: q.get('hb') === '1', lang: q.get('lang') === 'en' ? 'en' : 'ar', gulf: q.get('d') === 'g', from: cut(q.get('from'), 24), k };
}

export function replyLink({ origin, id, occ, n1, n2, hideBride, k }) {
  const q = new URLSearchParams();
  if (k) q.set('id', k);
  q.set('design', id);
  q.set('occ', occ);
  if (n1) q.set('n1', n1);
  if (n2) q.set('n2', n2);
  if (hideBride) q.set('hb', '1');
  q.set('src', 'vote');
  return `${origin}/create?${q.toString()}`;
}

// "كتب كتاب نور وعمر", "Nour & Omar's katb el-kitab"; a gathering goes by its own name; no names, just the occasion
export function voteTitle({ occ, n1, n2, hideBride }, lang) {
  const o = occById(occ);
  const en = lang === 'en';
  if (occ === 'gather') return en ? (n1 ? `the ${n1}` : 'the gathering') : n1 || o.ar;
  const a = hideBride && o.two ? n2 : n1;
  const b = o.two && !hideBride ? n2 : '';
  const names = a && b ? (en ? `${a} & ${b}` : `${a} و${b}`) : a || b;
  if (en) return names ? `${names}'s ${o.en.toLowerCase()}` : `the ${o.en.toLowerCase()}`;
  return names ? `${o.ar} ${names}` : o.ar;
}
