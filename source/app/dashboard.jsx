import React, { useEffect, useMemo, useRef, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { createPortal } from 'react-dom';
import { Page, Invitation, Icon, useToast, copyText, useNow, HELP_URL } from './components.jsx';
import { occById, fmtDate, fmtTime, arNum, MUSIC, loadDesigns, eventOver, designById, styleOf } from './designs.js';
import { listInvites, saveInvite, deleteInvite, addGuests, mergeGuests, canPickContacts, pickContacts, parseVcf, isVcf, guestListsBesides, inviteUrl, entryUrl, doorUrl, wallUrl, pullHost, pushGuests, pushContent, newId, streamOk, platformOf, cleanRide } from './store.js';
import { api, errText, blobToB64, getConfig, shrinkImage } from './api.js';
import { qrPath } from './qr.js';
import { EN, LANG, t } from './i18n.js';
import { seatsOf, seatCfg, capOf, tableList, nextLabel, usage, autoSeat, seatBoard, MAX_PER } from './seating.js';
import { StoryKit } from './storykit.jsx';
import { PrintCards } from './printkit.jsx';
import { ExtrasPanel, ExtrasShop, addonState } from './extras.jsx';
import { useHostAlerts, AlertsBox, AlertsNudge } from './hostalerts.jsx';
import { onIOS } from './push.js';
import { unanswered } from './asks.js';
import { AnswersBoard, AnswersReport, AnswerLines, asksFor, stillToAnswer } from './answers.jsx';
import { partsFor, startOf, whenOf } from './when.js';
import { newsOf, onHold, newsMsg, newsVals } from './news.js';
import { NewsForm, NewsPanel, NewsNudge, toldOf, knowsOf } from './newskit.jsx';
import { KeepPanel, KeepBook } from './keepkit.jsx';
import { PhotoFrame } from './framekit.jsx';
import { NextForm, NextNudge, NEXT } from './nextkit.jsx';
import { dressLine } from './partycolors.js';
import { FamPanel, FamReview, FamLine, famOk } from './famkit.jsx';

const ST = { pending: ['لسه ماتبعتش', '#8F80BF'], sent: ['اتبعت', '#7FB2FF'], opened: ['فتح الدعوة', '#B79CFF'], yes: ['جاي', '#FFC53D'], maybe: ['يمكن', '#FF9AC4'], no: ['مش جاي', '#8E8AA8'] };
const SRC = [['wa', 'واتساب'], ['ig', 'إنستجرام'], ['tt', 'تيك توك'], ['fb', 'فيسبوك'], ['sms', 'رسالة SMS'], ['qr', 'QR مطبوع'], ['link', 'لينك مباشر']];
const SRC_SEEN = [...SRC, ['st', 'صورة الستوري'], ['pc', 'الكروت المطبوعة']];   // where opens came from, including the story picture's QR and link and the printed cards
const normPhone = (p) => { let d = (p || '').replace(/[^\d+]/g, ''); if (d.startsWith('+')) d = d.slice(1); if (d.startsWith('00')) d = d.slice(2); if (d.startsWith('0')) d = '20' + d.slice(1); return d; };
const namesOf = (inv, en) => { const o = occById(inv.occ); const a = inv.hideBride && o.two ? inv.n2 || o.d2 : inv.n1 || o.d1; const b = o.two && !inv.hideBride ? inv.n2 || o.d2 : ''; return b ? (en ? `${a} & ${b}` : `${a} و${b}`) : a; };
const title = (inv) => `${occById(inv.occ).ar} ${namesOf(inv, false)}`;
const titleEn = (inv) => `${namesOf(inv, true)}'s ${occById(inv.occ).en.toLowerCase()}`;
const msgLang = (inv) => (inv.lang === 'en' || (inv.lang === 'both' && EN) ? 'en' : 'ar');
const DEF_MSG = 'أهلًا {name} 🤍\nيسعدنا ندعوك لـ{title}.\nافتح دعوتك وأكّد حضورك من هنا:\n{link}';
const DEF_REMIND = 'أهلًا {name} 🤍\nمستنيين ردّك على دعوة {title}، عشان نعمل حسابك.\nلينك دعوتك:\n{link}';
const DEF_MSG_EN = 'Hello {name} 🤍\nWe\'d love to invite you to {title}.\nOpen your invitation and let us know if you can come:\n{link}';
const DEF_REMIND_EN = 'Hello {name} 🤍\nWe\'re waiting for your reply to the invitation to {title}, so we can save you a seat.\nYour invitation:\n{link}';
const defMsg = (inv) => (msgLang(inv) === 'en' ? DEF_MSG_EN : DEF_MSG);
const defRemind = (inv) => (msgLang(inv) === 'en' ? DEF_REMIND_EN : DEF_REMIND);
// thank-you after the event: Egyptian by default, Gulf wording for Gulf designs, with the album link when the album is on
const THANKS = {
  eg: ['أهلًا {name} 🤍\nشكرًا إنك نوّرت {title}، وجودك فرّحنا من قلبنا.\n', 'صور اليوم كلها هنا، ولو معاك صور شاركنا بيها:\n{link}', 'ودي دعوتنا للذكرى:\n{link}'],
  gulf: ['هلا {name} 🤍\nشكرًا على حضورك {title}، نوّرتنا وفرّحتنا.\n', 'صور الحفل كلها هنا، وإذا عندك صور شاركنا فيها:\n{link}', 'ودعوتنا للذكرى:\n{link}'],
  en: ['Hello {name} 🤍\nThank you for celebrating {title} with us. Having you there meant so much.\n', 'All the photos from the day are here, and you can add yours too:\n{link}', 'Here is our invitation to keep:\n{link}']
};
const hasAlbum = (inv) => inv.album !== false;
const defThanks = (inv) => {
  const k = msgLang(inv) === 'en' ? 'en' : ['sa', 'kw', 'ae', 'gulf'].includes(styleOf(designById(inv.design))) ? 'gulf' : 'eg';
  return THANKS[k][0] + THANKS[k][hasAlbum(inv) ? 1 : 2];
};
const isGulf = (inv) => ['sa', 'kw', 'ae', 'gulf'].includes(styleOf(designById(inv.design)));
// reminder of the date for guests who said yes, sent in the last days before the event: the day, time and place are worked out when it goes out
// (with the dress code and the party's colours, and the way there from «جايين من بعيد؟», each line left out when empty)
const EVE = {
  eg: 'أهلًا {name} 🤍\nبنفكّرك إن {title} {when}، ومستنيينك.\n📍 {place}\n{map}\n👗 {dress}\n🚌 المواصلات: {ride}\nترابيزتك رقم {table}.\nكود دخولك وكل التفاصيل في لينكك:\n{link}',
  gulf: 'هلا {name} 🤍\nنذكّرك بموعد {title} {when}، وننتظرك.\n📍 {place}\n{map}\n👗 {dress}\n🚌 المواصلات: {ride}\nطاولتك رقم {table}.\nبطاقة دخولك وتفاصيل الحفل في رابطك:\n{link}',
  en: 'Hello {name} 🤍\nJust a reminder: {title} is {when}, and we look forward to seeing you.\n📍 {place}\n{map}\n👗 {dress}\n🚌 Getting there: {ride}\nYour table: {table}.\nYour entry pass and all the details are in your invitation:\n{link}'
};
const defEve = (inv) => EVE[msgLang(inv) === 'en' ? 'en' : isGulf(inv) ? 'gulf' : 'eg'];
// the live stream link for guests who can't come: when it starts and the link itself
const LIVE = {
  eg: 'أهلًا {name} 🤍\nلو مش هتقدر تحضر {title}، تقدر تبقى معانا وتتابع البث المباشر {when}:\n{stream}',
  gulf: 'هلا {name} 🤍\nإذا ما تقدر تحضر {title}، تقدر تكون معنا وتتابع البث المباشر {when}:\n{stream}',
  en: 'Hello {name} 🤍\nIf you can\'t make it to {title}, you can still be with us and watch the live stream {when}:\n{stream}'
};
const defLive = (inv) => LIVE[msgLang(inv) === 'en' ? 'en' : isGulf(inv) ? 'gulf' : 'eg'];
// the hosts' questions for guests who said they're coming before the questions were there, or skipped them
const ASK = {
  eg: 'أهلًا {name} 🤍\nمحتاجين منك حاجة صغيرة عشان نجهّز {title}:\n{questions}\nجاوب من هنا في ثواني:\n{link}',
  gulf: 'هلا {name} 🤍\nنحتاج منك شي بسيط عشان نجهّز {title}:\n{questions}\nجاوب من رابطك في ثواني:\n{link}',
  en: 'Hello {name} 🤍\nA quick question so we can plan {title}:\n{questions}\nAnswer here in a few seconds:\n{link}'
};
const defAsk = (inv) => ASK[msgLang(inv) === 'en' ? 'en' : isGulf(inv) ? 'gulf' : 'eg'];
const EVE_DAYS = 3;
// the reminder is offered from 3 days before the first party until the event is over
function eveWindow(inv, now = Date.now()) {
  if (!inv || !inv.date || onHold(inv) || eventOver(inv, now)) return false;
  const s = partsFor(inv, null).map(startOf).filter((n) => !Number.isNaN(n));
  return s.length > 0 && Math.min(...s) - now <= EVE_DAYS * 864e5;
}
// only a map link the host pasted goes in the message (a short maps link); the guest's own page always has directions
const mapOf = (p) => (p.map || '').trim();
function eveVals(inv, g, now = Date.now()) {
  const lang = msgLang(inv);
  const gulf = isGulf(inv);
  const ps = partsFor(inv, g);
  const many = ps.length > 1;
  const sep = lang === 'en' ? '; ' : '، و';
  const where = (p) => [p.venue, p.address].filter(Boolean).join(lang === 'en' ? ', ' : '، ');
  return {
    when: ps.map((p) => (many && p.label ? p.label + ' ' : '') + whenOf(p, lang, gulf, now)).join(sep),
    place: ps.filter(where).map((p) => (many && p.label ? p.label + ': ' : '') + where(p)).join(lang === 'en' ? ' · ' : ' · '),
    map: ps.map(mapOf).filter(Boolean).join('\n'),
    table: g.table ? (lang === 'en' ? String(g.table) : arNum(g.table)) : '',
    dress: eveDress(inv),
    ride: eveRide(inv)
  };
}
// «👗 الدريس كود: سواريه · الألوان: بينك ودهبي · ياريت محدش يلبس أبيض», in the message's voice
const eveDress = (inv) => dressLine(inv.dress, inv.colors, msgLang(inv) === 'en' ? 'en' : isGulf(inv) ? 'gulf' : 'eg');
// the hosts' note on getting there (the bus and when it leaves, parking), its lines kept and blank ones dropped
const eveRide = (inv) => cleanRide(inv.ride).replace(/\n{2,}/g, '\n');
// the ready text gained these lines; a host's own text without them adds one with a tap (after the place, or the dress code)
const EVE_ADD = [['dress', 'ضيف سطر الدريس كود والألوان', ['when', 'place', 'map'], eveDress], ['ride', 'ضيف سطر المواصلات', ['when', 'place', 'map', 'dress'], eveRide]];
function EveMore({ inv, setInv }) {
  const own = inv.waEve || '';
  const add = EVE_ADD.filter(([k, , , has]) => own && has(inv) && !own.includes('{' + k + '}'));
  if (!add.length) return null;
  const put = (k, after) => {
    const line = defEve(inv).split('\n').find((l) => l.includes('{' + k + '}'));
    const ls = own.split('\n');
    const at = Math.max(...after.map((x) => ls.findIndex((l) => l.includes('{' + x + '}'))));
    ls.splice(at < 0 ? Math.min(1, ls.length) : at + 1, 0, line);
    setInv({ ...inv, waEve: ls.join('\n') });
  };
  return <div className="chips db-eve__add">{add.map(([k, l, after]) => <button key={k} type="button" className="chip chip--sm" onClick={() => put(k, after)}><Icon n="plus" size={14} />{l}</button>)}</div>;
}
// fill {placeholders}; a line that needs a value this guest doesn't have (no table, no place) is left out
const fillMsg = (tpl, vals) => tpl.split('\n').filter((ln) => !Object.keys(vals).some((k) => !vals[k] && ln.includes('{' + k + '}'))).join('\n').replace(/\{(\w+)\}/g, (m, k) => (k in vals ? vals[k] : m));
const TPL = { invite: (inv) => inv.waMsg || defMsg(inv), remind: (inv) => inv.waRemind || defRemind(inv), thanks: (inv) => inv.waThanks || defThanks(inv), eve: (inv) => inv.waEve || defEve(inv), live: (inv) => inv.waLive || defLive(inv), ask: (inv) => inv.waAsk || defAsk(inv),
  // the hosts' own wording belongs to one notice: the next change of plans starts from the ready text again
  news: (inv) => (inv.waNews && inv.news && inv.waNews.at === inv.news.at ? inv.waNews.t : newsMsg(inv.news, voice(inv))) };
const voice = (inv) => (msgLang(inv) === 'en' ? 'en' : isGulf(inv) ? 'gulf' : 'eg');
const thankable = (g) => g.status === 'yes' || g.checkedIn;

/* WhatsApp sending shared by the guest list, the reminder and the thank-you panels: opens the chat with the message ready, then marks the guest */
function waTools(inv, setInv, live, show, asks = []) {
  const msgFor = (g, kind) => {
    const vals = { name: g.name, title: msgLang(inv) === 'en' ? titleEn(inv) : title(inv), link: inviteUrl(inv, g, 'wa') + (kind === 'thanks' && hasAlbum(inv) ? '#album' : kind === 'eve' ? '#pass' : kind === 'ask' ? '#rsvp' : kind === 'news' ? '#news' : ''), gift: (g.gifts || []).join(msgLang(inv) === 'en' ? ' and ' : ' و') };
    const extra = kind === 'eve' ? eveVals(inv, g) : kind === 'live' ? { when: eveVals(inv, g).when, stream: (inv.stream || '').trim() } : kind === 'ask' ? { questions: (unanswered(asks, g.status, g.ans).length ? unanswered(asks, g.status, g.ans) : asks).map((a) => '• ' + a.q).join('\n') } : kind === 'news' ? newsVals(inv, g, voice(inv)) : null;
    return fillMsg((TPL[kind] || TPL.invite)(inv), extra ? { ...vals, ...extra } : vals);
  };
  const send = (g, kind = 'invite') => {
    if (!live) { show(kind === 'thanks' ? 'الشكر بيشتغل أول ما الدعوة تتفعّل.' : kind === 'eve' ? 'التفكير بالميعاد بيشتغل أول ما الدعوة تتفعّل.' : kind === 'live' ? 'لينك البث بيتبعت أول ما الدعوة تتفعّل.' : kind === 'ask' ? 'الأسئلة بتتبعت أول ما الدعوة تتفعّل.' : kind === 'news' ? 'الخبر بيتبعت أول ما الدعوة تتفعّل.' : 'الإرسال بيشتغل أول ما الدعوة تتفعّل.'); return; }
    const ph = normPhone(g.phone);
    window.open(ph ? `https://wa.me/${ph}?text=${encodeURIComponent(msgFor(g, kind))}` : `https://wa.me/?text=${encodeURIComponent(msgFor(g, kind))}`, '_blank');
    const mark = kind === 'thanks' ? (x) => ({ ...x, thankedAt: Date.now() }) : kind === 'eve' ? (x) => ({ ...x, eveAt: Date.now() }) : kind === 'live' ? (x) => ({ ...x, liveAt: Date.now() }) : kind === 'ask' ? (x) => ({ ...x, askAt: Date.now() }) : kind === 'news' ? (x) => ({ ...x, newsAt: Date.now() }) : (x) => ({ ...x, sentAt: x.sentAt || Date.now() });
    setInv({ ...inv, guests: inv.guests.map((x) => (x.id === g.id ? mark(x) : x)) });
  };
  return { msgFor, send };
}

// the gifts each guest reserved from the gift list (when they reserved from their own link), by guest id
function giftsByGuest(inv, host) {
  const names = Object.fromEntries((inv.gifts || []).filter((g) => g && g.name).map((g) => [g.id, g.name]));
  const by = {};
  for (const [id, r] of Object.entries((host && host.gifts) || {})) if (r && r.gid && names[id]) (by[r.gid] = by[r.gid] || []).push(names[id]);
  return by;
}

function derive(inv, host) {
  const gs = inv.guests || [];
  const news = newsOf(inv);
  const moved = news && news.k === 'moved' ? news.at : 0;          // a reply from before this was to the old plan
  if (!host) return gs.map((g) => ({ ...g, opens: 0, ans: g.ans || {}, gifts: [], stale: !!moved && ['yes', 'maybe'].includes(g.status) }));
  const gb = giftsByGuest(inv, host);
  return gs.map((g) => {
    const r = host.rsvps && host.rsvps[g.id];
    const opens = (host.opens && host.opens['g:' + g.id]) || 0;
    const status = r ? r.s : host.openAt && host.openAt[g.id] ? 'opened' : g.sentAt ? 'sent' : ['yes', 'no', 'maybe'].includes(g.status) ? g.status : 'pending';
    return { ...g, status, count: r ? r.c : g.status === 'yes' ? g.count || 1 : 0, note: r ? r.note : '', ans: (r && r.a) || {}, replied: r ? r.at : 0, stale: !!(moved && r && r.s !== 'no' && r.at < moved), opens, checkedIn: !!(host.checkins && host.checkins[g.id]), gifts: gb[g.id] || [] };
  });
}

function Stat({ n, l, c }) { return <div className="db-stat"><b style={{ color: c }}>{n}</b><span>{l}</span></div>; }

function QrBox({ text, size = 220 }) {
  const { d, size: s } = useMemo(() => qrPath(text), [text]);
  return <svg viewBox={`0 0 ${s} ${s}`} style={{ width: size, height: size, background: '#fff', borderRadius: 14 }} shapeRendering="crispEdges" role="img" aria-label="QR"><path d={d} fill="#140A33" /></svg>;
}

function Modal({ label, onClose, children, wide, size }) {
  useEffect(() => { const k = (e) => e.key === 'Escape' && onClose(); window.addEventListener('keydown', k); return () => window.removeEventListener('keydown', k); }, []);
  return (
    <div className="modal" role="dialog" aria-modal="true" aria-label={label} onClick={onClose}>
      <div className="modal__box" style={{ maxWidth: size || (wide ? 560 : 400), textAlign: 'center', ...(size ? { width: `min(${size}px, 100%)` } : null) }} onClick={(e) => e.stopPropagation()}>
        {children}
        <button type="button" className="btn btn--ghost btn--sm" style={{ marginTop: 14 }} onClick={onClose}>اقفل</button>
      </div>
    </div>
  );
}

const QUEUE = { invite: ['send', 'ابعت الدعوة'], remind: ['send', 'ابعت التذكير'], thanks: ['heart', 'ابعت الشكر'], eve: ['bell', 'ابعت التفكير'], live: ['video', 'ابعت لينك البث'], ask: ['ask', 'ابعت السؤال'], news: ['send', 'ابعتله الخبر'] };
function Queue({ inv, list, kind, onSent, onClose }) {
  const [i, setI] = useState(0);
  const g = list[i];
  if (!g) return <Modal label="خلصنا" onClose={onClose}><span className="ig-check" style={{ margin: '0 auto' }}><Icon n="check" size={28} /></span><h3>خلصت القايمة</h3><p className="dim">بعتّ لـ{arNum(list.length)} ضيف.</p></Modal>;
  return (
    <Modal label="إرسال واتساب" onClose={onClose}>
      <p className="dim" style={{ margin: 0 }}>{arNum(i + 1)} من {arNum(list.length)}</p>
      <h3 style={{ margin: '6px 0 4px', fontSize: 26 }}>{g.name}</h3>
      <p className="dim" style={{ margin: '0 0 16px', direction: 'ltr' }}>{g.phone || 'من غير رقم: هتختار الشات بنفسك'}</p>
      <div className="chips" style={{ justifyContent: 'center' }}>
        <button type="button" className="btn btn--gold" onClick={() => { onSent(g, kind); setI(i + 1); }}><Icon n={QUEUE[kind][0]} size={18} />{QUEUE[kind][1]}</button>
        <button type="button" className="btn btn--ghost" onClick={() => setI(i + 1)}>تخطّي</button>
      </div>
      <p className="dim" style={{ fontSize: 13, marginTop: 14 }}>بعد ما تبعت ارجع هنا، والضيف اللي بعده هيكون جاهز.</p>
    </Modal>
  );
}

function Guests({ inv, setInv, gs, live, show, asks, onCards, host, onFam }) {
  const [waOn, setWaOn] = useState(false);
  const [famOpen, setFamOpen] = useState(false);
  const [auto, setAuto] = useState('');
  useEffect(() => { getConfig().then((c) => setWaOn(!!c.wa)); }, []);
  const [txt, setTxt] = useState('');
  const [qr, setQr] = useState(null);
  const [filter, setFilter] = useState('all');
  const [q, setQ] = useState('');
  const [queue, setQueue] = useState(null);
  const [tplOpen, setTplOpen] = useState(false);
  const fileRef = useRef();
  const [grp, setGrp] = useState('');
  const [copyFrom, setCopyFrom] = useState(false);
  const others = useMemo(() => guestListsBesides(inv.id), [inv.id]);
  const canPick = useMemo(canPickContacts, []);
  const ios = useMemo(() => /iPhone|iPad|iPod/.test(navigator.userAgent || '') || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1), []);
  const added = (next) => { const n = next.guests.length - inv.guests.length; setInv(next); show(n ? `اتضاف ${arNum(n)} ضيف` : 'مفيش أسامي جديدة'); };
  const add = (text) => {
    let next = addGuests(inv, text);
    const g0 = grp.trim().slice(0, 40);
    if (g0) next = { ...next, guests: next.guests.map((g, i) => (i >= inv.guests.length && !g.group ? { ...g, group: g0 } : g)) };
    added(next); setTxt('');
  };
  // people from the phone's contacts, a contacts file or another invitation: same number = same guest
  const merge = (people) => added(mergeGuests(inv, people, grp));
  const fromContacts = async () => {
    try { const people = await pickContacts(); if (people.length) merge(people); } catch (e) { show('مقدرناش نفتح جهات الاتصال. ارفع ملف جهات الاتصال بدلها.'); }
  };
  const fromFile = async (f) => {
    const text = await f.text();
    if (isVcf(text) || /\.vcf$/i.test(f.name)) { const people = parseVcf(text); if (people.length) merge(people); else show('الملف ده مفيهوش أسامي.'); } else add(text);
  };
  const { send } = waTools(inv, setInv, live, show);
  const over = eventOver(inv);
  const eve = eveWindow(inv);
  const news = newsOf(inv);
  const hold = onHold(inv);                                        // postponed or cancelled: no invitations or reminders to send
  const streamOn = !over && !hold && streamOk(inv.stream);
  const untold = (g) => !!news && knowsOf(g) && !toldOf(g, news);
  const setG = (g, p) => setInv({ ...inv, guests: inv.guests.map((x) => (x.id === g.id ? { ...x, ...p } : x)) });
  const remove = (g) => setInv({ ...inv, guests: inv.guests.filter((x) => x.id !== g.id) });
  const waiting = gs.filter((g) => ['pending', 'sent', 'opened'].includes(g.status));
  const unsent = gs.filter((g) => g.status === 'pending');
  const shown = gs.filter((g) => (filter === 'all' || (filter === 'waiting' ? ['pending', 'sent', 'opened'].includes(g.status) : g.status === filter)) && (!q || g.name.includes(q) || (g.group || '').includes(q)));
  const exportCsv = () => {
    // what guests typed is text: a cell that starts like a formula gets a quote so Excel doesn't run it
    const txt0 = (v) => (/^[=+\-@]/.test(v || '') ? "'" + v : v || '');
    const hasGifts = (inv.gifts || []).some((x) => x && x.name);
    const rows = [['الاسم', 'الموبايل', 'المجموعة', 'الترابيزة', 'الحالة', 'العدد', 'وصل', 'كلمة', 'اللينك', ...(hasGifts ? ['الهدية'] : []), ...asks.map((a) => a.q)]].concat(gs.map((g) => [txt0(g.name), g.phone, txt0(g.group), txt0(g.table), ST[g.status][0], g.status === 'yes' ? g.count || 1 : '', g.checkedIn ? 'أيوه' : '', txt0(g.note), live ? inviteUrl(inv, g) : '', ...(hasGifts ? [txt0((g.gifts || []).join('، '))] : []), ...asks.map((a) => txt0(g.ans[a.id]))]));
    const csv = '﻿' + rows.map((r) => r.map((c) => `"${String(c ?? '').replace(/"/g, '""')}"`).join(',')).join('\r\n');
    const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([csv], { type: 'text/csv;charset=utf-8' })); a.download = `ضيوف-${title(inv)}.csv`; a.click();
  };
  // «أسامي من أهلكم»: an invitation on the server (not the sample) can send relatives a link, until the event is over
  const famOn = famOk(inv) && !!onFam;
  const famClosed = over || !!(news && news.k === 'off');
  return (
    <div>
      {famOn && <FamReview inv={inv} setInv={setInv} host={host} onFam={onFam} show={show} />}
      {!live && <div className="db-note"><Icon n="clock" size={18} />تقدر تجهّز قايمتك دلوقتي. الإرسال واللينكات الشخصية بتشتغل أول ما الدعوة تتفعّل.</div>}
      <div className="panel">
        <label className="field" style={{ color: 'var(--text)', fontSize: 15, fontWeight: 700 }}>ضيف ضيوفك
          <textarea className="textarea" rows="4" placeholder={'كل ضيف في سطر، والرقم جنبه:\nخالتو منى 01012345678\nأو الصق من Excel: الاسم، الرقم، المجموعة، الترابيزة'} value={txt} onChange={(e) => setTxt(e.target.value)} />
        </label>
        <input className="input db-grp" value={grp} maxLength={40} placeholder="المجموعة (اختياري): أهل العروسة، الصحاب…" aria-label="مجموعة الضيوف الجداد" onChange={(e) => setGrp(e.target.value)} />
        <div className="chips" style={{ marginTop: 12 }}>
          <button type="button" className="btn btn--gold btn--sm" disabled={!txt.trim()} onClick={() => add(txt)}><Icon n="plus" size={16} />ضيفهم</button>
          {canPick && <button type="button" className="btn btn--gold btn--sm db-contacts" onClick={fromContacts}><Icon n="phone" size={16} />من جهات الاتصال</button>}
          <button type="button" className="btn btn--ghost btn--sm" onClick={() => fileRef.current.click()}><Icon n="copy" size={16} />من ملف (Excel أو جهات اتصال)</button>
          <input ref={fileRef} type="file" accept=".csv,.txt,.vcf,.vcard,text/csv,text/plain,text/vcard,text/x-vcard" hidden onChange={async (e) => { const f = e.target.files[0]; if (f) await fromFile(f); e.target.value = ''; }} />
          {others.length > 0 && <button type="button" className="btn btn--ghost btn--sm" onClick={() => setCopyFrom(true)}><Icon n="users" size={16} />من دعوة تانية</button>}
          {gs.length > 0 && <button type="button" className="btn btn--ghost btn--sm" onClick={exportCsv}><Icon n="card" size={16} />نزّل القايمة Excel</button>}
          {gs.length > 0 && onCards && <button type="button" className="btn btn--ghost btn--sm" onClick={onCards}><Icon n="print" size={16} />اطبع كروت ورق</button>}
        </div>
        {!canPick && <p className="dim db-hint">{ios ? 'على الآيفون: من «جهات الاتصال» افتح «القوائم»، ودوس مطوّل على القايمة واختار «تصدير»، وارفع الملف من «من ملف».' : 'تقدر كمان ترفع ملف جهات الاتصال (vcf) اللي بيطلع من «تصدير» في جهات اتصال موبايلك.'}</p>}
        {famOn && !famClosed && (
          <div className="fm-ask">
            <Icon n="users" size={18} />
            <span>كل عيلة عندها ضيوفها؟ ابعتوا لينك لماما أو خالتو، ويضيفوا أسامي ضيوفهم بنفسهم من موبايلهم.</span>
            <button type="button" className="btn btn--ghost btn--sm fm-ask__btn" onClick={() => setFamOpen(true)}><Icon n="link" size={16} />اطلبوا أسامي من أهلكم</button>
          </div>
        )}
        {famOn && famClosed && (host && host.fam && host.fam.links.length > 0) && <button type="button" className="xs-link fm-ask__old" onClick={() => setFamOpen(true)}>لينكات «أسامي من أهلكم»</button>}
      </div>
      {famOpen && <Modal label="أسامي من أهلكم" onClose={() => setFamOpen(false)} size={560}><FamPanel inv={inv} host={host} onFam={onFam} show={show} voice={voice(inv)} title={msgLang(inv) === 'en' ? titleEn(inv) : title(inv)} closed={famClosed} /></Modal>}
      {copyFrom && (
        <Modal label="انقل ضيوف من دعوة تانية" onClose={() => setCopyFrom(false)}>
          <h3 style={{ margin: '0 0 6px', fontSize: 22 }}>ضيوف من دعوة تانية</h3>
          <p className="dim" style={{ margin: '0 0 14px', fontSize: 14 }}>بننقل الأسامي والأرقام والمجموعات بس، والردود والترابيزات بتبدأ من جديد.</p>
          <ul className="db-pick">{others.map((x) => <li key={x.id}><button type="button" onClick={() => { merge(x.guests.map(({ name, phone, group }) => ({ name, phone, group }))); setCopyFrom(false); }}><b>{title(x)}</b><small>{`${arNum(x.guests.length)} ضيف`}</small></button></li>)}</ul>
        </Modal>
      )}

      {hold && <div className="db-note" style={{ marginTop: 18 }}><Icon n="cal" size={18} /><span>{news.k === 'wait' ? 'المناسبة متأجلة، فإرسال الدعوة والتذكير واقف لحد ما تحدد الميعاد الجديد.' : 'المناسبة ملغية، فإرسال الدعوة والتذكير واقف.'}</span></div>}
      {!hold && <div className="db-bulk">
        <button type="button" className="btn btn--gold btn--sm" disabled={!unsent.length} onClick={() => (live ? setQueue({ list: unsent, kind: 'invite' }) : show('الإرسال بيشتغل أول ما الدعوة تتفعّل.'))}><Icon n="send" size={16} />ابعت للي لسه ماتبعتلهمش ({arNum(unsent.length)})</button>
        <button type="button" className="btn btn--ghost btn--sm" disabled={!waiting.length} onClick={() => (live ? setQueue({ list: waiting, kind: 'remind' }) : show('التذكير بيشتغل أول ما الدعوة تتفعّل.'))}><Icon n="bell" size={16} />ذكّر اللي مردّوش ({arNum(waiting.length)})</button>
        <button type="button" className="btn btn--ghost btn--sm" onClick={() => setTplOpen(!tplOpen)} aria-expanded={tplOpen}><Icon n="edit" size={16} />نص الرسالة</button>
        {waOn && live && !inv.demo && <button type="button" className="btn btn--gold btn--sm" disabled={!!auto || !unsent.filter((g) => g.phone).length} onClick={async () => {
          const list = unsent.filter((g) => g.phone); const ok = new Set();
          try {
            for (let i = 0; i < list.length; i += 20) {
              setAuto(`بيتبعت ${arNum(ok.size)} من ${arNum(list.length)}…`);
              const r = await api('wasend', { body: { id: inv.sid, key: inv.key, gids: list.slice(i, i + 20).map((g) => g.id) } });
              r.sent.filter((x) => x.ok).forEach((x) => ok.add(x.gid));
            }
            show(`اتبعت أوتوماتيك لـ${arNum(ok.size)} ضيف`);
          } catch (e) { show(errText(e)); }
          if (ok.size) setInv({ ...inv, guests: inv.guests.map((g) => (ok.has(g.id) ? { ...g, sentAt: g.sentAt || Date.now() } : g)) });
          setAuto('');
        }}><Icon n="spark" size={16} />{auto || 'ابعت للكل أوتوماتيك'}</button>}
      </div>}
      {tplOpen && !hold && (
        <div className="panel" style={{ marginBottom: 14 }}>
          <label className="field">رسالة الدعوة<textarea className="textarea" rows="4" value={inv.waMsg || defMsg(inv)} onChange={(e) => setInv({ ...inv, waMsg: e.target.value })} /></label>
          <label className="field" style={{ marginTop: 10 }}>رسالة التذكير<textarea className="textarea" rows="3" value={inv.waRemind || defRemind(inv)} onChange={(e) => setInv({ ...inv, waRemind: e.target.value })} /></label>
          <p className="dim" style={{ fontSize: 13, margin: '8px 0 0' }}>{'{name}'} اسم الضيف، {'{link}'} لينكه الشخصي، {'{title}'} اسم المناسبة.</p>
          <label className="field" style={{ marginTop: 14 }}>رسالة التفكير بالميعاد<textarea className="textarea" rows="6" value={inv.waEve || defEve(inv)} onChange={(e) => setInv({ ...inv, waEve: e.target.value })} /></label>
          <p className="dim" style={{ fontSize: 13, margin: '8px 0 0' }}>بتتبعت للي أكدوا في آخر ٣ أيام قبل المناسبة، من «نظرة عامة». {'{when}'} اليوم والساعة، {'{place}'} المكان، {'{map}'} لينك الخريطة اللي حطيته، {'{dress}'} الدريس كود والألوان، {'{ride}'} المواصلات، {'{table}'} الترابيزة.</p>
          <EveMore inv={inv} setInv={setInv} />
        </div>
      )}

      <div className="chips" style={{ margin: '8px 0 12px' }}>
        {[['all', 'الكل'], ['yes', 'جايين'], ['maybe', 'يمكن'], ['no', 'مش جايين'], ['waiting', 'لسه مردّوش']].map(([k, l]) => <button key={k} type="button" className="chip" aria-pressed={filter === k} onClick={() => setFilter(k)}>{l}</button>)}
        <input className="input db-search" placeholder="دوّر باسم أو مجموعة" value={q} onChange={(e) => setQ(e.target.value)} aria-label="دوّر" />
      </div>
      <div className="scrollx">
        <table className="tbl">
          <thead><tr><th>الضيف</th><th>الحالة</th><th>المقاعد</th><th>الترابيزة</th>{inv.split && <th>الحفلة</th>}<th>إرسال</th><th><span className="sr">خيارات</span></th></tr></thead>
          <tbody>
            {shown.map((g) => (
              <tr key={g.id}>
                <td><b>{g.name}</b><small className="dim" style={{ display: 'block' }}>{[g.group, g.phone].filter(Boolean).join(' · ')}{g.opens ? ` · فتحها ${arNum(g.opens)}×` : ''}{g.eveAt && !g.thankedAt ? ' · اتفكّر ✓' : ''}{g.thankedAt ? ' · اتشكر ✓' : ''}{g.liveAt && !g.thankedAt ? ' · اتبعتله البث ✓' : ''}{news && toldOf(g, news) ? ' · اتبلّغ بالتغيير ✓' : ''}</small>{g.note && <small style={{ display: 'block', color: 'var(--gold)' }}>«{g.note}»</small>}{g.gifts && g.gifts.length > 0 && <small className="db-gift"><Icon n="gift" size={13} /><span className="notr">{g.gifts.join('، ')}</span></small>}<AnswerLines asks={asks} ans={g.ans} /></td>
                <td><span className="db-pill" style={{ color: ST[g.status][1], borderColor: ST[g.status][1] }}>{ST[g.status][0]}{g.status === 'yes' && g.count > 1 ? ` · ${arNum(g.count)}` : ''}</span>{g.stale && <small className="db-stale">قبل التغيير</small>}
                  {!g.replied && <select className="db-st" value={['yes', 'no', 'maybe'].includes(g.status) ? g.status : ''} onChange={(e) => setG(g, { status: e.target.value || 'pending' })} aria-label={'سجّل رد ' + g.name + ' بنفسك'}><option value="">سجّل الرد بنفسك</option><option value="yes">جاي</option><option value="maybe">يمكن</option><option value="no">مش جاي</option></select>}
                </td>
                <td className="db-cnt"><span className="db-num"><span className="dim db-cnt__l">المقاعد</span><button type="button" aria-label="أقل" onClick={() => setG(g, { max: Math.max(0, (g.max || 0) - 1) })}>−</button>{g.max ? arNum(g.max) : '—'}<button type="button" aria-label="أكتر" onClick={() => setG(g, { max: Math.min(20, (g.max || 0) + 1) })}>+</button></span></td>
                <td><input className="input db-table" value={g.table || ''} placeholder="—" aria-label={'ترابيزة ' + g.name} onChange={(e) => setG(g, { table: e.target.value.slice(0, 12) })} /></td>
                {inv.split && <td><select className="db-st" value={g.party || 0} aria-label={'حفلة ' + g.name} onChange={(e) => setG(g, { party: Number(e.target.value) })}><option value={0}>الاتنين</option><option value={1}>{inv.split.l1 || 'الأولى'}</option><option value={2}>{inv.split.l2 || 'التانية'}</option></select></td>}
                <td>{over && thankable(g)
                  ? <button type="button" className="btn btn--ghost btn--sm" onClick={() => send(g, 'thanks')}><Icon n="heart" size={16} />{g.thankedAt ? 'اشكره تاني' : 'اشكره'}</button>
                  : untold(g)
                  ? <button type="button" className="btn btn--ghost btn--sm" onClick={() => send(g, 'news')}><Icon n="cal" size={16} />بلّغه بالتغيير</button>
                  : hold
                  ? (toldOf(g, news) ? <button type="button" className="btn btn--ghost btn--sm" onClick={() => send(g, 'news')}><Icon n="cal" size={16} />بلّغه تاني</button> : <span className="dim">—</span>)
                  : eve && g.status === 'yes'
                  ? <button type="button" className="btn btn--ghost btn--sm" onClick={() => send(g, 'eve')}><Icon n="bell" size={16} />{g.eveAt ? 'فكّره تاني' : 'فكّره بالميعاد'}</button>
                  : streamOn && g.status === 'no'
                  ? <button type="button" className="btn btn--ghost btn--sm" onClick={() => send(g, 'live')}><Icon n="video" size={16} />{g.liveAt ? 'ابعتله البث تاني' : 'ابعتله البث'}</button>
                  : <button type="button" className="btn btn--ghost btn--sm" onClick={() => send(g, ['sent', 'opened'].includes(g.status) ? 'remind' : 'invite')}><Icon n="send" size={16} />{['sent', 'opened'].includes(g.status) ? 'ذكّره' : 'واتساب'}</button>}</td>
                <td><div className="db-acts">
                  <button type="button" aria-label="انسخ لينك الضيف" title="انسخ اللينك" onClick={async () => { if (!live) { show('اللينك بيشتغل بعد التفعيل'); return; } await copyText(inviteUrl(inv, g)); show('اتنسخ لينك ' + g.name); }}><Icon n="link" size={18} /></button>
                  <button type="button" aria-label="كود الدخول" title="كود الدخول" onClick={() => (live ? setQr(g) : show('الكود بيشتغل بعد التفعيل'))}><Icon n="qr" size={18} /></button>
                  <button type="button" aria-label="امسح الضيف" title="امسح" onClick={() => remove(g)}><Icon n="trash" size={18} /></button>
                </div></td>
              </tr>
            ))}
            {!shown.length && <tr><td colSpan="6" className="dim">{gs.length ? 'مفيش ضيوف بالفلتر ده.' : 'مفيش ضيوف لسه. ضيفهم من فوق.'}</td></tr>}
          </tbody>
        </table>
      </div>
      <p className="dim" style={{ fontSize: 13 }}>المقاعد: أقصى عدد يقدر الضيف يأكده (معاه كام فرد). الترابيزة بتظهر للضيف جوه دعوته وعلى كود الدخول.</p>
      {qr && <Modal label={'كود ' + qr.name} onClose={() => setQr(null)}><p className="dim" style={{ margin: 0 }}>كود الدخول</p><h3 style={{ margin: '4px 0 16px', fontSize: 24 }}>{qr.name}</h3><QrBox text={entryUrl(inv, qr)} /><p className="dim" style={{ fontSize: 13 }}>الكود ده بيظهر للضيف جوه دعوته بعد ما يأكد. اللي على الباب بيمسحه بكاميرا الموبايل.</p></Modal>}
      {queue && <Queue inv={inv} list={queue.list} kind={queue.kind} onSent={send} onClose={() => setQueue(null)} />}
    </div>
  );
}

