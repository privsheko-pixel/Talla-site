// Invitation design catalog. Text zones are % of the 9:16 card height.
export const OCCASIONS = [
  { id: 'wedding', ar: 'فرح', en: 'Wedding', two: true, l1: 'اسم العروسة', l2: 'اسم العريس', d1: 'سلمى', d2: 'آدم', line: 'بكل الحب، بندعوكم لحفل زفاف', lineEn: 'Together with their families, invite you to celebrate their wedding' },
  { id: 'engage', ar: 'خطوبة', en: 'Engagement', two: true, l1: 'اسمها', l2: 'اسمه', d1: 'مريم', d2: 'يوسف', line: 'تعالوا نفرح سوا بخطوبة', lineEn: 'Join us to celebrate the engagement of' },
  { id: 'katb', ar: 'كتب كتاب', en: 'Katb Ketab', two: true, l1: 'اسم العروسة', l2: 'اسم العريس', d1: 'نور', d2: 'عمر', line: 'بندعوكم لحضور عقد قران', lineEn: 'You are invited to the marriage contract of' },
  { id: 'henna', ar: 'حنّة', en: 'Henna night', two: false, l1: 'اسم العروسة', d1: 'سلمى', line: 'بندعوكم لليلة حنّة', lineEn: 'Join us for the henna night of' },
  { id: 'sebou', ar: 'سبوع', en: 'Newborn', two: false, l1: 'اسم المولود', d1: 'يونس', line: 'نوّر الدنيا! بندعوكم لسبوع', lineEn: 'A new light arrived! Celebrate with us' },
  { id: 'bday', ar: 'عيد ميلاد', en: 'Birthday', two: false, l1: 'اسم صاحب العيد', d1: 'ملك', line: 'بندعوكم لعيد ميلاد', lineEn: 'You are invited to the birthday of' },
  { id: 'grad', ar: 'تخرّج', en: 'Graduation', two: false, l1: 'اسم الخرّيج', d1: 'زياد', line: 'بندعوكم لحفلة تخرّج', lineEn: 'Celebrate the graduation of' },
  { id: 'gather', ar: 'لمّة', en: 'Gathering', two: false, l1: 'اسم اللمّة', d1: 'لمّة العيلة', line: 'مستنيينكم في', lineEn: 'You are warmly invited to' }
];

