/* Language for the Talla site.
   Egypt and other Arab countries see Arabic. Gulf visitors whose phone is not in Arabic, and everyone
   outside the Arab world, see English. A saved choice or ?lang= always wins. The guest invitation page
   and the admin and partner pages never change language here. Arabic text in the page is swapped for English from
   the dictionary as React renders it. */
import DICT from './en.js';
import { DESIGNS } from './designs.js';

const TZ = {
  'Africa/Cairo': 'EG', 'Asia/Riyadh': 'SA', 'Asia/Dubai': 'AE', 'Asia/Kuwait': 'KW', 'Asia/Qatar': 'QA', 'Asia/Muscat': 'OM',
  'Asia/Bahrain': 'BH', 'Asia/Amman': 'JO', 'Asia/Beirut': 'LB', 'Asia/Baghdad': 'IQ', 'Asia/Damascus': 'SY', 'Asia/Aden': 'YE',
  'Asia/Gaza': 'PS', 'Asia/Hebron': 'PS', 'Africa/Tripoli': 'LY', 'Africa/Tunis': 'TN', 'Africa/Algiers': 'DZ',
  'Africa/Casablanca': 'MA', 'Africa/Khartoum': 'SD', 'Africa/Nouakchott': 'MR'
};
export const GULF = ['SA', 'AE', 'KW', 'QA', 'OM', 'BH'];
const BOT = /bot|crawl|spider|slurp|facebookexternalhit|whatsapp|telegram|preview|lighthouse|headless/i;
const hasDoc = typeof document !== 'undefined';
const ENTRY = hasDoc && document.body ? document.body.dataset.entry || '' : '';
// the relative's page for «أسامي من أهلكم» (add) speaks its invitation's own voice, like the guest page
const FIXED = ENTRY === 'invite' || ENTRY === 'admin' || ENTRY === 'partner' || ENTRY === 'site' || ENTRY === 'add';

export function tzCountry() {
  try { return TZ[Intl.DateTimeFormat().resolvedOptions().timeZone] || ''; } catch (e) { return ''; }
}

function detect() {
  if (!hasDoc || FIXED) return 'ar';
  try {
    const q = new URLSearchParams(location.search).get('lang');
    if (q === 'en' || q === 'ar') { localStorage.setItem('talla.lang', q); return q; }
    const s = localStorage.getItem('talla.lang');
    if (s === 'en' || s === 'ar') return s;
  } catch (e) { /* storage blocked */ }
  if (BOT.test(navigator.userAgent || '') || navigator.webdriver) return 'ar';
  const first = String((navigator.languages && navigator.languages[0]) || navigator.language || '').toLowerCase();
  if (first.startsWith('ar')) return 'ar';
  const c = tzCountry();
  if (c && !GULF.includes(c)) return 'ar';
  return 'en';
}

export const LANG = detect();
export const EN = LANG === 'en';
export const t = (ar, en) => (EN ? en : ar);
export const tr = (s) => (EN && s ? DICT[s] || s : s);
export const enOf = (s) => (s ? DICT[s] || s : s);

export function setLang(l) {
  try { localStorage.setItem('talla.lang', l); } catch (e) { /* ignore */ }
  const u = new URL(location.href);
  u.searchParams.delete('lang');
  location.replace(u.toString());
}