function Door({ inv, gs, host, refresh, live, show }) {
  const [q, setQ] = useState('');
  const [scan, setScan] = useState(false);
  const vid = useRef();
  const stop = useRef(false);
  const confirmed = gs.filter((g) => g.status === 'yes');
  const expected = confirmed.reduce((t, g) => t + Math.max(1, g.count || 1), 0);
  const arrived = gs.filter((g) => g.checkedIn).reduce((t, g) => t + Math.max(1, g.count || 1), 0);
  const toggle = async (g, v) => {
    if (!live) { show('وضع الباب بيشتغل بعد التفعيل'); return; }
    try { await api('checkin', { body: { id: inv.sid, key: inv.key, gid: g.id, v: v ?? !g.checkedIn } }); refresh(); show(v === false || g.checkedIn ? `اتلغى وصول ${g.name}` : `${g.name} وصل`); } catch (e) { show(errText(e)); }
  };
  useEffect(() => () => { stop.current = true; }, []);
  const startScan = async () => {
    if (!('BarcodeDetector' in window) || !navigator.mediaDevices) { show('على الآيفون: امسح الكود بكاميرا الموبايل العادية من «لينك الباب».'); return; }
    try {
      const det = new window.BarcodeDetector({ formats: ['qr_code'] });
      const stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: 'environment' } });
      setScan(true); stop.current = false;
      setTimeout(async () => {
        const v = vid.current; if (!v) return;
        v.srcObject = stream; await v.play();
        let last = '';
        const tick = async () => {
          if (stop.current) { stream.getTracks().forEach((t) => t.stop()); return; }
          try {
            const r = await det.detect(v);
            const raw = r[0] && r[0].rawValue;
            const m = raw && raw.match(/\/q\/([a-z0-9]+)\/([a-z0-9]+)/);
            if (m && m[1] === inv.sid && raw !== last) { last = raw; const g = gs.find((x) => x.id === m[2]); if (g) await toggle(g, true); }
          } catch (e) { /* keep scanning */ }
          setTimeout(tick, 400);
        };
        tick();
      }, 50);
    } catch (e) { show('محتاجين إذن الكاميرا عشان نمسح.'); }
  };
  const list = gs.filter((g) => (g.status === 'yes' || g.checkedIn) && (!q || g.name.includes(q)));
  return (
    <div className="db-door">
      <div className="db-door__top panel">
        <div><p className="dim" style={{ margin: 0 }}>في القاعة دلوقتي</p><p className="kpi" style={{ margin: 0 }}>{arrived} <span className="dim" style={{ fontSize: 20 }}>من {expected}</span></p></div>
        <div className="db-bar"><span style={{ width: (expected ? Math.min(100, (arrived / expected) * 100) : 0) + '%' }} /></div>
        <div className="chips">
          <button type="button" className="btn btn--gold" onClick={() => (scan ? (stop.current = true, setScan(false)) : startScan())}><Icon n="qr" size={18} />{scan ? 'وقّف المسح' : 'امسح كود ضيف'}</button>
          {live && <button type="button" className="btn btn--ghost" onClick={async () => { await copyText(doorUrl(inv)); show('اتنسخ لينك الباب. ابعته للي واقف على الباب.'); }}><Icon n="link" size={18} />لينك الباب</button>}
        </div>
      </div>
      {scan && <video ref={vid} className="db-video" playsInline muted />}
      <input className="input" placeholder="دوّر باسم الضيف" value={q} onChange={(e) => setQ(e.target.value)} style={{ marginTop: 16 }} aria-label="دوّر باسم الضيف" />
      <ul className="db-list">
        {list.map((g) => (
          <li key={g.id}><span><b>{g.name}</b><small>{g.count > 1 ? `ومعاه ${arNum(g.count - 1)}` : 'لوحده'}{g.table ? ` · ترابيزة ${arNum(g.table)}` : ''}</small></span>
            <button type="button" className={'btn btn--sm ' + (g.checkedIn ? 'btn--gold' : 'btn--ghost')} aria-pressed={!!g.checkedIn} onClick={() => toggle(g)}>{g.checkedIn ? 'وصل' : 'سجّل وصوله'}</button></li>
        ))}
        {!list.length && <li className="dim">مفيش ضيوف أكدوا لسه.</li>}
      </ul>
    </div>
  );
}