export const DESIGNS = [
  { id: 'velvet', ar: 'مخمل ملكي', en: 'Royal Velvet', occ: ['wedding', 'katb', 'engage'], opener: 'curtain', foil: 'gold', ink: '#5E0B22', soft: '#7A4B3A', zone: [36, 76], seal: 'wine', tone: 'light', base: '#5E0B22' },
  { id: 'marble', ar: 'رخام ودهب', en: 'Marble & Gold', occ: ['wedding', 'katb', 'engage', 'gather'], opener: 'seal', foil: 'gold', ink: '#3A3128', soft: '#6E655B', zone: [30, 73], seal: 'gold', tone: 'light', base: '#EDEBE7' },
  { id: 'nile', ar: 'غروب النيل', en: 'Nile Sunset', occ: ['wedding', 'engage', 'bday', 'gather'], opener: 'ribbon', foil: 'none', ink: '#FFF6E6', soft: '#FFE7CF', zone: [12, 44], seal: 'gold', tone: 'dark', base: '#6E3478' },
  { id: 'glass', ar: 'زجاج معشّق', en: 'Stained Glass', occ: ['henna', 'gather', 'wedding'], opener: 'door', foil: 'gold', ink: '#F3E6C8', soft: '#D9C7A4', zone: [65, 94], seal: 'gold', tone: 'dark', base: '#1B1018' },
  { id: 'silk', ar: 'حرير شامبين', en: 'Champagne Silk', occ: ['engage', 'wedding', 'katb'], opener: 'ribbon', foil: 'rose', ink: '#5A3B26', soft: '#7C5C45', zone: [30, 70], seal: 'blush', tone: 'light', base: '#E2C9A6' },
  { id: 'cairo_night', ar: 'ليل القاهرة', en: 'Cairo Night', occ: ['henna', 'wedding', 'gather'], opener: 'door', foil: 'silver', ink: '#F2F2FA', soft: '#C9CBE6', zone: [22, 58], seal: 'navy', tone: 'dark', base: '#0A1030' },
  { id: 'paper_seal', ar: 'ورق وختم', en: 'Paper & Seal', occ: ['katb', 'wedding', 'engage'], opener: 'seal', foil: 'gold', ink: '#3B2E22', soft: '#6A5A48', zone: [20, 66], seal: 'wine', tone: 'light', base: '#F7F1E4' },
  { id: 'leather', ar: 'جلد زمرّد', en: 'Emerald Leather', occ: ['katb', 'engage', 'grad'], opener: 'door', foil: 'gold', ink: '#F1E6C9', soft: '#CFC1A0', zone: [36, 68], seal: 'gold', tone: 'dark', base: '#0E4A3A' },
  { id: 'marble_black', ar: 'رخام أسود', en: 'Black Marble', occ: ['grad', 'bday', 'wedding'], opener: 'seal', foil: 'gold', ink: '#F4EBD8', soft: '#CFC5B2', zone: [30, 73], seal: 'gold', tone: 'dark', base: '#101113' },
  { id: 'balloons', ar: 'بالونات', en: 'Balloons', occ: ['bday', 'sebou'], opener: 'ribbon', foil: 'gold', ink: '#6B4038', soft: '#8A6A60', zone: [38, 74], seal: 'blush', tone: 'light', base: '#FCE7E4' },
  { id: 'clouds', ar: 'غيوم وقمر', en: 'Clouds & Moon', occ: ['sebou', 'bday'], opener: 'curtain', foil: 'rose', ink: '#4B3B72', soft: '#6C5A8E', zone: [40, 70], seal: 'blush', tone: 'light', base: '#C9C3EF' },
  { id: 'velvet_emerald', ar: 'زمرّد ملكي', en: 'Royal Emerald', occ: ['katb', 'wedding', 'engage', 'henna'], opener: 'door', foil: 'gold', ink: '#0B3A2A', soft: '#4F5A4C', zone: [36, 76], seal: 'gold', tone: 'light', base: '#0A4632' },
  { id: 'velvet_navy', ar: 'كحلي ملكي', en: 'Royal Navy', occ: ['wedding', 'katb', 'grad', 'engage'], opener: 'curtain', foil: 'gold', ink: '#0E1A4A', soft: '#4A4F6A', zone: [36, 76], seal: 'navy', tone: 'light', base: '#0C1747' },
  { id: 'marble_rose', ar: 'رخام وردي', en: 'Rose Marble', occ: ['engage', 'wedding', 'bday', 'sebou'], opener: 'seal', foil: 'rose', ink: '#5A3A34', soft: '#8A6A60', zone: [30, 73], seal: 'blush', tone: 'light', base: '#EFE0DB' }
];

export const OPENERS = [
  { id: 'curtain', ar: 'ستارة مخمل', en: 'Velvet curtain' },
  { id: 'seal', ar: 'ظرف وختم', en: 'Envelope & seal' },
  { id: 'door', ar: 'باب خشب', en: 'Carved doors' },
  { id: 'ribbon', ar: 'شريطة هدية', en: 'Gift ribbon' },
  { id: 'none', ar: 'من غير فتحة', en: 'No opening' }
];

// Original instrumentals made for Talla (no rights issues).
export const MUSIC = [
  { id: 'romance', ar: 'سهرة رومانسية', note: 'بيانو وكمنجات' },
  { id: 'tarab', ar: 'طرب زمان', note: 'تخت شرقي على طريقة الزمن الجميل' },
  { id: 'waltz', ar: 'فالس السينما', note: 'أكورديون وكمنجات زي أفلام الأبيض وأسود' },
  { id: 'sharqi', ar: 'شرقي هادي', note: 'عود وقانون ورق' },
  { id: 'zaffa', ar: 'زفّة فرحانة', note: 'طبلة وأورج' },
  { id: 'dream', ar: 'حلم', note: 'صندوق موسيقى' },
  { id: 'none', ar: 'من غير موسيقى', note: '' }
];
export const musicFor = (occ) => ({ wedding: 'romance', engage: 'waltz', katb: 'tarab', henna: 'zaffa', sebou: 'dream', bday: 'dream', grad: 'zaffa', gather: 'sharqi' }[occ] || 'romance');
export const musicUrl = (id) => (id && id !== 'none' ? `/assets/music/${id}.mp3` : '');

