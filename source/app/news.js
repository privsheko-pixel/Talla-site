// A change of plans in words, for the guest page, «دعواتي» and the WhatsApp message.
// news = { k, at, n, note, was, from }: k is moved (a new date or place), wait (postponed, no date yet) or off (cancelled);
// was is the plan guests knew, and from is the notice a new date replaces (wait or off). The server writes it (api/t.js, news).
import { fmtDate, fmtTime } from './designs.js';
import { partsFor, whenOf, gulfDate, gulfTime } from './when.js';

export const newsOf = (d) => (d && d.news && ['moved', 'wait', 'off'].includes(d.news.k) ? d.news : null);
// no date to count down to, remind about or put in a calendar
export const onHold = (d) => { const n = newsOf(d); return !!n && n.k !== 'moved'; };

const spot = (p) => [(p.venue || '').trim(), (p.address || '').trim()];
export const placeOf = (p, lang) => spot(p).filter(Boolean).join(lang === 'en' ? ', ' : '، ');
// gulf: the day and time said the Gulf way, on a Gulf invitation's page
export const dateOf = (p, lang, gulf) => (p.date ? (gulf && lang !== 'en' ? gulfDate(p.date) : fmtDate(p.date, lang)) + (p.time ? (lang === 'en' ? ' at ' : '، ') + (gulf && lang !== 'en' ? gulfTime(p.time) : fmtTime(p.time, lang)) : '') : '');

/* what moved for this guest (or for everyone): one entry per party they're invited to, with the old plan and the new one.
   day: the date is another day; hour: only the time is different; place: somewhere else. A date set after a postponement
   always counts, even if it turned out to be the old one. */
export function movesOf(d, g) {
  const n = newsOf(d);
  if (!n || n.k !== 'moved') return [];
  const now = partsFor(d, g);
  const was = partsFor({ ...n.was, split: n.was && n.was.split ? { ...n.was.split } : null }, n.was && n.was.split ? g : null);
  const out = now.map((p, i) => {
    const w = was[i] || was[0] || {};
    const day = w.date !== p.date;
    const hour = !day && (w.time || '') !== (p.time || '');
    return { label: now.length > 1 ? p.label : '', was: w, now: p, day, hour, place: spot(w).join('|') !== spot(p).join('|'), set: !!n.from };
  });
  const hit = out.filter((m) => m.day || m.hour || m.place || m.set);
  return hit.length ? hit : out;
}

const HEAD = {
  ar: { set: 'اتحدد الميعاد', both: 'الميعاد والمكان اتغيّروا', day: 'الميعاد اتغيّر', hour: 'الساعة اتغيّرت', place: 'المكان اتغيّر', wait: 'الميعاد اتأجل', off: 'المناسبة اتلغت' },
  gulf: { set: 'تحدّد الموعد', both: 'تغيّر الموعد والمكان', day: 'تغيّر الموعد', hour: 'تغيّر الوقت', place: 'تغيّر المكان', wait: 'تأجّل الموعد', off: 'تم إلغاء المناسبة' },
  en: { set: 'We have a date', both: 'New date and place', day: 'New date', hour: 'New time', place: 'New place', wait: 'The date is postponed', off: 'The event is cancelled' }
};
// lang: 'en', 'gulf' (a Gulf invitation's page) or Arabic
export function newsHead(d, g, lang) {
  const n = newsOf(d);
  const T = HEAD[lang === 'en' ? 'en' : lang === 'gulf' ? 'gulf' : 'ar'];
  if (!n) return '';
  if (n.k !== 'moved') return T[n.k];
  if (n.from) return T.set;
  const m = movesOf(d, g);
  const when = m.some((x) => x.day) ? 'day' : m.some((x) => x.hour) ? 'hour' : '';
  return m.some((x) => x.place) ? (when ? T.both : T.place) : T[when || 'day'];
}