function CityMap({ cities }) {
  const pts = cities.filter((c) => isFinite(c.lat) && isFinite(c.lon));
  if (!pts.length) return null;
  const lons = pts.map((p) => p.lon); const lats = pts.map((p) => p.lat);
  const pad = 3;
  const x0 = Math.min(...lons) - pad; const x1 = Math.max(...lons) + pad; const y0 = Math.min(...lats) - pad; const y1 = Math.max(...lats) + pad;
  const W = 600; const H = Math.max(220, Math.min(380, (W * (y1 - y0)) / Math.max(1, x1 - x0)));
  const X = (lon) => ((lon - x0) / Math.max(1, x1 - x0)) * W; const Y = (lat) => H - ((lat - y0) / Math.max(1, y1 - y0)) * H;
  const max = Math.max(...pts.map((p) => p.n));
  return (
    <svg viewBox={`0 0 ${W} ${H}`} className="db-map" role="img" aria-label="أماكن الضيوف">
      {Array.from({ length: 7 }, (_, i) => <line key={'v' + i} x1={(i * W) / 6} x2={(i * W) / 6} y1="0" y2={H} />)}
      {Array.from({ length: 5 }, (_, i) => <line key={'h' + i} y1={(i * H) / 4} y2={(i * H) / 4} x1="0" x2={W} />)}
      {pts.map((p) => <g key={p.name + p.lat}><circle cx={X(p.lon)} cy={Y(p.lat)} r={6 + 18 * Math.sqrt(p.n / max)} /><text x={X(p.lon)} y={Y(p.lat) - 10 - 18 * Math.sqrt(p.n / max)}>{p.name} · {arNum(p.n)}</text></g>)}
    </svg>
  );
}