/* ---------- translating the page ---------- */
const AR = /[؀-ۿ]/;
const AR_DIGIT = /[٠-٩]/g;
const latin = (s) => s.replace(AR_DIGIT, (c) => String(c.charCodeAt(0) - 0x660));
const OCC = { 'فرح': 'Wedding', 'خطوبة': 'Engagement', 'كتب كتاب': 'Katb el-kitab', 'حنّة': 'Henna', 'سبوع': "Sebou'", 'عيد ميلاد': 'Birthday', 'تخرّج': 'Graduation', 'لمّة': 'Gathering' };
const WORDS = {
  'يناير': 'January', 'فبراير': 'February', 'مارس': 'March', 'أبريل': 'April', 'مايو': 'May', 'يونيو': 'June', 'يوليو': 'July',
  'أغسطس': 'August', 'سبتمبر': 'September', 'أكتوبر': 'October', 'نوفمبر': 'November', 'ديسمبر': 'December',
  'الأحد': 'Sunday', 'الاتنين': 'Monday', 'التلات': 'Tuesday', 'الأربع': 'Wednesday', 'الخميس': 'Thursday', 'الجمعة': 'Friday', 'السبت': 'Saturday',
  'الساعة': '', 'بالليل': 'PM', 'الصبح': 'AM', 'الضهر': 'PM', 'العصر': 'PM', '·': '·'
};
const names = (s) => s.replace(/ و(?=\S)/g, ' & ');
// a design's Arabic name reads as its own English name, so a new design needs no dictionary entry (rebuilt when designs
// added from /admin arrive)
let DN = null;
const designEn = (k) => { if (!DN || DN.n !== DESIGNS.length) { DN = new Map(DESIGNS.filter((d) => d.ar && d.en).map((d) => [d.ar, d.en])); DN.n = DESIGNS.length; } return DN.get(k); };
const tr1 = (s) => DICT[s] || designEn(s) || s;
const PATTERNS = [
  [/^ترابيزة (.+) \(فاضي (\d+)\)$/, (m) => `Table ${m[1]} (${m[2]} free)`],
  [/^اتوزّع (\d+) ضيف على (\d+) ترابيزة$/, (m) => `Seated ${m[1]} guest${m[1] === '1' ? '' : 's'} at ${m[2]} table${m[2] === '1' ? '' : 's'}`],
  [/^(\d+) من (\d+) كرسي$/, (m) => `${m[1]} of ${m[2]} chairs`],
  [/^زيادة (\d+) كرسي$/, (m) => `${m[1]} chair${m[1] === '1' ? '' : 's'} too many`],
  [/^اخترت (\d+) ضيف \((\d+) كرسي\)$/, (m) => `${m[1]} picked (${m[2]} chair${m[2] === '1' ? '' : 's'})`],
  [/^اختار (.+) \((\d+)\)$/, (m) => `Pick ${m[1]} (${m[2]})`],
  [/^شوف مثال كامل بتصميم (.+)$/, (m) => `See a full example in ${tr1(m[1])}`],
  [/^اتضاف (\d+) ضيف$/, (m) => `Added ${m[1]} guest${m[1] === '1' ? '' : 's'}`],
  [/^بيتبعت (\d+) من (\d+)…$/, (m) => `Sending ${m[1]} of ${m[2]}…`],
  [/^اتبعت أوتوماتيك لـ ?(\d+) ضيف$/, (m) => `Sent automatically to ${m[1]} guests`],
  [/^· فتحها (\d+)×$/, (m) => `· opened ${m[1]}×`],
  [/^اتلغى وصول (.+)$/, (m) => `Check-in undone for ${m[1]}`],
  [/^ومعاه (\d+)$/, (m) => `plus ${m[1]}`],
  [/^ومعاها (\d+)$/, (m) => `plus ${m[1]}`],
  [/^· ترابيزة (\S+)$/, (m) => `· Table ${m[1]}`],
  [/^ترابيزة (.+)$/, (m) => (/^\d+$/.test(m[1]) ? `Table ${m[1]}` : `Table for ${m[1]}`)],
  [/^سجّل رد (.+) بنفسك$/, (m) => `Record a reply for ${m[1]}`],
  [/^اسمع (.+)$/, (m) => `Listen to ${tr1(m[1])}`],
  [/^وقّف (.+)$/, (m) => `Stop ${tr1(m[1])}`],
  [/^سكرين شوت من (.+)$/, (m) => `Screenshot from ${tr1(m[1])}`],
  [/^مثال (.+)$/, (m) => `${tr1(m[1])} example`],
  [/^اتنسخ لينك (.+)$/, (m) => `Link copied for ${tr1(m[1])}`],
  [/^· (\d+) أفراد$/, (m) => `· ${m[1]} people`],
  [/^(\d+) أفراد$/, (m) => `${m[1]} people`],
  [/^(\d+) فرد$/, (m) => `${m[1]} person`],
  [/^(\d+) ضيف$/, (m) => `${m[1]} guest${m[1] === '1' ? '' : 's'}`],
  [/^(\d+) (?:تصاميم|تصميم)$/, (m) => `${m[1]} designs`],
  [/^الضيوف \((\d+)\)$/, (m) => `Guests (${m[1]})`],
  [/^([\d.,]+) (ج\.م|ر\.س|د\.إ|د\.ك|ر\.ق|ر\.ع|د\.ب)$/, (m) => `${m[1]} ${tr1(m[2])}`],
  [/^(.+) وصل$/, (m) => `${m[1]} arrived`],
  [/^(فرح|خطوبة|كتب كتاب|حنّة|سبوع|عيد ميلاد|تخرّج|لمّة) (.+)$/, (m) => `${OCC[m[1]]}: ${names(m[2])}`],
  [/^(\d+) يوم$/, (m) => `${m[1]} day${m[1] === '1' ? '' : 's'}`],
  [/^فاضل (\d+) (يوم|أيام)$/, (m) => `${m[1]} days left`],
  [/^اتشكر (\d+) من (\d+)$/, (m) => `Thanked ${m[1]} of ${m[2]}`],
  [/^اتفكّر (\d+) من (\d+)$/, (m) => `Reminded ${m[1]} of ${m[2]}`],
  [/^اتبعت البث لـ ?(\d+) من (\d+)$/, (m) => `Stream link sent to ${m[1]} of ${m[2]}`],
  [/^اتبلّغ (\d+) من (\d+)$/, (m) => `Told ${m[1]} of ${m[2]}`],
  [/^أكدوا بعد التغيير (\d+) من (\d+)$/, (m) => `${m[1]} of ${m[2]} confirmed after the change`],
  [/^(\d+) كارت، (\d+) ورقة A4$/, (m) => `${m[1]} card${m[1] === '1' ? '' : 's'} · ${m[2]} A4 page${m[2] === '1' ? '' : 's'}`],
  [/^بنجهّز الكروت (\d+) من (\d+)…$/, (m) => `Preparing cards: ${m[1]} of ${m[2]}…`],
  [/^اطبع (\d+) كارت أو أقل في المرة الواحدة\.$/, (m) => `Print ${m[1]} cards or fewer at a time.`],
  [/^اتحفظ رقمك (\d+) مرة$/, (m) => `Your number was saved ${m[1]} time${m[1] === '1' ? '' : 's'}`],
  [/^جالك (\d+) طلب(?:ات)? على واتساب من موقعك$/, (m) => `${m[1]} orders came to your WhatsApp from your site`],
  [/^اتحجز (\d+) من (\d+)$/, (m) => `${m[1]} of ${m[2]} reserved`],
  [/^نرجّع «(.+)» متاحة في القايمة؟ الحجز اللي باسم (.+) هيتلغي\.$/, (m) => `Make “${m[1]}” free again on your list? The reservation under ${m[2]}'s name will be cancelled.`]
];

