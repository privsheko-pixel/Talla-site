// Dates as they're said in a message: Egyptian, Gulf or English, with "tomorrow" worked out when the message goes out.
import { fmtDate, fmtTime, arNum } from './designs.js';

const DAYS_GULF = ['الأحد', 'الاثنين', 'الثلاثاء', 'الأربعاء', 'الخميس', 'الجمعة', 'السبت'];
const DAYS_EN = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'];

// the parties a guest is invited to: both when the event is split and the guest isn't assigned to one
export function partsFor(inv, g) {
  const a = { date: inv.date, time: inv.time, venue: inv.venue, address: inv.address, map: inv.map, label: inv.split ? inv.split.l1 : '' };
  if (!inv.split) return [a];
  const b = { date: inv.split.date || inv.date, time: inv.split.time || inv.time, venue: inv.split.venue, address: inv.split.address, map: inv.split.map, label: inv.split.l2 };
  return g && g.party === 1 ? [a] : g && g.party === 2 ? [b] : [a, b];
}
export const startOf = (p) => new Date(`${p.date}T${p.time || '20:00'}:00`).getTime();
export function gulfTime(t) {
  if (!t) return '';
  const [h, mi] = t.split(':').map(Number);
  const h12 = ((h + 11) % 12) + 1;
  return `الساعة ${arNum(h12)}${mi ? ':' + arNum(String(mi).padStart(2, '0')) : ''} ${h < 12 ? 'صباحًا' : h < 15 ? 'ظهرًا' : h < 18 ? 'عصرًا' : 'مساءً'}`;
}
export const gulfDay = (iso) => { if (!iso) return ''; const [y, m, d] = iso.split('-').map(Number); return DAYS_GULF[new Date(Date.UTC(y, m - 1, d)).getUTCDay()]; };
export const gulfDate = (iso) => (iso ? fmtDate(iso, 'ar').replace(/^\S+/, gulfDay(iso)) : '');
export function whenOf(p, lang, gulf, now) {
  if (!p.date) return '';
  const [y, m, d] = p.date.split('-').map(Number);
  const t = new Date(now);
  const diff = Math.round((Date.UTC(y, m - 1, d) - Date.UTC(t.getFullYear(), t.getMonth(), t.getDate())) / 864e5);
  const wd = new Date(Date.UTC(y, m - 1, d)).getUTCDay();
  if (lang === 'en') return `${diff === 0 ? 'today' : diff === 1 ? `tomorrow, ${DAYS_EN[wd]},` : `on ${fmtDate(p.date, 'en')}`}${p.time ? ' at ' + fmtTime(p.time, 'en') : ''}`;
  if (gulf) return `${diff === 0 ? 'اليوم' : diff === 1 ? `غدًا ${DAYS_GULF[wd]}` : diff === 2 ? `بعد غد ${DAYS_GULF[wd]}` : `يوم ${gulfDate(p.date)}`}${p.time ? ' ' + gulfTime(p.time) : ''}`;
  return `${diff === 0 ? 'النهارده' : diff === 1 ? `بكرة ${fmtDate(p.date, 'ar').split(' ')[0]}` : diff === 2 ? `بعد بكرة ${fmtDate(p.date, 'ar').split(' ')[0]}` : `يوم ${fmtDate(p.date, 'ar')}`}${p.time ? ' ' + fmtTime(p.time, 'ar') : ''}`;
}