function PhotoUpload({ inv, host, show }) {
  const [ids, setIds] = useState((host && host.gallery) || []);
  const [busy, setBusy] = useState(false);
  const ref = useRef();
  useEffect(() => { if (host && host.gallery) setIds(host.gallery); }, [host]);
  const up = async (files) => {
    setBusy(true);
    let list = ids;
    for (const f of Array.from(files).slice(0, 12 - ids.length)) {
      try {
        const im = await shrinkImage(f, 1400, 0.82, 580000);
        const r = await api('gput', { body: { id: inv.sid, key: inv.key, mime: im.mime, data: im.data } });
        list = r.gallery; setIds(list);
      } catch (e) { show(e.message === 'gallery full' ? 'وصلتوا لـ 12 صورة، ده الحد.' : errText(e)); break; }
    }
    setBusy(false);
    show('الصور اتضافت للدعوة');
  };
  const del = async (mid) => {
    if (!confirm('تشيلوا الصورة دي من الدعوة؟')) return;
    try { const r = await api('gdel', { body: { id: inv.sid, key: inv.key, mid } }); setIds(r.gallery); } catch (e) { show(errText(e)); }
  };
  return (
    <div className="panel db-song">
      <h3 style={{ margin: '0 0 6px', fontSize: 18 }}><Icon n="photo" size={18} /> صوركم في الدعوة</h3>
      <p className="dim" style={{ margin: '0 0 12px', fontSize: 14 }}>صور الخطوبة أو السيشن، بتظهر للضيوف جوه الدعوة تحت «صورنا». لحد 12 صورة.</p>
      {ids.length > 0 && <div className="db-gal">{ids.map((mid) => <span key={mid} className="db-gal__i"><img src={'/api/t?a=m&mid=' + mid} alt="" loading="lazy" /><button type="button" aria-label="شيل الصورة" onClick={() => del(mid)}><Icon n="close" size={14} /></button></span>)}</div>}
      {ids.length < 12 && <button type="button" className="btn btn--ghost btn--sm" disabled={busy} onClick={() => ref.current.click()}><Icon n="plus" size={16} />{busy ? 'بيترفعوا…' : 'ارفعوا صوركم'}</button>}
      <input ref={ref} type="file" accept="image/*" multiple hidden onChange={(e) => { up(e.target.files); e.target.value = ''; }} />
    </div>
  );
}

function SongUpload({ inv, setInv, show }) {
  const [busy, setBusy] = useState(false);
  const ref = useRef();
  const up = async (f) => {
    if (!f) return;
    if (f.size > 3.4 * 1024 * 1024) { show('الأغنية أكبر من 3.4 ميجا. قصّها أو اختار نسخة أصغر.'); return; }
    setBusy(true);
    try {
      const b64 = await blobToB64(f);
      const size = 600000; const n = Math.ceil(b64.length / size);
      let v = null;
      for (let i = 0; i < n; i++) { const r = await api('songput', { body: { id: inv.sid, key: inv.key, i, n, mime: f.type || 'audio/mpeg', data: b64.slice(i * size, (i + 1) * size) } }); if (r.v) v = r.v; }
      const next = { ...inv, music: 'custom', songV: v || Date.now() };
      await pushContent(next); setInv(next); show('الأغنية اترفعت، وبتشتغل للضيوف دلوقتي.');
    } catch (e) { show(errText(e)); }
    setBusy(false);
  };
  return (
    <div className="panel db-song">
      <h3 style={{ margin: '0 0 6px', fontSize: 18 }}><Icon n="music" size={18} /> الموسيقى</h3>
      <p className="dim" style={{ margin: '0 0 12px', fontSize: 14 }}>دلوقتي: {inv.music === 'custom' ? 'أغنيتكم الخاصة' : (MUSIC.find((m) => m.id === inv.music) || {}).ar || 'سهرة رومانسية'}</p>
      <div className="chips">
        <button type="button" className="btn btn--ghost btn--sm" disabled={busy} onClick={() => ref.current.click()}><Icon n="plus" size={16} />{busy ? 'بيترفع…' : 'ارفع أغنيتكم'}</button>
        <a className="btn btn--ghost btn--sm" href={'/create?id=' + inv.id + '&step=2'}>اختار من مكتبتنا</a>
      </div>
      <input ref={ref} type="file" accept="audio/*" hidden onChange={(e) => { up(e.target.files[0]); e.target.value = ''; }} />
      <p className="dim" style={{ fontSize: 12, margin: '10px 0 0' }}>ارفعوا بس أغنية من حقكم تستخدموها.</p>
    </div>
  );
}

function Eve({ inv, setInv, gs, live, show }) {
  const yes = gs.filter((g) => g.status === 'yes');
  const maybe = gs.filter((g) => g.status === 'maybe');
  const [who, setWho] = useState('yes');
  const [edit, setEdit] = useState(false);
  const [queue, setQueue] = useState(null);
  const { send, msgFor } = waTools(inv, setInv, live, show);
  const pool = who === 'yes' ? yes : yes.concat(maybe);
  const left = pool.filter((g) => !g.eveAt);
  const done = pool.length - left.length;
  const first = pool[0] || yes[0];
  return (
    <div className="panel db-thx db-eve">
      <h3 style={{ margin: '0 0 4px', fontSize: 18 }}><Icon n="bell" size={18} /> فكّر ضيوفك بالميعاد</h3>
      <p className="dim" style={{ margin: '0 0 12px', fontSize: 14 }}>ابعت لكل ضيف أكّد رسالة باسمه على واتساب: اليوم والساعة والمكان، ولينكه اللي بيفتح على كود دخوله وترابيزته والخريطة على طول.</p>
      <div className="chips" role="group" aria-label="مين يوصله التفكير">
        {[['yes', 'اللي أكدوا', yes.length], ['ym', 'أكدوا ويمكن', yes.length + maybe.length]].map(([k, l, n]) => <button key={k} type="button" className="chip" aria-pressed={who === k} onClick={() => setWho(k)}>{l} ({arNum(n)})</button>)}
      </div>
      {pool.length > 0 && done > 0 && <p className="dim db-thx__n">{left.length ? `اتفكّر ${arNum(done)} من ${arNum(pool.length)}` : 'كلهم اتفكّروا 🤍'}</p>}
      {!pool.length && <p className="dim db-thx__n">محدش أكّد لسه. أول ما الردود توصل هتقدر تفكّرهم من هنا.</p>}
      <div className="chips" style={{ marginTop: 10 }}>
        <button type="button" className="btn btn--gold btn--sm" disabled={!left.length} onClick={() => (live ? setQueue(left) : show('التفكير بالميعاد بيشتغل أول ما الدعوة تتفعّل.'))}><Icon n="send" size={16} />ابعت التفكير ({arNum(left.length)})</button>
        <button type="button" className="btn btn--ghost btn--sm" onClick={() => setEdit(!edit)} aria-expanded={edit}><Icon n="edit" size={16} />نص رسالة التفكير</button>
      </div>
      {edit && (
        <div style={{ marginTop: 12 }}>
          <label className="field">رسالة التفكير بالميعاد<textarea className="textarea" rows="7" value={inv.waEve || defEve(inv)} onChange={(e) => setInv({ ...inv, waEve: e.target.value })} /></label>
          <p className="dim" style={{ fontSize: 13, margin: '8px 0 0' }}>{'{when}'} اليوم والساعة، {'{place}'} المكان، {'{map}'} لينك الخريطة اللي حطيته، {'{dress}'} الدريس كود والألوان، {'{ride}'} المواصلات، {'{table}'} الترابيزة، {'{name}'} اسم الضيف، {'{link}'} لينكه الشخصي. السطر اللي معلومته مش متسجّلة بيتشال لوحده.</p>
          <EveMore inv={inv} setInv={setInv} />
          {first && <><p className="dim" style={{ fontSize: 13, margin: '12px 0 6px' }}>كده هتوصل لـ{first.name}:</p><pre className="db-eve__pv notr" dir={msgLang(inv) === 'en' ? 'ltr' : 'rtl'}>{msgFor(first, 'eve')}</pre></>}
        </div>
      )}
      {queue && <Queue inv={inv} list={queue} kind="eve" onSent={send} onClose={() => setQueue(null)} />}
    </div>
  );
}

function LivePanel({ inv, setInv, gs, live, show }) {
  const no = gs.filter((g) => g.status === 'no');
  const maybe = gs.filter((g) => g.status === 'maybe');
  const [pick, setWho] = useState('');
  const who = pick || (no.length ? 'no' : 'nm');
  const [edit, setEdit] = useState(false);
  const [queue, setQueue] = useState(null);
  const { send, msgFor } = waTools(inv, setInv, live, show);
  const pool = who === 'no' ? no : who === 'nm' ? no.concat(maybe) : gs;
  const left = pool.filter((g) => !g.liveAt);
  const done = pool.length - left.length;
  const first = pool[0] || gs[0];
  const where = platformOf(inv.stream, EN ? 'en' : 'ar');
  return (
    <div className="panel db-thx db-live">
      <h3 style={{ margin: '0 0 4px', fontSize: 18 }}><Icon n="video" size={18} /> البث المباشر</h3>
      <p className="dim" style={{ margin: '0 0 10px', fontSize: 14 }}>ابعت لينك البث للي مش هيقدروا ييجوا: رسالة باسمه على واتساب فيها ميعاد البث واللينك. والضيوف كلهم بيلاقوا زرار البث جوه الدعوة، وبيتعلّم «مباشر دلوقتي» وقت الحفلة.</p>
      <p className="db-live__url"><Icon n="link" size={14} /><span dir="ltr" className="notr">{inv.stream}</span>{where && <small className="dim">{where}</small>}</p>
      <div className="chips" role="group" aria-label="مين يوصله لينك البث">
        {[['no', 'اللي اعتذروا', no.length], ['nm', 'اعتذروا ويمكن', no.length + maybe.length], ['all', 'كل المعزومين', gs.length]].map(([k, l, n]) => <button key={k} type="button" className="chip" aria-pressed={who === k} onClick={() => setWho(k)}>{l} ({arNum(n)})</button>)}
      </div>
      {pool.length > 0 && done > 0 && <p className="dim db-thx__n">{left.length ? `اتبعت البث لـ${arNum(done)} من ${arNum(pool.length)}` : 'كلهم وصلهم لينك البث 🤍'}</p>}
      {!pool.length && <p className="dim db-thx__n">{who === 'no' ? 'محدش اعتذر لحد دلوقتي. تقدر تختار «كل المعزومين».' : 'مفيش ضيوف هنا لسه.'}</p>}
      <div className="chips" style={{ marginTop: 10 }}>
        <button type="button" className="btn btn--gold btn--sm" disabled={!left.length} onClick={() => (live ? setQueue(left) : show('لينك البث بيتبعت أول ما الدعوة تتفعّل.'))}><Icon n="send" size={16} />ابعت لينك البث ({arNum(left.length)})</button>
        <button type="button" className="btn btn--ghost btn--sm" onClick={() => setEdit(!edit)} aria-expanded={edit}><Icon n="edit" size={16} />نص رسالة البث</button>
      </div>
      {edit && (
        <div style={{ marginTop: 12 }}>
          <label className="field">رسالة البث المباشر<textarea className="textarea" rows="5" value={inv.waLive || defLive(inv)} onChange={(e) => setInv({ ...inv, waLive: e.target.value })} /></label>
          <p className="dim" style={{ fontSize: 13, margin: '8px 0 0' }}>{'{stream}'} لينك البث، {'{when}'} ميعاده، {'{name}'} اسم الضيف، {'{link}'} لينكه الشخصي.</p>
          {first && <><p className="dim" style={{ fontSize: 13, margin: '12px 0 6px' }}>كده هتوصل لـ{first.name}:</p><pre className="db-eve__pv notr" dir={msgLang(inv) === 'en' ? 'ltr' : 'rtl'}>{msgFor(first, 'live')}</pre></>}
        </div>
      )}
      {queue && <Queue inv={inv} list={queue} kind="live" onSent={send} onClose={() => setQueue(null)} />}
    </div>
  );
}

function Thanks({ inv, setInv, gs, live, show }) {
  const came = gs.filter((g) => g.checkedIn);
  const yes = gs.filter(thankable);
  const [pick, setWho] = useState('');
  const who = pick || (came.length ? 'came' : 'yes');   // check-ins arrive with the server data, so the default follows them
  const [edit, setEdit] = useState(false);
  const [queue, setQueue] = useState(null);
  const { send } = waTools(inv, setInv, live, show);
  const pool = who === 'came' ? came : who === 'yes' ? yes : gs;
  const left = pool.filter((g) => !g.thankedAt);
  const done = pool.length - left.length;
  return (
    <div className="panel db-thx">
      <h3 style={{ margin: '0 0 4px', fontSize: 18 }}><Icon n="heart" size={18} /> قول شكرًا لضيوفك</h3>
      <p className="dim" style={{ margin: '0 0 12px', fontSize: 14 }}>{hasAlbum(inv) ? 'ابعت لكل ضيف رسالة شكر باسمه على واتساب، ومعاها لينك ألبوم اليوم: يشوف الصور ويضيف صوره ورسايله الصوتية.' : 'ابعت لكل ضيف رسالة شكر باسمه على واتساب، ومعاها لينك الدعوة للذكرى.'}</p>
      <div className="chips" role="group" aria-label="مين يوصله الشكر">
        {[['came', 'اللي حضروا', came.length], ['yes', 'اللي أكدوا', yes.length], ['all', 'كل المعزومين', gs.length]].map(([k, l, n]) => <button key={k} type="button" className="chip" aria-pressed={who === k} onClick={() => setWho(k)}>{l} ({arNum(n)})</button>)}
      </div>
      {pool.length > 0 && <p className="dim db-thx__n">{done ? (left.length ? `اتشكر ${arNum(done)} من ${arNum(pool.length)}` : 'كلهم اتشكروا 🤍') : who === 'came' ? 'اللي اتسجّل وصولهم على الباب.' : ''}</p>}
      {!pool.length && <p className="dim db-thx__n">{who === 'came' ? 'محدش اتسجّل وصوله على الباب. اختار «اللي أكدوا».' : 'مفيش ضيوف هنا لسه.'}</p>}
      <div className="chips" style={{ marginTop: 10 }}>
        <button type="button" className="btn btn--gold btn--sm" disabled={!left.length} onClick={() => (live ? setQueue(left) : show('الشكر بيشتغل أول ما الدعوة تتفعّل.'))}><Icon n="send" size={16} />ابعت الشكر ({arNum(left.length)})</button>
        <button type="button" className="btn btn--ghost btn--sm" onClick={() => setEdit(!edit)} aria-expanded={edit}><Icon n="edit" size={16} />نص رسالة الشكر</button>
      </div>
      {edit && (
        <div style={{ marginTop: 12 }}>
          <label className="field">رسالة الشكر<textarea className="textarea" rows="5" value={inv.waThanks || defThanks(inv)} onChange={(e) => setInv({ ...inv, waThanks: e.target.value })} /></label>
          <p className="dim" style={{ fontSize: 13, margin: '8px 0 0' }}>{'{name}'} اسم الضيف، {'{link}'} لينكه الشخصي، {'{title}'} اسم المناسبة.</p>
          {(inv.gifts || []).some((x) => x && x.name) && <p className="dim" style={{ fontSize: 13, margin: '6px 0 0' }}>{'{gift}'} الهدية اللي حجزها من قايمتكم. السطر اللي فيه بيتشال لوحده من رسالة اللي محجزش.</p>}
        </div>
      )}
      {queue && <Queue inv={inv} list={queue} kind="thanks" onSent={send} onClose={() => setQueue(null)} />}
    </div>
  );
}