export function trText(raw) {
  if (!raw || !AR.test(raw)) {
    return raw && AR_DIGIT.test(raw) ? latin(raw) : null;
  }
  const s = latin(raw);
  const k = s.replace(/\s+/g, ' ').trim();
  let v = DICT[s.trim()];
  if (v === undefined) v = DICT[k];
  if (v === undefined) v = designEn(k);
  if (v === undefined) {
    for (const [re, fn] of PATTERNS) { const m = k.match(re); if (m) { v = fn(m); break; } }
  }
  if (v === undefined) {
    const parts = k.split(/(\s+|،\s*)/);
    if (parts.every((p) => !AR.test(p) || WORDS[p.trim()] !== undefined || /^،\s*$/.test(p))) {
      v = parts.map((p) => (/^،\s*$/.test(p) ? ', ' : WORDS[p.trim()] !== undefined ? WORDS[p.trim()] : p)).join('').replace(/\s+/g, ' ').trim();
    }
  }
  if (v === undefined) return null;
  return (/^\s/.test(raw) ? ' ' : '') + v + (/\s$/.test(raw) || /(لـ|بـ)$/.test(raw) ? ' ' : '');
}

const BOX = '.inv,.ig,.op,.notr,[data-notr],[translate="no"],[contenteditable="true"]';
const NOTEXT = BOX + ',script,style,textarea';
const ATTRS = ['placeholder', 'aria-label', 'title', 'alt'];

