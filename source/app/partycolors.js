/* «ألوان الحفلة»: the colours hosts ask their guests to wear (a pink henna night, a white party, sage for the
   bridesmaids), up to WEAR_MAX, and up to AVOID_MAX nobody should wear («محدش يلبس أبيض، الأبيض للعروسة»).
   inv.colors = { wear: [{ c: '#RRGGBB', n: 'بينك', e: 'Pink' }], avoid: [...] }: c is the colour, n its Arabic name and e
   its English one (a preset's names, or the hosts' own words for a colour of their own). The server keeps the same shape
   (api/t.js cleanColors). Names read in the invitation's voice: Egyptian, Gulf for Gulf designs, or English. */
export const WEAR_MAX = 4;
export const AVOID_MAX = 2;
export const NAME_MAX = 24;

// the swatches on the create page: Egyptian name (n), its Gulf word where it differs (g), English (e)
export const PARTY_COLORS = [
  { c: '#FFFFFF', n: 'أبيض', e: 'White' },
  { c: '#F3EDE1', n: 'أوف وايت', e: 'Off-white' },
  { c: '#D9C4A6', n: 'بيج', e: 'Beige' },
  { c: '#EAD3AE', n: 'شامبين', e: 'Champagne' },
  { c: '#C8A048', n: 'دهبي', g: 'ذهبي', e: 'Gold' },
  { c: '#F5C8D2', n: 'وردي فاتح', e: 'Blush' },
  { c: '#E4649A', n: 'بينك', g: 'وردي', e: 'Pink' },
  { c: '#7B1E3C', n: 'نبيتي', g: 'عنابي', e: 'Burgundy' },
  { c: '#C81E2E', n: 'أحمر', e: 'Red' },
  { c: '#A6CBEB', n: 'لبني', g: 'سماوي', e: 'Baby blue' },
  { c: '#1E2A55', n: 'كحلي', e: 'Navy' },
  { c: '#A7B79A', n: 'سيج', e: 'Sage' },
  { c: '#0E7A5F', n: 'زمردي', e: 'Emerald' },
  { c: '#C8A6DB', n: 'ليلكي', e: 'Lilac' },
  { c: '#5D3A8E', n: 'بنفسجي', e: 'Purple' },
  { c: '#141414', n: 'أسود', e: 'Black' }
];
// more names, only for naming a colour of the hosts' own that's far from every swatch
const MORE = [
  { c: '#F08A24', n: 'برتقالي', e: 'Orange' }, { c: '#F7BC9C', n: 'خوخي', e: 'Peach' }, { c: '#F4D23C', n: 'أصفر', e: 'Yellow' },
  { c: '#3A9A4A', n: 'أخضر', e: 'Green' }, { c: '#A3DC92', n: 'أخضر فاتح', e: 'Light green' }, { c: '#1D4A2A', n: 'أخضر غامق', e: 'Dark green' },
  { c: '#6B7040', n: 'أخضر زيتي', g: 'زيتي', e: 'Olive' }, { c: '#3CC3BE', n: 'تركواز', g: 'فيروزي', e: 'Turquoise' }, { c: '#0F5D66', n: 'بترولي', e: 'Teal' },
  { c: '#2F6FD6', n: 'أزرق', e: 'Blue' }, { c: '#1F3C9E', n: 'أزرق غامق', e: 'Dark blue' }, { c: '#D51E84', n: 'فوشيا', g: 'فوشي', e: 'Fuchsia' },
  { c: '#CF8E9E', n: 'روز', e: 'Dusty rose' }, { c: '#A87C9F', n: 'موف', e: 'Mauve' },
  { c: '#6B4226', n: 'بني', e: 'Brown' }, { c: '#B4895F', n: 'كافيه', g: 'بني فاتح', e: 'Camel' }, { c: '#8F9297', n: 'رمادي', e: 'Grey' },
  { c: '#C9CBCF', n: 'رمادي فاتح', e: 'Light grey' }, { c: '#45474C', n: 'رمادي غامق', e: 'Charcoal' }
];
const ALL = [...PARTY_COLORS, ...MORE];
const BY_N = new Map(ALL.map((x) => [x.n, x]));

export const hexOk = (v) => typeof v === 'string' && /^#[0-9A-F]{6}$/i.test(v.trim());
const one = (v, max) => (typeof v === 'string' || typeof v === 'number' ? String(v).replace(/\s+/g, ' ').trim().slice(0, max) : '');