// The gift list: which gifts guests reserved from their invitation and under whose name, so the hosts know what's
// coming and whom to thank. A reservation can be freed here (a guest changed their mind on the phone). In the report it
// prints without the buttons.
function GiftBoard({ inv, host, live, show, onGifts, print }) {
  const [busy, setBusy] = useState('');
  const list = (inv.gifts || []).filter((g) => g && g.name);
  if (!list.length) return null;
  const res = (host && host.gifts) || {};
  const byId = Object.fromEntries((inv.guests || []).map((g) => [g.id, g.name]));
  const who = (r) => (r.gid && byId[r.gid]) || r.by || t('ضيف', 'a guest');
  const taken = list.filter((g) => res[g.id]);
  const day = (at) => new Date(at).toLocaleDateString(EN ? 'en-GB' : 'ar-EG', { day: 'numeric', month: 'numeric' });
  const free = async (g) => {
    if (!confirm(`نرجّع «${g.name}» متاحة في القايمة؟ الحجز اللي باسم ${who(res[g.id])} هيتلغي.`)) return;
    setBusy(g.id);
    try { const r = await api('giftrel', { body: { id: inv.sid, key: inv.key, gift: g.id } }); onGifts(r.gifts || {}); show('الهدية رجعت متاحة في القايمة.'); } catch (e) { show(errText(e)); }
    setBusy('');
  };
  const copy = async () => {
    const lines = list.map((g) => (res[g.id] ? `✓ ${g.name}: ${t('محجوزة باسم', 'reserved by')} ${who(res[g.id])}` : `○ ${g.name}: ${t('لسه متاحة', 'still free')}`));
    await copyText([`${t('قايمة الهدايا', 'Gift list')} · ${EN ? titleEn(inv) : title(inv)}`, ...lines].join('\n'));
    show('اتنسخت القايمة');
  };
  return (
    <div className={'panel db-gifts' + (print ? ' db-gifts--print' : '')} id={print ? undefined : 'gifts'} style={{ marginTop: 20 }}>
      <div className="db-feedh"><h3 style={{ margin: 0, fontSize: 18 }}><Icon n="gift" size={18} /> قايمة الهدايا</h3><span className="db-gifts__n">{`اتحجز ${arNum(taken.length)} من ${arNum(list.length)}`}</span></div>
      {!print && <p className="dim" style={{ margin: '6px 0 0', fontSize: 14 }}>ضيوفكم بيحجزوا من دعوتهم الهدية اللي هيجيبوها، عشان محدش يكرر نفس الهدية.</p>}
      <ul className="db-list db-gifts__list">
        {list.map((g) => {
          const r = res[g.id];
          return (
            <li key={g.id} className={r ? 'is-taken' : ''}>
              <span><b className="notr">{g.name}</b>{r ? <small><span>محجوزة باسم</span> <bdi className="notr">{who(r)}</bdi>{r.at ? <span className="notr">{' · ' + day(r.at)}</span> : null}</small> : <small className="dim">لسه متاحة</small>}</span>
              {r && !print && live ? <button type="button" className="btn btn--ghost btn--sm" disabled={busy === g.id} onClick={() => free(g)}>فكّ الحجز</button> : <span className="db-dot" style={{ background: r ? 'var(--gold)' : 'rgba(255,244,230,.2)' }} />}
            </li>
          );
        })}
      </ul>
      {!print && (
        <div className="chips" style={{ marginTop: 12 }}>
          <button type="button" className="btn btn--ghost btn--sm" onClick={copy}><Icon n="copy" size={16} />انسخ القايمة</button>
          {!inv.demo && <a className="btn btn--ghost btn--sm" href={'/create?id=' + inv.id + '&step=3#gifts'}><Icon n="edit" size={16} />عدّل القايمة</a>}
        </div>
      )}
      {!print && !live && <p className="dim" style={{ margin: '10px 0 0', fontSize: 13 }}>{inv.demo ? 'في الدعوة الحقيقية، كل هدية بتتحجز بتظهر هنا باسم اللي حجزها.' : 'الحجوزات بتظهر هنا أول ما الدعوة تتفعّل وضيوفكم يفتحوها.'}</p>}
    </div>
  );
}

function Overview({ inv, setInv, gs, host, live, show, onPic, onCards, onShop, onAnswers, onPlan, plan, onAlbum, onGifts, onNext, onGuests }) {
  const now = useNow(60000);
  const yes = gs.filter((g) => g.status === 'yes');
  const extra = host ? Object.entries(host.rsvps || {}).filter(([k]) => k.startsWith('x:')).map(([, r]) => r) : [];
  const people = yes.reduce((t, g) => t + Math.max(1, g.count || 1), 0) + extra.filter((r) => r.s === 'yes').reduce((t, r) => t + (r.c || 1), 0);
  const days = Math.max(0, Math.ceil((new Date(inv.date + 'T' + (inv.time || '20:00')).getTime() - now) / 864e5));
  const c = (s) => gs.filter((g) => g.status === s).length + extra.filter((r) => r.s === s).length;
  const waiting = gs.filter((g) => ['pending', 'sent', 'opened'].includes(g.status)).length;
  const total = gs.length + extra.length || 1;
  const opens = host ? host.opens || {} : {};
  const src = SRC_SEEN.map(([k, l]) => [l, opens['s:' + k] || 0]).filter(([, n]) => n);
  const srcMax = Math.max(1, ...src.map(([, n]) => n));
  const cities = Object.entries(opens).filter(([k]) => k.startsWith('c:')).map(([k, n]) => { const [name, cc, lat, lon] = k.slice(2).split('|'); return { name, cc, lat: parseFloat(lat), lon: parseFloat(lon), n }; }).sort((a, b) => b.n - a.n);
  const feed = [...gs.filter((g) => g.replied).map((g) => ({ n: g.name, s: g.status, c: g.count, note: g.note, at: g.replied })), ...extra.map((r) => ({ n: r.n, s: r.s, c: r.c, note: r.note, at: r.at }))].sort((a, b) => b.at - a.at).slice(0, 8);
  const [print, setPrint] = useState(false);
  const over = eventOver(inv);
  const news = newsOf(inv);
  const hold = onHold(inv);
  const real = live || !!inv.demo;
  const newsTools = waTools(inv, setInv, real, show);
  const [nq, setNq] = useState(null);
  const seen = gs.some(knowsOf) || !!opens.all;                     // somebody may know the old plan
  return (
    <div className="db-ov">
      {news && !over && <NewsPanel key={news.at} inv={inv} gs={gs} msgFor={(g) => newsTools.msgFor(g, 'news')} tpl={TPL.news(inv)} setTpl={(t) => setInv({ ...inv, waNews: { at: news.at, t } })} dir={msgLang(inv) === 'en' ? 'ltr' : 'rtl'}
        onQueue={(l) => (real ? setNq(l) : show('الخبر بيتبعت أول ما الدعوة تتفعّل.'))} onEdit={onPlan} onClear={() => { if (hold && gs.some((g) => toldOf(g, news))) { onPlan(); show('فيه ضيوف اتبلّغوا. حدد الميعاد، وابعتلهم إنها رجعت.'); return; } if (confirm(news.k === 'moved' ? 'نشيل إعلان التغيير من الدعوة؟ الميعاد والمكان الجداد هيفضلوا زي ما هما.' : 'نرجّع الدعوة زي ما كانت، بنفس الميعاد القديم وتأكيد الحضور؟')) plan('clear'); }} />}
      {!news && !over && inv.prev && seen && <NewsNudge prev={inv.prev} inv={inv} onTell={() => plan('moved')} onSkip={() => plan('skip')} />}
      {nq && <Queue inv={inv} list={nq} kind="news" onSent={newsTools.send} onClose={() => setNq(null)} />}
      {over && <Thanks inv={inv} setInv={setInv} gs={gs} live={live || !!inv.demo} show={show} />}
      {over && live && host && host.albumCount > 0 && onAlbum && <p className="nw-start kp-nudge"><Icon n="photo" size={18} /><span>ضيوفكم سابولكم ذكريات حلوة في الألبوم.</span><button type="button" className="xs-link" onClick={onAlbum}>نزّلوها واطبعوا كتاب التهاني</button></p>}
      {!over && eveWindow(inv, now) && <Eve inv={inv} setInv={setInv} gs={gs} live={live || !!inv.demo} show={show} />}
      {!over && !hold && streamOk(inv.stream) && <LivePanel inv={inv} setInv={setInv} gs={gs} live={live || !!inv.demo} show={show} />}
      <div className="db-stats">
        <Stat n={people} l="هيحضروا" c="var(--gold)" /><Stat n={c('maybe')} l="يمكن" c="#FF9AC4" /><Stat n={c('no')} l="مش جايين" c="#B4AECD" /><Stat n={waiting} l="لسه مردّوش" c="#7FB2FF" /><Stat n={opens.all || 0} l="فتحة للدعوة" c="#B79CFF" /><Stat n={hold ? '—' : days} l="يوم فاضل" />
      </div>
      <div className="db-seg" aria-hidden="true">
        <span style={{ flex: c('yes') / total, background: 'var(--gold)' }} /><span style={{ flex: c('maybe') / total, background: '#FF9AC4' }} /><span style={{ flex: c('no') / total, background: '#6C6690' }} /><span style={{ flex: waiting / total, background: 'rgba(255,244,230,.15)' }} />
      </div>
      {onGuests && <FamLine inv={inv} host={host} onGo={onGuests} />}
      {!news && !over && real && !(inv.prev && seen) && <p className="nw-start"><Icon n="cal" size={18} /><span>الميعاد أو المكان اتغيّر؟ أو المناسبة اتأجلت؟</span><button type="button" className="xs-link" onClick={onPlan}>عدّلهم وبلّغ ضيوفك</button></p>}
      {onNext && <NextNudge inv={inv} onOpen={onNext} />}

      {live && (
        <div className="panel" style={{ marginTop: 20 }}>
          <h3 style={{ margin: '0 0 4px', fontSize: 18 }}>شارك الدعوة العامة</h3>
          <p className="dim" style={{ margin: '0 0 12px', fontSize: 14 }}>كل لينك بيقولك الفتحة جت منين. للضيوف بالاسم استخدم «الضيوف».</p>
          <div className="chips">{SRC.map(([k, l]) => <button key={k} type="button" className="chip" onClick={async () => { await copyText(inviteUrl(inv, null, k)); show(`اتنسخ لينك ${l}`); }}><Icon n="copy" size={14} />{l}</button>)}</div>
          <div className="chips" style={{ marginTop: 12 }}>
            <a className="btn btn--ghost btn--sm" href={wallUrl(inv)} target="_blank" rel="noopener"><Icon n="photo" size={16} />شاشة الصور للقاعة</a>
            <button type="button" className="btn btn--ghost btn--sm" onClick={() => setPrint(true)}><Icon n="qr" size={16} />كارت QR للترابيزات</button>
            {onPic && <button type="button" className="btn btn--ghost btn--sm" onClick={onPic}><Icon n="photo" size={16} />صورة للستوري والبوست</button>}
            {onCards && <button type="button" className="btn btn--ghost btn--sm" onClick={onCards}><Icon n="print" size={16} />كروت ورق للطباعة</button>}
          </div>
        </div>
      )}

      {(live || inv.demo) && onShop && <ExtrasPanel inv={inv} host={host} title={title(inv)} onOpen={onShop} waitingGuests={waiting} over={over || (hold && news.k === 'off')} />}

      {(src.length > 0 || cities.length > 0) && (
        <div className="db-two">
          {src.length > 0 && <div className="panel"><h3 style={{ margin: '0 0 12px', fontSize: 18 }}>الفتحات جت منين</h3><ul className="db-bars">{src.map(([l, n]) => <li key={l}><span>{l}</span><i style={{ width: (n / srcMax) * 100 + '%' }} /><b>{arNum(n)}</b></li>)}</ul></div>}
          {cities.length > 0 && <div className="panel"><h3 style={{ margin: '0 0 12px', fontSize: 18 }}>ضيوفك فاتحين منين</h3><CityMap cities={cities.slice(0, 12)} /><ul className="db-bars">{cities.slice(0, 6).map((x) => <li key={x.name + x.cc}><span>{x.name}</span><i style={{ width: (x.n / cities[0].n) * 100 + '%' }} /><b>{arNum(x.n)}</b></li>)}</ul></div>}
        </div>
      )}

      <div className="panel" style={{ marginTop: 20 }}>
        <div className="db-feedh"><h3 style={{ margin: 0, fontSize: 18 }}>آخر الردود</h3>{onAnswers && <button type="button" className="btn btn--ghost btn--sm" onClick={onAnswers}><Icon n="ask" size={16} />إجابات ضيوفكم</button>}</div>
        <ul className="db-list">{feed.map((r, i) => <li key={i}><span><b>{r.n}</b><small>{ST[r.s][0]}{r.s === 'yes' && r.c > 1 ? ` · ${arNum(r.c)} أفراد` : ''}{r.note ? ` · «${r.note}»` : ''}</small></span><span className="db-dot" style={{ background: ST[r.s][1] }} /></li>)}{!feed.length && <li className="dim">{live ? 'ابعت لضيوفك، والردود هتظهر هنا لحظة بلحظة.' : 'الردود هتظهر هنا بعد التفعيل.'}</li>}</ul>
      </div>
      <GiftBoard inv={inv} host={host} live={live} show={show} onGifts={onGifts} />
      {inv.sid && !inv.demo && <PhotoUpload inv={inv} host={host} show={show} />}
      {live && !inv.demo && <SongUpload inv={inv} setInv={setInv} show={show} />}
      {print && (
        <Modal label="كارت QR للترابيزات" onClose={() => setPrint(false)} wide>
          <div className="db-print">
            <p className="ig-kicker" style={{ margin: 0 }}>{title(inv)}</p>
            <h3 style={{ margin: '6px 0 14px', fontSize: 26 }}>صوّر وارفع صورك</h3>
            <QrBox text={inviteUrl(inv, null, 'qr') + '#album'} size={240} />
            <p className="dim" style={{ fontSize: 14 }}>امسح الكود بكاميرا موبايلك وشاركنا صورك ورسالة صوتية.</p>
          </div>
          <button type="button" className="btn btn--gold btn--sm" onClick={() => window.print()}><Icon n="card" size={16} />اطبع</button>
        </Modal>
      )}
    </div>
  );
}