function fixText(n) {
  const p = n.parentElement;
  if (!p || p.closest(NOTEXT)) return;
  const v = trText(n.nodeValue);
  if (v !== null && v !== n.nodeValue) n.nodeValue = v;
}
function fixAttrs(el) {
  if (!el || !el.getAttribute || el.closest(BOX)) return;
  for (const a of ATTRS) {
    const cur = el.getAttribute(a);
    if (cur && AR.test(cur)) { const v = trText(cur); if (v !== null && v !== cur) el.setAttribute(a, v); }
  }
}
function walk(root) {
  if (root.nodeType === 3) { fixText(root); return; }
  if (root.nodeType !== 1 || root.closest(BOX) || root.matches('script,style')) return;
  fixAttrs(root);
  const tw = document.createTreeWalker(root, NodeFilter.SHOW_TEXT | NodeFilter.SHOW_ELEMENT, {
    acceptNode: (n) => (n.nodeType === 1 ? (n.matches(NOTEXT) ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_SKIP) : NodeFilter.FILTER_ACCEPT)
  });
  const texts = [];
  for (let n = tw.nextNode(); n; n = tw.nextNode()) texts.push(n);
  texts.forEach(fixText);
  root.querySelectorAll('[placeholder],[aria-label],[title],[alt]').forEach(fixAttrs);
}

const TITLES = {
  home: 'Talla | Digital invitations that open with each guest\'s name', create: 'Create your invitation | Talla',
  dashboard: 'My invitations | Talla', partners: 'Talla partner program', sites: 'Your website from your account | Talla',
  legal: 'Talla', door: 'Door | Talla', wall: 'Photo wall | Talla'
};

if (hasDoc && EN) {
  const html = document.documentElement;
  html.lang = 'en';
  html.dir = 'ltr';
  document.title = TITLES[ENTRY] || 'Talla';
  const doc = document.body && document.body.dataset.doc;
  if (doc) document.title = ({ about: 'About Talla', contact: 'Contact us', privacy: 'Privacy policy', terms: 'Terms and conditions', refund: 'Refund policy' }[doc] || 'Talla') + ' | Talla';
  const start = () => {
    walk(document.body);
    new MutationObserver((recs) => {
      for (const r of recs) {
        if (r.type === 'characterData') fixText(r.target);
        else if (r.type === 'attributes') fixAttrs(r.target);
        else r.addedNodes.forEach(walk);
      }
    }).observe(document.body, { childList: true, subtree: true, characterData: true, attributes: true, attributeFilter: ATTRS });
  };
  if (document.body) start(); else document.addEventListener('DOMContentLoaded', start);
  const wrap = (fn) => (m, ...rest) => fn(trText(String(m)) || m, ...rest);
  window.alert = wrap(window.alert.bind(window));
  window.confirm = wrap(window.confirm.bind(window));
  window.prompt = wrap(window.prompt.bind(window));
}