// what the server keeps: real #RRGGBB colours, each once (wear wins over avoid), short names, at most 4 and 2; null if none
export function cleanColors(v) {
  if (!v || typeof v !== 'object') return null;
  const seen = new Set();
  const list = (a, max) => {
    const out = [];
    for (const x of Array.isArray(a) ? a.slice(0, 20) : []) {
      const c = x && hexOk(x.c) ? x.c.trim().toUpperCase() : '';
      if (!c || seen.has(c)) continue;
      seen.add(c);
      out.push({ c, n: one(x.n, NAME_MAX), e: one(x.e, NAME_MAX) });
      if (out.length >= max) break;
    }
    return out;
  };
  const wear = list(v.wear, WEAR_MAX);
  const avoid = list(v.avoid, AVOID_MAX);
  return wear.length || avoid.length ? { wear, avoid } : null;
}
// the lists as the create page edits them (always two arrays)
export const colorsOf = (v) => cleanColors(v) || { wear: [], avoid: [] };

// colour distance in CIELAB, close enough to how eyes see it for naming a colour
function lab(hex) {
  const v = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255).map((x) => (x > 0.04045 ? ((x + 0.055) / 1.055) ** 2.4 : x / 12.92));
  const xyz = [(v[0] * 0.4124 + v[1] * 0.3576 + v[2] * 0.1805) / 0.95047, v[0] * 0.2126 + v[1] * 0.7152 + v[2] * 0.0722, (v[0] * 0.0193 + v[1] * 0.1192 + v[2] * 0.9505) / 1.08883];
  const f = xyz.map((x) => (x > 0.008856 ? Math.cbrt(x) : 7.787 * x + 16 / 116));
  return [116 * f[1] - 16, 500 * (f[0] - f[1]), 200 * (f[1] - f[2])];
}
const dist = (a, b) => { const p = lab(a); const q = lab(b); return Math.hypot(p[0] - q[0], p[1] - q[1], p[2] - q[2]); };
// a sensible name for a colour of the hosts' own: the nearest swatch or common colour name ({ n, e })
export function autoName(hex) {
  if (!hexOk(hex)) return { n: '', e: '' };
  let best = ALL[0]; let d0 = Infinity;
  for (const x of ALL) { const d = dist(hex, x.c); if (d < d0) { d0 = d; best = x; } }
  return { n: best.n, e: best.e };
}

// the voice an invitation speaks in: English, Gulf (Saudi, Kuwaiti, Emirati or pan-Gulf designs) or Egyptian
export const voiceOf = (design, lang) => (lang === 'en' ? 'en' : ['sa', 'kw', 'ae', 'gulf'].includes(design && design.style) ? 'gulf' : 'eg');
const AR = /[\u0600-\u06FF]/;
// a colour's name in a voice; a name the hosts left out is worked out from the colour
export function colorName(x, voice = 'eg') {
  if (!x) return '';
  const auto = !x.n && !x.e ? autoName(x.c) : null;
  const n = auto ? auto.n : x.n;
  const e = auto ? auto.e : x.e;
  if (voice === 'en') return e || (BY_N.get(n) || {}).e || n;
  if (voice === 'gulf') { const p = BY_N.get(n); return (p && p.g) || n || e; }
  return n || e;
}

// «بينك ودهبي» / «أبيض ولا أسود» / "Pink and Gold": a short list said in the voice
const andAr = (a, w) => a.reduce((s, x, i) => (i ? s + (w === 'و' && AR.test(x[0] || '') ? ' و' : ` ${w} `) + x : x), '');
export function sayList(names, voice, kind = 'and') {
  if (voice === 'en') return names.length < 2 ? names.join('') : names.slice(0, -1).join(', ') + (kind === 'or' ? ' or ' : ' and ') + names[names.length - 1];
  return andAr(names, kind === 'or' ? (voice === 'gulf' ? 'أو' : 'ولا') : 'و');
}
// the labels guests read, by voice
export const COLOR_WORDS = {
  eg: { wear: 'ألوان الحفلة', avoid: 'ياريت محدش يلبس', dress: 'الدريس كود', cols: 'الألوان' },
  gulf: { wear: 'ألوان الحفل', avoid: 'نرجو عدم لبس', dress: 'الدريس كود', cols: 'الألوان' },
  en: { wear: 'Colours', avoid: 'Please avoid', dress: 'Dress code', cols: 'Colours' }
};
// one line for a message: «الدريس كود: سواريه · الألوان: بينك ودهبي · ياريت محدش يلبس أبيض»; '' when there's nothing
export function dressLine(dress, colors, voice = 'eg') {
  const W = COLOR_WORDS[voice] || COLOR_WORDS.eg;
  const cols = cleanColors(colors);
  const names = (k) => (cols ? cols[k].map((x) => colorName(x, voice)).filter(Boolean) : []);
  const wear = names('wear');
  const avoid = names('avoid');
  const d = one(dress, 120);
  return [
    d && `${W.dress}: ${d}`,
    wear.length && `${W.cols}: ${sayList(wear, voice)}`,
    avoid.length && (voice === 'eg' ? `${W.avoid} ${sayList(avoid, voice, 'or')}` : `${W.avoid}: ${sayList(avoid, voice, 'or')}`)
  ].filter(Boolean).join(' · ');
}