function Replies({ inv, setInv, gs, host, live, show, asks }) {
  const list = host ? Object.entries(host.rsvps || {}).map(([k, r]) => ({ ...r, name: r.n || (gs.find((g) => g.id === k) || {}).name || '' })).sort((a, b) => b.at - a.at) : gs.filter((g) => ['yes', 'no', 'maybe'].includes(g.status)).map((g) => ({ name: g.name, s: g.status, c: g.count, note: '', at: 0, a: g.ans }));
  const over = eventOver(inv) || onHold(inv);                       // no form on the guest's page to answer in
  const left = stillToAnswer(asks, gs);
  const [queue, setQueue] = useState(null);
  const [edit, setEdit] = useState(false);
  const { send, msgFor } = waTools(inv, setInv, live, show, asks);
  return (
    <>
      <AnswersBoard inv={inv} gs={gs} host={host} over={over} show={show} left={left} onAsk={(l) => (live ? setQueue(l) : show('الأسئلة بتتبعت أول ما الدعوة تتفعّل.'))}>
        {!over && left.length > 0 && (
          <>
            <button type="button" className="xs-link db-asks__edit" onClick={() => setEdit(!edit)} aria-expanded={edit}>نص الرسالة</button>
            {edit && (
              <div style={{ marginTop: 12 }}>
                <label className="field">رسالة السؤال<textarea className="textarea" rows="6" value={inv.waAsk || defAsk(inv)} onChange={(e) => setInv({ ...inv, waAsk: e.target.value })} /></label>
                <p className="dim" style={{ fontSize: 13, margin: '8px 0 0' }}>{'{questions}'} الأسئلة اللي الضيف لسه مجاوبش عليها، {'{title}'} اسم المناسبة، {'{name}'} اسم الضيف، {'{link}'} لينكه الشخصي، وبيفتح على الأسئلة على طول.</p>
                <p className="dim" style={{ fontSize: 13, margin: '12px 0 6px' }}>كده هتوصل لـ{left[0].name}:</p>
                <pre className="db-eve__pv notr" dir={msgLang(inv) === 'en' ? 'ltr' : 'rtl'}>{msgFor(left[0], 'ask')}</pre>
              </div>
            )}
          </>
        )}
      </AnswersBoard>
      <div className="panel">
        <ul className="db-list">{list.map((r, i) => <li key={i}><span><b>{r.name}</b><small>{ST[r.s][0]}{r.s === 'yes' && r.c > 1 ? ` · ${arNum(r.c)} أفراد` : ''}{r.at ? ' · ' + new Date(r.at).toLocaleString('ar-EG', { dateStyle: 'short', timeStyle: 'short' }) : ''}</small>{r.note && <small style={{ color: 'var(--gold)' }}>«{r.note}»</small>}<AnswerLines asks={asks} ans={r.a} /></span><span className="db-dot" style={{ background: ST[r.s][1] }} /></li>)}{!list.length && <li className="dim">لسه مفيش ردود.</li>}</ul>
      </div>
      {queue && <Queue inv={inv} list={queue} kind="ask" onSent={send} onClose={() => setQueue(null)} />}
    </>
  );
}

function AlbumTab({ inv, live, show }) {
  const [items, setItems] = useState([]);
  const [book, setBook] = useState(false);
  const [frame, setFrame] = useState(false);
  const load = async () => { if (!live) return; try { const r = await api('album', { q: { id: inv.sid, all: 1 } }); setItems(r.items || []); } catch (e) { /* ignore */ } };
  useEffect(() => { load(); const iv = setInterval(load, 20000); return () => clearInterval(iv); }, [inv.sid]);
  const del = async (x) => { if (!confirm('تمسح ده من الألبوم؟')) return; try { await api('mdel', { body: { id: inv.sid, key: inv.key, mid: x.mid } }); setItems(items.filter((y) => y.mid !== x.mid)); } catch (e) { show(errText(e)); } };
  if (!live) return <div className="db-note"><Icon n="photo" size={18} />الألبوم بيشتغل بعد تفعيل الدعوة: الضيوف بيرفعوا صور ورسايل صوتية وتهاني، وكلها بتظهر هنا.</div>;
  const photos = items.filter((x) => x.k === 'p'); const voices = items.filter((x) => x.k === 'v'); const wishes = items.filter((x) => x.k === 'w');
  return (
    <div>
      <KeepPanel inv={inv} items={items} title={title(inv)} show={show} onBook={() => setBook(true)} />
      {book && <Modal label="كتاب التهاني" onClose={() => setBook(false)} size={880}><KeepBook inv={inv} items={items} title={title(inv)} titleEn={titleEn(inv)} show={show} /></Modal>}
      <div className="chips" style={{ marginBottom: 14 }}><a className="btn btn--gold btn--sm" href={wallUrl(inv)} target="_blank" rel="noopener"><Icon n="photo" size={16} />افتح شاشة الصور للقاعة</a></div>
      {/* the guests' photo frame, tried here with the hosts' own names and design */}
      <div className="db-frame"><Icon n="camera" size={22} /><div><b>كادر الصور لضيوفكم</b><p>من «ألبوم الفرح» في الدعوة، ضيوفكم بيصوّروا صورة في كادر فيه أساميكم وتاريخكم بتصميم دعوتكم، وينزّلوها ستوري أو حالة أو يحطّوها في الألبوم على طول.</p></div><button type="button" className="btn btn--ghost btn--sm" onClick={() => setFrame(true)}>جرّب الكادر</button></div>
      {frame && <PhotoFrame inv={inv} lang={EN ? 'en' : 'ar'} picLang={msgLang(inv)} onClose={() => setFrame(false)} upload={async (x) => { await api('media', { body: { id: inv.sid, kind: 'p', ...x } }); load(); }} />}
      <h3 style={{ fontSize: 18 }}>الصور ({arNum(photos.length)})</h3>
      <div className="db-album">{photos.map((p) => <figure key={p.mid}><a href={`/api/t?a=m&mid=${p.mid}`} target="_blank" rel="noopener"><img src={`/api/t?a=m&mid=${p.mid}`} alt={p.by} loading="lazy" /></a><figcaption>{p.by}<button type="button" aria-label="امسح" onClick={() => del(p)}><Icon n="trash" size={14} /></button></figcaption></figure>)}{!photos.length && <p className="dim">لسه محدش رفع صور.</p>}</div>
      <h3 style={{ fontSize: 18 }}>الرسايل الصوتية ({arNum(voices.length)})</h3>
      <ul className="db-list">{voices.map((v) => <li key={v.mid}><span><b>{v.by}</b><audio controls preload="none" src={`/api/t?a=m&mid=${v.mid}`} /></span><button type="button" className="btn btn--ghost btn--sm" aria-label="امسح" onClick={() => del(v)}><Icon n="trash" size={14} /></button></li>)}{!voices.length && <li className="dim">لسه مفيش رسايل صوتية.</li>}</ul>
      <h3 style={{ fontSize: 18 }}>التهاني ({arNum(wishes.length)})</h3>
      <ul className="db-list">{wishes.map((w) => <li key={w.mid}><span><b>{w.by}</b><small>{w.text}</small></span><button type="button" className="btn btn--ghost btn--sm" aria-label="اخفي" onClick={() => del(w)}><Icon n="trash" size={14} /></button></li>)}{!wishes.length && <li className="dim">لسه مفيش تهاني.</li>}</ul>
    </div>
  );
}

/* ---------- seating plan: who sits at which table ---------- */
const SEAT_WORDS = {
  eg: { table: 'ترابيزة', find: 'دوّر على اسمك واعرف ترابيزتك' },
  gulf: { table: 'طاولة', find: 'ابحث عن اسمك لتعرف طاولتك' },
  en: { table: 'Table', find: 'Find your name to see your table' }
};
const tLabel = (t) => arNum(t);

function SeatPrint({ inv, gs, kind, tables }) {
  const lang = msgLang(inv);
  const w = SEAT_WORDS[lang === 'en' ? 'en' : isGulf(inv) ? 'gulf' : 'eg'];
  const num = (t) => (lang === 'en' ? String(t) : arNum(t));
  const head = lang === 'en' ? titleEn(inv) : title(inv);
  const board = seatBoard(gs, lang);
  return createPortal(
    <div className={'db-seatprint db-seatprint--' + kind} translate="no" dir={lang === 'en' ? 'ltr' : 'rtl'} lang={lang} aria-hidden="true">
      {kind === 'board' ? (
        <section className="sp-board">
          <p className="sp-kicker">{head}</p>
          <h1 className="sp-title">{w.find}</h1>
          <ol className="sp-names">{board.map((x) => <li key={x.id}><span>{x.name}</span><i /><b>{num(x.table)}</b></li>)}</ol>
        </section>
      ) : tables.map((t) => {
        const list = gs.filter((g) => String(g.table || '') === t && g.status !== 'no');
        return (
          <section className="sp-card" key={t}>
            <p className="sp-kicker">{head}</p>
            <p className="sp-tword">{w.table}</p>
            <b className="sp-num">{num(t)}</b>
            <ul className="sp-list">{list.map((g) => <li key={g.id}>{g.name}{seatsOf(g) > 1 ? ` (${num(seatsOf(g))})` : ''}</li>)}</ul>
          </section>
        );
      })}
    </div>,
    document.body
  );
}