export const FAQ_IDEAS = [
  ['الدريس كود إيه؟', 'سواريه'],
  ['فيه مكان للعربيات؟', 'أيوه، فيه جراج قدام القاعة'],
  ['ينفع أجيب الأطفال؟', 'الأطفال منورين'],
  ['الدخول الساعة كام؟', ''],
  ['أوصل للمكان إزاي؟', '']
];

export const designById = (id) => DESIGNS.find((d) => d.id === id) || DESIGNS[0];
export const occById = (id) => OCCASIONS.find((o) => o.id === id) || OCCASIONS[0];
export const designsFor = (occ) => {
  const shown = DESIGNS.filter((d) => !HIDDEN.has(d.id));
  const a = shown.filter((d) => d.occ.includes(occ));
  const b = shown.filter((d) => !d.occ.includes(occ));
  return a.concat(b);
};

export const artOf = (d, small) => (d && d.img ? (d.local ? d.img : d.img + (small ? '&s=1' : '')) : `/assets/art/${d ? d.id : 'velvet'}${small ? '-sm' : ''}.jpg`);
export const ART = (id, small) => artOf(DESIGNS.find((x) => x.id === id) || { id }, small);

/* designs added or hidden from /admin */
export let HIDDEN = new Set();
let dzP = null;
export function loadDesigns() {
  if (dzP) return dzP;
  dzP = fetch('/api/t?a=designs').then((r) => (r.ok ? r.json() : null)).then((j) => {
    if (!j) return false;
    HIDDEN = new Set(j.hidden || []);
    for (const c of j.custom || []) { const i = DESIGNS.findIndex((d) => d.id === c.id); if (i >= 0) DESIGNS[i] = c; else DESIGNS.push(c); }
    return true;
  }).catch(() => false);
  return dzP;
}

const AR_DIGITS = '٠١٢٣٤٥٦٧٨٩';
export const arNum = (v) => String(v).replace(/\d/g, (c) => AR_DIGITS[+c]);
const MONTHS = ['يناير', 'فبراير', 'مارس', 'أبريل', 'مايو', 'يونيو', 'يوليو', 'أغسطس', 'سبتمبر', 'أكتوبر', 'نوفمبر', 'ديسمبر'];
const DAYS = ['الأحد', 'الاتنين', 'التلات', 'الأربع', 'الخميس', 'الجمعة', 'السبت'];
const MONTHS_EN = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
const DAYS_EN = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'];

export function fmtDate(iso, lang = 'ar') {
  if (!iso) return '';
  const [y, m, d] = iso.split('-').map(Number);
  const dt = new Date(Date.UTC(y, m - 1, d));
  const wd = dt.getUTCDay();
  if (lang === 'en') return `${DAYS_EN[wd]}, ${MONTHS_EN[m - 1]} ${d}, ${y}`;
  return `${DAYS[wd]} ${arNum(d)} ${MONTHS[m - 1]} ${arNum(y)}`;
}

export function fmtTime(t, lang = 'ar') {
  if (!t) return '';
  let [h, mi] = t.split(':').map(Number);
  const pm = h >= 12;
  const h12 = ((h + 11) % 12) + 1;
  if (lang === 'en') return `${h12}:${String(mi).padStart(2, '0')} ${pm ? 'PM' : 'AM'}`;
  const part = h < 5 ? 'بالليل' : h < 12 ? 'الصبح' : h < 15 ? 'الضهر' : h < 18 ? 'العصر' : 'بالليل';
  return `الساعة ${arNum(h12)}${mi ? ':' + arNum(String(mi).padStart(2, '0')) : ''} ${part}`;
}