/* ---------- the WhatsApp message ---------- */
const MSG = {
  eg: {
    moved: 'أهلًا {name} 🤍\nحصل تغيير في {title}:\n{changes}\n{note}\n{cta}\n{link}',
    set: 'أهلًا {name} 🤍\nاتحدد ميعاد {title}:\n{changes}\n{note}\n{cta}\n{link}',
    wait: 'أهلًا {name} 🤍\nحبينا نبلّغك إن ميعاد {title} اتأجل، وهنبعتلك الميعاد الجديد أول ما نحدده.\n{note}\nمعلش على التغيير، ومستنيين نشوفك.\nدعوتك على نفس اللينك:\n{link}',
    off: 'أهلًا {name}\nبنعتذرلك، اضطرينا نلغي {title}.\n{note}\nشكرًا على محبتك ووقوفك جنبنا.'
  },
  gulf: {
    moved: 'هلا {name} 🤍\nصار تغيير في {title}:\n{changes}\n{note}\n{cta}\n{link}',
    set: 'هلا {name} 🤍\nتحدد موعد {title}:\n{changes}\n{note}\n{cta}\n{link}',
    wait: 'هلا {name} 🤍\nنحب نبلغك إن موعد {title} تأجّل، وبنرسل لك الموعد الجديد أول ما يتحدد.\n{note}\nنعتذر على التغيير، وننتظر شوفتك.\nدعوتك على نفس الرابط:\n{link}',
    off: 'هلا {name}\nنعتذر منك، اضطرينا نلغي {title}.\n{note}\nشكرًا على محبتك ووقفتك معنا.'
  },
  en: {
    moved: 'Hello {name} 🤍\nThere\'s a change of plans for {title}:\n{changes}\n{note}\n{cta}\n{link}',
    set: 'Hello {name} 🤍\nWe have a date for {title}:\n{changes}\n{note}\n{cta}\n{link}',
    wait: 'Hello {name} 🤍\nWe had to postpone {title}, and we\'ll send you the new date as soon as it\'s set.\n{note}\nSorry for the change. We can\'t wait to see you.\nYour invitation stays on the same link:\n{link}',
    off: 'Hello {name}\nWe\'re sorry to let you know that {title} has been cancelled.\n{note}\nThank you for your love and understanding.'
  }
};
// what we ask of this guest: to confirm again, to think again if they had declined, or just to reply
const CTA = {
  eg: { yes: 'ياريت تأكّد إنك لسه جاي من هنا:', no: 'لو الميعاد الجديد يناسبك، غيّر ردّك من هنا:', place: 'لو المكان الجديد يناسبك، غيّر ردّك من هنا:', new: 'أكّد حضورك من هنا:' },
  gulf: { yes: 'نتمنى تأكد حضورك من جديد من هنا:', no: 'إذا الموعد الجديد يناسبك، غيّر ردك من هنا:', place: 'إذا المكان الجديد يناسبك، غيّر ردك من هنا:', new: 'أكّد حضورك من هنا:' },
  en: { yes: 'Please let us know you can still come:', no: 'If the new date works for you, change your reply here:', place: 'If the new place works for you, change your reply here:', new: 'Please let us know if you can come:' }
};
const kindOf = (n) => (n.k === 'moved' && n.from ? 'set' : n.k);
export const newsMsg = (news, v) => MSG[v][kindOf(news)];

export function newsVals(d, g, v, now = Date.now()) {
  const n = newsOf(d);
  if (!n) return {};
  const en = v === 'en';
  const gulf = v === 'gulf';
  const day = (p) => (gulf ? gulfDate(p.date) : fmtDate(p.date, en ? 'en' : 'ar'));
  const hour = (p) => (gulf ? gulfTime(p.time) : fmtTime(p.time, en ? 'en' : 'ar'));
  const W = en ? { d: 'New date', t: 'Date', p: 'New place', s: 'Place', i: 'instead of' } : gulf ? { d: 'الموعد الجديد', t: 'الموعد', p: 'المكان الجديد', s: 'المكان', i: 'بدلًا من' } : { d: 'الميعاد الجديد', t: 'الميعاد', p: 'المكان الجديد', s: 'المكان', i: 'بدل' };
  const moves = movesOf(d, g);
  const lines = [];
  for (const m of moves) {
    const who = m.label ? m.label + ' · ' : '';
    if (m.day || m.hour || m.set) {
      const old = m.set ? '' : m.day ? day(m.was) : hour(m.was);
      lines.push(`📅 ${who}${m.set ? W.t : W.d}: ${whenOf(m.now, en ? 'en' : 'ar', gulf, now).replace(/^on /, '')}${old ? ` (${W.i} ${old})` : ''}`);
    }
    if (m.place || m.set) {
      const at = placeOf(m.now, en ? 'en' : 'ar');
      if (at) lines.push(`📍 ${who}${m.place && !m.set ? W.p : W.s}: ${at}`);
      if (at && (m.now.map || '').trim()) lines.push(m.now.map.trim());
    }
  }
  const c = CTA[v];
  const onlyPlace = moves.length > 0 && moves.every((m) => m.place && !m.day && !m.hour && !m.set);
  return { changes: lines.join('\n'), note: (n.note || '').trim(), cta: ['yes', 'maybe'].includes(g.status) ? c.yes : g.status === 'no' ? (onlyPlace ? c.place : c.no) : c.new };
}