function Seating({ inv, setInv, gs: all, show }) {
  const [pv, setPv] = useState(inv.split ? 1 : 0);
  const gs = inv.split && pv ? all.filter((g) => !g.party || g.party === pv) : all;
  const cfg = seatCfg(inv);
  const tables = tableList(gs, cfg);
  const [sel, setSel] = useState(() => new Set());
  const [undo, setUndo] = useState(null);
  const [autoOpen, setAutoOpen] = useState(false);
  const [onlyYes, setOnlyYes] = useState(() => all.some((g) => g.status === 'yes'));
  const [printOpen, setPrintOpen] = useState(false);
  const [kind, setKind] = useState('board');
  const loose = gs.filter((g) => !g.table && g.status !== 'no');
  const seated = gs.filter((g) => g.table && g.status !== 'no');
  const people = seated.reduce((n, g) => n + seatsOf(g), 0);
  const empty = tables.reduce((n, t) => n + Math.max(0, capOf(cfg, t) - usage(gs, t).seats), 0);
  const groups = [...new Set(loose.map((g) => (g.group || '').trim()).filter(Boolean))].map((k) => [k, loose.filter((g) => (g.group || '').trim() === k)]);
  const picked = gs.filter((g) => sel.has(g.id));
  const pickedSeats = picked.reduce((n, g) => n + seatsOf(g), 0);
  const toggle = (id) => setSel((s) => { const n = new Set(s); if (n.has(id)) n.delete(id); else n.add(id); return n; });
  const pickAll = (list) => setSel((s) => { const n = new Set(s); const on = list.every((g) => n.has(g.id)); list.forEach((g) => (on ? n.delete(g.id) : n.add(g.id))); return n; });
  const snap = () => ({ tables: Object.fromEntries(inv.guests.map((g) => [g.id, g.table || ''])), seating: inv.seating });
  const apply = (map, seating) => {
    const next = { ...inv, guests: inv.guests.map((g) => (g.id in map ? { ...g, table: map[g.id] } : g)) };
    if (seating) next.seating = { ...cfg, ...seating, at: Date.now() };
    setInv(next);
  };
  const saveCfg = (p) => setInv({ ...inv, seating: { ...cfg, ...p, at: Date.now() } });
  const moveTo = (t) => {
    if (!picked.length) return;
    const label = t === '__new' ? nextLabel(tableList(all, cfg)) : t;
    apply(Object.fromEntries(picked.map((g) => [g.id, label])), t === '__new' ? { extra: [...cfg.extra, label] } : null);
    setSel(new Set());
    show(label ? 'تمام، اتنقلوا.' : 'اتشالوا من الترابيزة.');
  };
  const setCap = (t, n) => saveCfg({ cap: { ...cfg.cap, [t]: Math.min(60, Math.max(1, n)) } });
  const addTable = () => { const l = nextLabel(tableList(all, cfg)); saveCfg({ extra: [...cfg.extra, l] }); show('اتضافت ترابيزة جديدة'); };
  const rename = (t) => {
    const v = (window.prompt('اسم أو رقم الترابيزة', t) || '').trim().slice(0, 12);
    if (!v || v === t) return;
    if (tableList(all, cfg).includes(v) && !window.confirm('فيه ترابيزة بالاسم ده. تدمجهم؟')) return;
    const cap = { ...cfg.cap };
    if (cap[t]) { cap[v] = cap[t]; delete cap[t]; }
    apply(Object.fromEntries(inv.guests.filter((g) => String(g.table || '') === t).map((g) => [g.id, v])), { cap, extra: cfg.extra.map((x) => (x === t ? v : x)) });
  };
  const drop = (t) => {
    const n = all.filter((g) => String(g.table || '') === t).length;
    if (n && !window.confirm('الضيوف اللي عليها هيرجعوا لـ«من غير ترابيزة». تشيلها؟')) return;
    const cap = { ...cfg.cap };
    delete cap[t];
    apply(Object.fromEntries(inv.guests.filter((g) => String(g.table || '') === t).map((g) => [g.id, ''])), { cap, extra: cfg.extra.filter((x) => x !== t) });
  };
  const runAuto = () => {
    const { out, added } = autoSeat(gs, cfg, onlyYes);
    const n = Object.keys(out).length;
    setAutoOpen(false);
    if (!n) { show(onlyYes ? 'مفيش حد أكّد ومالوش ترابيزة.' : 'كل الضيوف ليهم ترابيزات.'); return; }
    setUndo(snap());
    apply(out, { extra: [...cfg.extra, ...added] });
    setSel(new Set());
    show(`اتوزّع ${arNum(n)} ضيف على ${arNum(new Set(Object.values(out)).size)} ترابيزة`);
  };
  const back = () => {
    if (!undo) return;
    setInv({ ...inv, guests: inv.guests.map((g) => (g.id in undo.tables ? { ...g, table: undo.tables[g.id] } : g)), seating: { ...seatCfg({ seating: undo.seating }), at: Date.now() } });
    setUndo(null);
    show('رجع زي ما كان');
  };
  const freeOf = (t) => capOf(cfg, t) - usage(gs, t).seats;
  const row = (g) => (
    <li key={g.id}>
      <button type="button" className="db-seatg" aria-pressed={sel.has(g.id)} onClick={() => toggle(g.id)}>
        <span className="db-seatg__box" aria-hidden="true">{sel.has(g.id) && <Icon n="check" size={14} sw={3} />}</span>
        <span className="db-dot" style={{ background: ST[g.status][1] }} />
        <b className="notr">{g.name}</b>
        {seatsOf(g) > 1 && <small className="db-seatg__n">{'×' + arNum(seatsOf(g))}</small>}
        {g.status === 'no' && <small className="dim">مش جاي</small>}
      </button>
    </li>
  );
  if (!all.length) return <div className="db-note"><Icon n="users" size={18} />ضيف ضيوفك الأول من «الضيوف»، وبعدها وزّعهم على الترابيزات هنا.</div>;
  return (
    <div className="db-seat">
      <div className="panel">
        <h3 style={{ margin: '0 0 4px', fontSize: 20 }}>رتّب الترابيزات</h3>
        <p className="dim" style={{ margin: '0 0 14px', fontSize: 14 }}>اختار ضيوف وحطهم على ترابيزة، أو خلّينا نوزّعهم ونخلّي كل مجموعة مع بعض. كل ضيف بيشوف رقم ترابيزته جوه دعوته وعلى كود دخوله.</p>
        {inv.split && <div className="chips" style={{ marginBottom: 12 }}>{[[1, inv.split.l1 || 'الأولى'], [2, inv.split.l2 || 'التانية']].map(([k, l]) => <button key={k} type="button" className="chip" aria-pressed={pv === k} onClick={() => { setPv(k); setSel(new Set()); }}>{l}</button>)}</div>}
        <div className="db-stats">
          <Stat n={tables.length} l="ترابيزات" c="var(--gold)" /><Stat n={people} l="قاعدين (أفراد)" c="#5BE3A0" /><Stat n={loose.length} l="من غير ترابيزة" c="#7FB2FF" /><Stat n={empty} l="كرسي فاضي" />
        </div>
        <div className="db-seat__ctl">
          <span className="db-num"><span className="dim db-cnt__l">كراسي كل ترابيزة</span><button type="button" aria-label="كراسي أقل" onClick={() => saveCfg({ per: Math.max(1, cfg.per - 1) })}>−</button><b>{arNum(cfg.per)}</b><button type="button" aria-label="كراسي أكتر" onClick={() => saveCfg({ per: Math.min(MAX_PER, cfg.per + 1) })}>+</button></span>
          <div className="chips">
            <button type="button" className="btn btn--gold btn--sm" onClick={() => setAutoOpen(true)}><Icon n="spark" size={16} />وزّعهم أوتوماتيك</button>
            <button type="button" className="btn btn--ghost btn--sm" onClick={addTable}><Icon n="plus" size={16} />ترابيزة جديدة</button>
            <button type="button" className="btn btn--ghost btn--sm" disabled={!seated.length} onClick={() => setPrintOpen(true)}><Icon n="card" size={16} />اطبع لوحة الترابيزات</button>
            {undo && <button type="button" className="btn btn--ghost btn--sm" onClick={back}><Icon n="repeat" size={16} />رجّع زي ما كان</button>}
          </div>
        </div>
      </div>

      <div className="panel db-loose">
        <h3 style={{ margin: '0 0 10px', fontSize: 18 }}>من غير ترابيزة ({arNum(loose.length)})</h3>
        {groups.length > 0 && <div className="chips" style={{ marginBottom: 10 }}>{groups.map(([k, list]) => <button key={k} type="button" className="chip" aria-pressed={list.every((g) => sel.has(g.id))} onClick={() => pickAll(list)}>{`اختار ${k} (${arNum(list.length)})`}</button>)}</div>}
        <ul className="db-seatlist">{loose.map(row)}</ul>
        {!loose.length && <p className="dim" style={{ margin: 0 }}>كل الضيوف ليهم ترابيزات 🤍</p>}
      </div>

      <div className="db-tables">
        {tables.map((t) => {
          const list = gs.filter((g) => String(g.table || '') === t);
          const u = usage(gs, t);
          const cap = capOf(cfg, t);
          const over = u.seats - cap;
          return (
            <article key={t} className={'db-tcard' + (over > 0 ? ' is-over' : '')}>
              <header>
                <h4>{`ترابيزة ${tLabel(t)}`}</h4>
                <span className="db-tcap">{`${arNum(u.seats)} من ${arNum(cap)} كرسي`}</span>
              </header>
              <div className="db-tbar" aria-hidden="true"><i style={{ width: Math.min(100, (u.yes / cap) * 100) + '%' }} /><i className="db-tbar__w" style={{ width: Math.max(0, Math.min(100, (u.seats / cap) * 100) - Math.min(100, (u.yes / cap) * 100)) + '%' }} /></div>
              {over > 0 && <p className="db-tover">{`زيادة ${arNum(over)} كرسي`}</p>}
              <ul className="db-seatlist">{list.map(row)}</ul>
              {!list.length && <p className="dim db-tempty">فاضية</p>}
              <footer>
                <span className="db-num"><span className="dim db-cnt__l">كراسي</span><button type="button" aria-label="كراسي أقل" onClick={() => setCap(t, cap - 1)}>−</button>{arNum(cap)}<button type="button" aria-label="كراسي أكتر" onClick={() => setCap(t, cap + 1)}>+</button></span>
                <span className="db-tacts">
                  <button type="button" aria-label="غيّر اسم الترابيزة" title="غيّر الاسم" onClick={() => rename(t)}><Icon n="edit" size={16} /></button>
                  <button type="button" aria-label="شيل الترابيزة" title="شيل الترابيزة" onClick={() => drop(t)}><Icon n="trash" size={16} /></button>
                </span>
              </footer>
            </article>
          );
        })}
      </div>

      {picked.length > 0 && (
        <div className="db-seatbar" role="region" aria-label="الضيوف اللي اخترتهم">
          <b>{`اخترت ${arNum(picked.length)} ضيف (${arNum(pickedSeats)} كرسي)`}</b>
          <select className="input" value="" aria-label="حطهم على ترابيزة" onChange={(e) => e.target.value && moveTo(e.target.value)}>
            <option value="">حطهم على ترابيزة…</option>
            {tables.map((t) => <option key={t} value={t}>{`ترابيزة ${tLabel(t)} (فاضي ${arNum(Math.max(0, freeOf(t)))})`}</option>)}
            <option value="__new">ترابيزة جديدة</option>
          </select>
          {picked.some((g) => g.table) && <button type="button" className="btn btn--ghost btn--sm" onClick={() => moveTo('')}>شيلهم من الترابيزة</button>}
          <button type="button" className="btn btn--ghost btn--sm" onClick={() => setSel(new Set())}>إلغاء</button>
        </div>
      )}

      {autoOpen && (
        <Modal label="وزّعهم أوتوماتيك" onClose={() => setAutoOpen(false)}>
          <h3 style={{ margin: '0 0 6px', fontSize: 22 }}>وزّعهم أوتوماتيك</h3>
          <p className="dim" style={{ margin: '0 0 14px', fontSize: 14 }}>هنحط اللي مالهمش ترابيزة على الترابيزات اللي فيها مكان، وكل مجموعة مع بعض قد ما نقدر. اللي قاعدين خلاص مش هيتحركوا، وتقدر ترجّع كل حاجة بزرار واحد.</p>
          <div className="chips" style={{ marginBottom: 16 }}>
            <button type="button" className="chip" aria-pressed={onlyYes} onClick={() => setOnlyYes(true)}>اللي أكدوا بس</button>
            <button type="button" className="chip" aria-pressed={!onlyYes} onClick={() => setOnlyYes(false)}>كل اللي ماعتذروش</button>
          </div>
          <button type="button" className="btn btn--gold btn--sm" onClick={runAuto}><Icon n="spark" size={16} />وزّع</button>
        </Modal>
      )}

      {printOpen && (
        <Modal label="اطبع لوحة الترابيزات" onClose={() => setPrintOpen(false)}>
          <h3 style={{ margin: '0 0 6px', fontSize: 22 }}>اطبع لوحة الترابيزات</h3>
          <p className="dim" style={{ margin: '0 0 14px', fontSize: 14 }}>بتتطبع بلغة دعوتك على ورق A4، أو احفظها PDF وابعتها للقاعة.</p>
          <ul className="db-pick" style={{ marginBottom: 16 }}>
            <li><button type="button" aria-pressed={kind === 'board'} onClick={() => setKind('board')}><b>لوحة «دوّر على اسمك»</b><small>أسامي الضيوف بالترتيب وجنب كل اسم رقم ترابيزته، تتعلّق على باب القاعة.</small></button></li>
            <li><button type="button" aria-pressed={kind === 'cards'} onClick={() => setKind('cards')}><b>كروت الترابيزات</b><small>كارت لكل ترابيزة برقمها والأسامي اللي عليها، كارتين في الورقة.</small></button></li>
          </ul>
          <button type="button" className="btn btn--gold btn--sm" onClick={() => window.print()}><Icon n="card" size={16} />اطبع أو احفظ PDF</button>
        </Modal>
      )}
      {printOpen && <SeatPrint inv={inv} gs={gs} kind={kind} tables={tables.filter((t) => gs.some((g) => String(g.table || '') === t && g.status !== 'no'))} />}
    </div>
  );
}

function Report({ inv, setInv, gs, host, live, show }) {
  const yes = gs.filter((g) => g.status === 'yes');
  const came = gs.filter((g) => g.checkedIn);
  const noShow = yes.filter((g) => !g.checkedIn);
  const n = (arr) => arr.reduce((t, g) => t + Math.max(1, g.count || 1), 0);
  const opens = host ? host.opens || {} : {};
  const opened = gs.filter((g) => g.opens || ['opened', 'yes', 'no', 'maybe'].includes(g.status)).length;
  const after = eventOver(inv);
  return (
    <div className="db-report">
      <div className="db-note"><Icon n="card" size={18} />{after ? 'الفرح خلص، وده التقرير الكامل.' : 'التقرير بيتحدّث لوحده لحد يوم الفرح وبعده.'} <button type="button" className="btn btn--ghost btn--sm" onClick={() => window.print()} style={{ marginInlineStart: 'auto' }}>اطبع أو احفظ PDF</button></div>
      <h2 style={{ margin: '10px 0 4px' }}>تقرير {title(inv)}</h2>
      <p className="dim" style={{ marginTop: 0 }}>{fmtDate(inv.date, LANG)} · {fmtTime(inv.time, LANG)}{inv.venue ? ' · ' + inv.venue : ''}</p>
      <div className="db-stats">
        <Stat n={gs.length} l="معزوم" /><Stat n={opened} l="فتحوا الدعوة" c="#B79CFF" /><Stat n={n(yes)} l="أكدوا (أفراد)" c="var(--gold)" /><Stat n={n(came)} l="حضروا فعلًا" c="#5BE3A0" /><Stat n={(yes.length ? Math.round((came.length / yes.length) * 100) : 0) + '%'} l="نسبة الحضور من المؤكدين" /><Stat n={opens.all || 0} l="مرات فتح الدعوة" />
      </div>
      {after && <div className="db-noprint" style={{ marginTop: 18 }}><Thanks inv={inv} setInv={setInv} gs={gs} live={live} show={show} /></div>}
      <div className="db-two">
        <div className="panel"><h3 style={{ marginTop: 0, fontSize: 18 }}>حضروا ({arNum(came.length)})</h3><ul className="db-list">{came.map((g) => <li key={g.id}><span><b>{g.name}</b><small>{g.count > 1 ? arNum(g.count) + ' أفراد' : 'فرد'}{g.table ? ' · ترابيزة ' + arNum(g.table) : ''}</small></span></li>)}{!came.length && <li className="dim">لسه محدش اتسجّل وصوله.</li>}</ul></div>
        <div className="panel"><h3 style={{ marginTop: 0, fontSize: 18 }}>أكدوا ومجوش ({arNum(noShow.length)})</h3><ul className="db-list">{noShow.map((g) => <li key={g.id}><span><b>{g.name}</b><small>{g.phone || ''}</small></span></li>)}{!noShow.length && <li className="dim">ولا حد.</li>}</ul></div>
      </div>
      <AnswersReport inv={inv} gs={gs} host={host} />
      <GiftBoard inv={inv} host={host} live={live} show={show} print />
    </div>
  );
}

const TABS = ['ov', 'gs', 'tb', 'rp', 'al', 'door', 'rep'];
const PLAN_KEYS = ['date', 'time', 'venue', 'address', 'map', 'split'];
const HOLD = { wait: 'متأجلة', off: 'ملغية' };
const holdOf = (x) => (onHold(x) ? HOLD[x.news.k] : '');

// the management link pasted by hand: for an app opened from the home screen, where there's no address bar
function PasteLink({ show }) {
  const [v, setV] = useState('');
  const [busy, setBusy] = useState(false);
  const go = async (e) => {
    e.preventDefault();
    const m = v.match(/k=([a-z0-9]{4,16})\.([A-Za-z0-9]{10,60})/);
    if (!m) { show('اللينك ده مش كامل. انسخ «لينك الإدارة» تاني من الجهاز اللي عليه الدعوة.'); return; }
    setBusy(true);
    try { const x = await importHost(m[1], m[2]); location.href = '/dashboard?id=' + x.id; } catch (x) { show(x.status === 403 || x.status === 404 ? 'اللينك ده مش شغال. انسخ «لينك الإدارة» تاني.' : errText(x)); setBusy(false); }
  };
  return (
    <form className="db-paste" onSubmit={go}>
      <label className="field">معاك «لينك الإدارة»؟ الصقه هنا<input className="input" dir="ltr" value={v} placeholder="https://…/dashboard#k=…" onChange={(e) => setV(e.target.value)} /></label>
      <button type="submit" className="btn btn--ghost btn--sm" disabled={busy || !v.trim()}>{busy ? 'بنفتحها…' : 'افتح الدعوة'}</button>
    </form>
  );
}

function App() {
  const [list, setList] = useState([]);
  const [loaded, setLoaded] = useState(false);
  const [sel, setSel] = useState(null);
  const [tab, setTab] = useState(() => { const t0 = new URLSearchParams(location.search).get('tab'); return TABS.includes(t0) ? t0 : 'ov'; });
  const [host, setHost] = useState(null);
  const [toast, show] = useToast();
  const pushT = useRef();
  useEffect(() => {
    const all = listInvites();
    setList(all);
    setLoaded(true);
    const q = new URLSearchParams(location.search).get('id');
    if (all.length) setSel((all.find((x) => x.id === q || x.sid === q) || all[0]).id);
  }, []);
  const inv = list.find((x) => x.id === sel);
  const [pic, setPic] = useState(false);
  const [cards, setCards] = useState(false);
  const [shop, setShop] = useState(null);
  // «مناسبة تانية»: the occasion the new draft starts on
  const [next, setNext] = useState(null);
  const invRef = useRef(inv);
  invRef.current = inv;
  const alerts = useHostAlerts(inv);
  const [alOpen, setAlOpen] = useState(false);
  // a change of plans: what the server kept goes on the invitation here too
  const [planOpen, setPlanOpen] = useState(false);
  const planDone = (r) => {
    const cur = invRef.current;
    const x = { ...cur, news: r.news || null, prev: r.prev || null };
    for (const k of PLAN_KEYS) if (r.data && r.data[k] !== undefined) x[k] = r.data[k];
    setInv(x);
    setHost((h) => (h ? { ...h, news: x.news, prev: x.prev, data: { ...h.data, ...r.data } } : h));
  };
  const plan = async (k) => {
    const cur = invRef.current;
    if (cur.demo) { planDone({ news: null, prev: null }); return; }
    try { planDone(await api('news', { body: { id: cur.sid, key: cur.key, k } })); if (k === 'clear') show('الدعوة رجعت من غير إعلان.'); } catch (e) { show(errText(e)); }
  };
  // «بلّغ ضيوفي» on the create page lands on the news panel, a gift alert on the gift list
  const goTo = (id, ms) => setTimeout(() => { const el = document.getElementById(id); if (el) el.scrollIntoView({ behavior: 'smooth', block: 'start' }); }, ms);
  useEffect(() => {
    const at = { '#news': 'news', '#gifts': 'gifts' }[location.hash];
    if (!loaded || !at) return undefined;
    const tm = goTo(at, 900);
    const clean = setTimeout(() => history.replaceState(null, '', location.pathname + location.search), 950);
    return () => { clearTimeout(tm); clearTimeout(clean); };
  }, [loaded]);
  // a home-screen icon added on an iPhone opens on this invitation (the installed app has its own empty storage)
  useEffect(() => {
    if (!inv || inv.demo || !inv.sid || !inv.key || !onIOS()) return;
    const l = document.querySelector('link[rel=manifest]');
    const m = document.querySelector('meta[name=apple-mobile-web-app-title]');
    if (l) l.setAttribute('href', `/api/t?a=hman&id=${inv.sid}&key=${inv.key}`);
    if (m) m.setAttribute('content', 'دعواتي');
  }, [inv && inv.sid, inv && inv.key]);
  const refresh = async () => {
    const cur = invRef.current;
    if (!cur || !cur.sid || !cur.key) return;
    try {
      const h = await pullHost(cur);
      setHost(h);
      setList((l) => l.map((x) => {
        if (x.id !== cur.id) return x;
        let next = x;
        if (h.status !== x.status || (h.note || '') !== (x.note || '')) next = { ...next, status: h.status, note: h.note };
        if ((!x.guests || !x.guests.length) && h.guests && h.guests.length) next = { ...next, guests: h.guests };
        // seating settings changed on another device (the management link) win when they're newer
        if (h.seating && (h.seating.at || 0) > ((x.seating && x.seating.at) || 0)) next = { ...next, seating: h.seating };
        // a change of plans set from another device, with the date and place that go with it
        if (JSON.stringify(h.news || null) !== JSON.stringify(x.news || null) || JSON.stringify(h.prev || null) !== JSON.stringify(x.prev || null)) {
          next = { ...next, news: h.news || null, prev: h.prev || null };
          for (const k of PLAN_KEYS) if (h.data && h.data[k] !== undefined) next[k] = h.data[k];
        }
        if (next !== x) saveInvite(next);
        return next;
      }));
    } catch (e) { /* offline: keep what we have */ }
  };
  useEffect(() => { setHost(null); refresh(); const iv = setInterval(() => { if (!document.hidden) refresh(); }, 20000); return () => clearInterval(iv); }, [sel, inv && inv.sid]);
  // a tapped alert brings the open page to that invitation and section, with fresh replies
  useEffect(() => {
    if (!('serviceWorker' in navigator)) return undefined;
    const onMsg = (e) => {
      const u = e.data && e.data.go;
      if (!u) return;
      const q = new URL(u, location.origin).searchParams;
      const x = listInvites().find((i) => i.sid && i.sid === q.get('id'));
      if (x) setSel(x.id);
      setTab(TABS.includes(q.get('tab')) ? q.get('tab') : 'ov');
      setAlOpen(false);
      setTimeout(refresh, 60);
      const h = new URL(u, location.origin).hash.slice(1);
      if (h === 'gifts') goTo('gifts', 700);
    };
    navigator.serviceWorker.addEventListener('message', onMsg);
    return () => navigator.serviceWorker.removeEventListener('message', onMsg);
  }, []);
  const setInv = (next) => {
    setList((l) => l.map((x) => (x.id === next.id ? next : x)));
    if (next.demo) return;
    saveInvite(next);
    if (next.sid && next.key) { clearTimeout(pushT.current); pushT.current = setTimeout(() => pushGuests(next).catch(() => show('مقدرناش نحفظ على السيرفر. هنحاول تاني.')), 1200); }
  };
  if (!inv && loaded && !list.length) {
    return (
      <Page>
        <div className="wrap section db-empty">
          <h1 className="h2">لسه معملتش دعوة<br />من الجهاز ده.</h1>
          <p className="lead">دعواتك بتتحفظ على الجهاز اللي عملتها منه. لو عملتها من جهاز تاني، افتح «لينك الإدارة» اللي نسخته من هناك، وهتلاقيها هنا.</p>
          <div className="hm-ctas"><a className="btn btn--gold" href="/create">ابدأ دعوتك</a><a className="btn btn--ghost" href="/#designs">شوف التصاميم</a></div>
          <PasteLink show={show} />
          <ul className="db-empty__list">
            <li><Icon n="users" size={20} />ضيوفك كلهم في قايمة واحدة، وكل واحد بلينكه</li>
            <li><Icon n="check" size={20} />الردود بتوصلك لايف بعدد الأفراد</li>
            <li><Icon n="qr" size={20} />وضع الباب يوم المناسبة، وتقرير الحضور بعدها</li>
          </ul>
        </div>
        {toast}
      </Page>
    );
  }
  if (!inv) return <Page><div className="wrap section"><p className="dim">بنحمّل…</p></div></Page>;
  const live = inv.status === 'live' && !!inv.sid;
  const gs = derive(inv, inv.demo ? null : host);
  const asks = asksFor(inv, inv.demo ? null : host);
  const ads = addonState(inv, inv.demo ? null : host);
  const vstate = ads.owned.includes('video') ? 'own' : ads.waiting.includes('video') ? 'wait' : '';
  const hold = holdOf(inv);
  const status = hold || (inv.demo ? 'مثال تجريبي' : { draft: 'مسودة', pending: 'بنراجع التحويل', live: 'شغالة', rejected: 'محتاجة مراجعة' }[inv.status] || 'مسودة');
  return (
    <Page>
      <div className="wrap db">
        <aside className="db-side" aria-label="دعواتي">
          <div className="db-side__head"><h1 style={{ margin: 0, fontSize: 22 }}>دعواتي</h1><a className="btn btn--gold btn--sm" href="/create"><Icon n="plus" size={16} />دعوة جديدة</a></div>
          <ul className="db-invs">
            {list.map((x) => (
              <li key={x.id}><button type="button" aria-current={x.id === sel} onClick={() => setSel(x.id)}>
                <span className="db-thumb"><Invitation design={x.design} occ={x.occ} n1={x.n1} n2={x.n2} date="" time="" small still /></span>
                <span><b>{title(x)}</b><small>{holdOf(x) || (x.demo ? 'مثال تجريبي' : { draft: 'مسودة', pending: 'بنراجع التحويل', live: 'شغالة', rejected: 'محتاجة مراجعة' }[x.status] || 'مسودة')}{holdOf(x) ? '' : <> · {fmtDate(x.date, LANG)}</>}</small></span>
              </button></li>
            ))}
          </ul>
          <p className="dim" style={{ fontSize: 12, marginTop: 14 }}>دعواتك محفوظة على الجهاز ده. عشان تفتحها من جهاز تاني استخدم «لينك الإدارة».</p>
        </aside>
        <section className="db-main">
          {inv.demo && <div className="db-demo"><Icon n="spark" size={18} />دي دعوة تجريبية عشان تشوف لوحة التحكم. <a href="/create">اعمل دعوتك الحقيقية</a></div>}
          {!inv.demo && inv.status === 'draft' && <div className="db-note"><Icon n="edit" size={18} />الدعوة لسه مسودة. <a href={'/create?id=' + inv.id + '&step=4'}>كمّل وادفع عشان تتفعّل</a></div>}
          {!inv.demo && inv.status === 'pending' && <div className="db-note"><Icon n="clock" size={18} />استلمنا تحويلك وبنراجعه. أول ما نتأكد الدعوة هتشتغل، والصفحة دي هتتحدّث لوحدها.</div>}
          {!inv.demo && inv.status === 'rejected' && <div className="db-note db-note--bad"><Icon n="bell" size={18} />{inv.note || 'التحويل محتاج مراجعة.'} <a href={'/create?id=' + inv.id + '&step=4'}>ابعت صورة تانية</a></div>}
          {!inv.demo && inv.sid && (inv.status === 'pending' || live) && !eventOver(inv) && <AlertsNudge key={inv.id} inv={inv} al={alerts} show={show} onMore={() => setAlOpen(true)} />}
          <div className="db-head">
            <div><h2 style={{ margin: 0, fontSize: 28 }}>{title(inv)}</h2><p className="dim" style={{ margin: '4px 0 0' }}><span className={'db-status db-status--' + (hold ? 'rejected' : inv.demo ? 'live' : inv.status)}>{status}</span> {hold ? '' : fmtDate(inv.date, LANG)}{inv.venue ? (hold ? '' : ' · ') + inv.venue : ''}</p></div>
            <div className="chips">
              {live && <button type="button" className="btn btn--ghost btn--sm" onClick={async () => { await copyText(inviteUrl(inv)); show('اتنسخ لينك الدعوة'); }}><Icon n="link" size={16} />لينك الدعوة</button>}
              {live && !hold && <a className="btn btn--ghost btn--sm" href={'https://wa.me/?text=' + encodeURIComponent((inv.lang === 'en' ? 'Save the date! ' : 'احفظوا الميعاد! ') + inviteUrl(inv) + '?std=1')} target="_blank" rel="noopener"><Icon n="cal" size={16} />ابعت «احفظ الميعاد»</a>}
              {(live || inv.demo) && !hold && <button type="button" className="btn btn--ghost btn--sm" onClick={() => setPic(true)}><Icon n="photo" size={16} />صورة للستوري</button>}
              {(live || inv.demo) && !hold && <button type="button" className="btn btn--ghost btn--sm" onClick={() => setCards(true)}><Icon n="print" size={16} />كروت ورق</button>}
              <a className="btn btn--ghost btn--sm" href={live ? inviteUrl(inv, null, 'link') + '&p=1' : '/i?demo=' + inv.design + '&occ=' + inv.occ} target="_blank" rel="noopener"><Icon n="eye" size={16} />افتحها</a>
              {!inv.demo && <a className="btn btn--ghost btn--sm" href={'/create?id=' + inv.id}><Icon n="edit" size={16} />عدّل</a>}
              {!inv.demo && <button type="button" className="btn btn--ghost btn--sm" onClick={() => setNext(NEXT[inv.occ] || inv.occ)}><Icon n="plus" size={16} />مناسبة تانية</button>}
              {!inv.demo && inv.sid && <button type="button" className={'btn btn--ghost btn--sm ha-btn' + (alerts.s === 'on' ? ' is-on' : '')} onClick={() => setAlOpen(true)}><Icon n="bell" size={16} />التنبيهات{alerts.s === 'on' && <i className="ha-dot" role="img" aria-label="شغالة" />}</button>}
              {live && <button type="button" className="btn btn--ghost btn--sm" onClick={async () => { await copyText(`${location.origin}/dashboard#k=${inv.sid}.${inv.key}`); show('اتنسخ لينك الإدارة. افتحه على أي جهاز تاني.'); }}><Icon n="lock" size={16} />لينك الإدارة</button>}
              {!inv.demo && <button type="button" className="btn btn--ghost btn--sm" aria-label="امسح الدعوة من الجهاز" onClick={async () => { if (confirm('تمسح الدعوة دي من الجهاز ده؟')) { if (alerts.s === 'on') await alerts.disable().catch(() => {}); deleteInvite(inv.id); location.href = '/dashboard'; } }}><Icon n="trash" size={16} /></button>}
            </div>
          </div>
          <div className="chips db-tabs" role="tablist">
            {[['ov', 'نظرة عامة'], ['gs', `الضيوف (${arNum(inv.guests.length)})`], ['tb', 'الترابيزات'], ['rp', 'الردود'], ['al', 'الألبوم'], ['door', 'وضع الباب'], ['rep', 'التقرير']].map(([k, l]) => <button key={k} type="button" role="tab" aria-selected={tab === k} className="chip" aria-pressed={tab === k} onClick={() => setTab(k)}>{l}</button>)}
          </div>
          {tab === 'ov' && <Overview inv={inv} setInv={setInv} gs={gs} host={inv.demo ? null : host} live={live} show={show} onPic={hold ? null : () => setPic(true)} onCards={hold ? null : () => setCards(true)} onPlan={() => setPlanOpen(true)} plan={plan} onShop={(ids) => setShop(ids)} onAnswers={asks.length ? () => setTab('rp') : null} onAlbum={() => setTab('al')} onGifts={(g) => setHost((h) => (h ? { ...h, gifts: g } : h))} onNext={inv.demo ? null : (o) => setNext(o)} onGuests={inv.demo ? null : () => setTab('gs')} />}
          {tab === 'gs' && <Guests inv={inv} setInv={setInv} gs={gs} live={live || inv.demo} show={show} asks={asks} onCards={(live || inv.demo) && !hold ? () => setCards(true) : null} host={inv.demo ? null : host} onFam={inv.demo ? null : (f) => setHost((h) => (h ? { ...h, fam: f } : h))} />}
          {tab === 'tb' && <Seating key={inv.id} inv={inv} setInv={setInv} gs={gs} show={show} />}
          {tab === 'rp' && <Replies key={inv.id} inv={inv} setInv={setInv} gs={gs} host={inv.demo ? null : host} live={live || !!inv.demo} show={show} asks={asks} />}
          {tab === 'al' && <AlbumTab inv={inv} live={live} show={show} />}
          {tab === 'door' && <Door inv={inv} gs={gs} host={host} refresh={refresh} live={live} show={show} />}
          {tab === 'rep' && <Report inv={inv} setInv={setInv} gs={gs} host={host} live={live || !!inv.demo} show={show} />}
        </section>
      </div>
      {planOpen && <Modal label="تغيير في المناسبة" onClose={() => setPlanOpen(false)} size={560}><NewsForm inv={inv} show={show} onDone={(r) => { planDone(r); setPlanOpen(false); setTab('ov'); show('اتحفظ. ابعت الخبر لضيوفك من هنا.'); setTimeout(() => { const el = document.getElementById('news'); if (el) el.scrollIntoView({ behavior: 'smooth', block: 'start' }); }, 120); }} /></Modal>}
      {alOpen && <Modal label="التنبيهات" onClose={() => setAlOpen(false)} size={460}><AlertsBox inv={inv} al={alerts} show={show} /></Modal>}
      {cards && <Modal label="كروت ورق للطباعة" onClose={() => setCards(false)} size={880}><PrintCards inv={inv} gs={gs} show={show} /></Modal>}
      {pic && <Modal label="صورة للستوري" onClose={() => setPic(false)} size={880}><StoryKit inv={inv} title={title(inv)} show={show} video={vstate} onVideo={live ? () => { setPic(false); setShop(['video']); } : null} /></Modal>}
      {next && <Modal label="دعوة لمناسبة تانية" onClose={() => setNext(null)} size={600}><NextForm key={inv.id + next} inv={inv} occ0={next} onMake={(x) => { saveInvite(x); location.href = '/create?id=' + x.id + '&step=1'; }} /></Modal>}
      {shop && <Modal label="زوّد دعوتك" onClose={() => setShop(null)} size={640}><ExtrasShop key={shop.join()} inv={inv} host={inv.demo ? null : host} title={title(inv)} pre={shop} show={show} onDone={(r) => { setHost((h) => (h ? { ...h, extras: r.extras } : h)); refresh(); }} /></Modal>}
      {toast}
    </Page>
  );
}

// bring an invitation onto this device with its id and host key
async function importHost(sid, key) {
  const h = await api('host', { q: { id: sid, key } });
  const exists = listInvites().find((x) => x.sid === sid);
  // the server keeps no «ألوان الحفلة» once they're all removed, so colours left on this device from before go too
  return saveInvite({ ...(exists || { id: newId(), createdAt: Date.now(), addons: [] }), ...h.data, colors: (h.data && h.data.colors) || null, sid, key, status: h.status, note: h.note, guests: h.guests || (exists && exists.guests) || [], ...(h.seating ? { seating: h.seating } : null), news: h.news || null, prev: h.prev || null });
}

// "management link" from another device: /dashboard#k=<sid>.<key>
(async function importLink() {
  const m = location.hash.match(/^#k=([a-z0-9]+)\.([A-Za-z0-9]+)/);
  if (!m) return;
  try {
    const local = await importHost(m[1], m[2]);
    history.replaceState(null, '', '/dashboard?id=' + local.id);
  } catch (e) { /* bad link */ }
  render();
})();

function render() { Promise.race([loadDesigns(), new Promise((r) => setTimeout(r, 1500))]).then(() => createRoot(document.getElementById('app')).render(<App />)); }
if (!/^#k=/.test(location.hash)) render();
