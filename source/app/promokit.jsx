/* Ready-made promo material for partners and bloggers: a story, a post and an A4 flyer with real Talla
   invitations, the partner's code and a QR to their link. Drawn on a canvas, saved as PNG, shared, or printed to PDF.
   Used by the partner portal and by the admin's partners section. */
import React, { useEffect, useRef, useState } from 'react';
import { createPortal } from 'react-dom';
import { Icon } from './components.jsx';
import { designById, occById, artOf, dateParts, fmtDate, fmtTime, arNum } from './designs.js';
import { qrMatrix } from './qr.js';
import { enOf } from './i18n.js';
import { Modal } from './adminkit.jsx';

export const KIT_FORMATS = [
  { id: 'story', ar: 'ستوري', w: 1080, h: 1920, note: 'مقاس الستوري 1080 × 1920. نزّلها وحطها ستوري، وضيف عليها ستيكر اللينك بلينكك.' },
  { id: 'post', ar: 'بوست', w: 1080, h: 1350, note: 'مقاس البوست 1080 × 1350 لإنستجرام وفيسبوك. حط لينكك في البايو أو في الكابشن.' },
  { id: 'flyer', ar: 'فلاير A4', w: 1240, h: 1754, note: 'فلاير A4 فيه QR بلينكك. اطبعه وحطه في مكانك، أو احفظه PDF وابعته واتساب.' }
];
export const KIT_DIALECTS = [['eg', 'مصري'], ['gulf', 'خليجي'], ['en', 'English']];
// three invitations per set, picked for each dialect from the real catalogue
export const KIT_SETS = [
  { id: 'wedding', ar: 'أفراح وخطوبة', occ: ['wedding', 'engage', 'katb', 'henna'], pick: { eg: ['balcony', 'mashrabiya', 'full_yasmin'], gulf: ['ward_taifi', 'pearl_sea', 'talli'], en: ['silk', 'velvet', 'marble'] } },
  { id: 'kids', ar: 'سبوع وأعياد ميلاد', occ: ['sebou', 'bday'], pick: { eg: ['cotton', 'reef', 'ghorbal'], gulf: ['hewar', 'ghaf', 'crescent_baby'], en: ['balloons', 'clouds', 'bunting'] } },
  { id: 'grad', ar: 'تخرّج ولمّات', occ: ['grad', 'gather', 'bday'], pick: { eg: ['kites', 'deco', 'fanous'], gulf: ['astrolabe', 'bisht', 'ula'], en: ['caps', 'confetti_noir', 'laurel'] } }
];
const COPY = {
  eg: {
    head: { wedding: 'دعوة فرحك تتفتح زي الهدية', kids: 'دعوة السبوع وعيد الميلاد تتفتح زي الهدية', grad: 'دعوة التخرّج واللمّة تتفتح زي الهدية' },
    sub: 'دعوة ديجيتال باسم كل ضيف، فيها تأكيد الحضور والخريطة والموسيقى',
    off: (n) => `خصم ${arNum(n)}٪ بالكود`, nooff: 'اطلبها بالكود', scan: 'امسح الكود واختار تصميمك',
    steps: ['اختار التصميم', 'اكتب البيانات', 'ابعتها لكل ضيف باسمه'], by: (n) => `بالتعاون مع ${n}`, num: arNum
  },
  gulf: {
    head: { wedding: 'دعوة عرسك تنفتح مثل الهدية', kids: 'دعوة المواليد وأعياد الميلاد تنفتح مثل الهدية', grad: 'دعوة التخرّج والعزايم تنفتح مثل الهدية' },
    sub: 'دعوة إلكترونية باسم كل ضيف، فيها تأكيد الحضور وموقع القاعة والموسيقى',
    off: (n) => `خصم ${arNum(n)}٪ بالكود`, nooff: 'اطلبها بالكود', scan: 'امسح الرمز واختر تصميمك',
    steps: ['اختر التصميم', 'اكتب التفاصيل', 'أرسلها لكل ضيف باسمه'], by: (n) => `بالتعاون مع ${n}`, num: arNum
  },
  en: {
    head: { wedding: 'Wedding invitations that open like a gift', kids: 'Baby and birthday invitations that open like a gift', grad: 'Graduation and party invitations that open like a gift' },
    sub: 'A digital invitation for every guest by name, with RSVP, maps and music',
    off: (n) => `${n}% off with code`, nooff: 'Order with code', scan: 'Scan to choose your design',
    steps: ['Choose a design', 'Add your details', 'Send each guest their own link'], by: (n) => `In partnership with ${n}`, num: String
  }
};
const THEMES = {
  dark: { bg0: '#110D09', bg1: '#2A2016', text: '#F6EDE0', dim: '#C9B9A2', gold: '#D9B26A', onGold: '#1A140E', line: 'rgba(217,178,106,.38)', glow: 'rgba(217,178,106,.20)', hole: '#110D09' },
  light: { bg0: '#FCF8F1', bg1: '#F1E6D5', text: '#2B2118', dim: '#6E6253', gold: '#B8893A', onGold: '#FFFDF8', line: 'rgba(184,137,58,.5)', glow: 'rgba(217,178,106,.28)', hole: '#FCF8F1' }
};
const KIT_DATE = '2027-05-13';
export const kitLink = (code) => location.origin + '/?ref=' + encodeURIComponent(code) + '&src=kit';

/* ---------- small canvas helpers ---------- */
const loadImg = (src) => new Promise((ok) => { const im = new Image(); im.onload = () => ok(im); im.onerror = () => ok(null); im.src = src; });
function rrect(g, x, y, w, h, r) {
  g.beginPath(); g.moveTo(x + r, y); g.arcTo(x + w, y, x + w, y + h, r); g.arcTo(x + w, y + h, x, y + h, r); g.arcTo(x, y + h, x, y, r); g.arcTo(x, y, x + w, y, r); g.closePath();
}
function wrap(g, text, maxW, maxLines) {
  const words = String(text || '').split(/\s+/).filter(Boolean);
  const lines = [];
  let cur = '';
  for (const w of words) {
    const t = cur ? cur + ' ' + w : w;
    if (!cur || g.measureText(t).width <= maxW) cur = t; else { lines.push(cur); cur = w; }
  }
  if (cur) lines.push(cur);
  return lines.slice(0, maxLines);
}
// largest size (down to min) at which the text fits in maxLines lines of maxW
function fitLines(g, text, weight, fam, size, min, maxW, maxLines) {
  let sz = size;
  for (; sz > min; sz -= 2) {
    g.font = `${weight} ${sz}px ${fam}`;
    const ls = wrap(g, text, maxW, 99);
    if (ls.length <= maxLines && ls.every((l) => g.measureText(l).width <= maxW)) return { sz, lines: ls };
  }
  g.font = `${weight} ${sz}px ${fam}`;
  return { sz, lines: wrap(g, text, maxW, maxLines) };
}
function text(g, t, x, y, { font, color, align = 'center', dir = 'rtl' }) {
  g.font = font; g.fillStyle = color; g.textAlign = align; g.direction = dir; g.fillText(t, x, y);
}
function mark(g, cx, cy, size, color, hole) {
  const s = size * 0.55;
  g.save(); g.translate(cx, cy); g.fillStyle = color;
  g.fillRect(-s / 2, -s / 2, s, s); g.rotate(Math.PI / 4); g.fillRect(-s / 2, -s / 2, s, s);
  g.restore();
  g.beginPath(); g.arc(cx, cy, size * 0.125, 0, Math.PI * 2); g.fillStyle = hole; g.fill();
}
function logo(g, cx, y, size, T) {
  g.font = `700 ${size}px "Aref Ruqaa"`;
  const tw = g.measureText('طلّة').width;
  const total = size * 0.9 + size * 0.28 + tw;
  const right = cx + total / 2;
  mark(g, right - size * 0.45, y - size * 0.32, size * 0.9, T.gold, T.hole);
  text(g, 'طلّة', right - size * 0.9 - size * 0.28, y, { font: `700 ${size}px "Aref Ruqaa"`, color: T.text, align: 'right' });
}
function qrTile(g, link, x, y, size, ink) {
  g.save();
  g.shadowColor = 'rgba(0,0,0,.16)'; g.shadowBlur = size * 0.05; g.shadowOffsetY = size * 0.015;
  g.fillStyle = '#FFFFFF'; rrect(g, x, y, size, size, size * 0.06); g.fill();
  g.restore();
  const m = qrMatrix(link);
  const n = m.length + 6;
  const cell = Math.floor(size / n);
  const off = Math.round((size - cell * m.length) / 2);
  g.fillStyle = ink;
  m.forEach((row, j) => row.forEach((v, i) => { if (v) g.fillRect(x + off + i * cell, y + off + j * cell, cell, cell); }));
}

/* ---------- a real invitation, drawn small: the design's art with sample names in its own text zone ---------- */
const nameSize = (t) => { const L = (t || '').length; return L <= 4 ? 16 : L <= 6 ? 14 : L <= 9 ? 11.5 : L <= 13 ? 9 : 7.5; };
const FOIL = {
  gold: [['#E9C46A', '#FFF1C4', '#B8892E'], ['#7A5A1E', '#B8923E', '#6E4E16']],
  rose: [['#E3A58E', '#FFE6DA', '#B76E5A'], ['#8A4636', '#C07A64', '#7A3B2E']],
  silver: [['#C9CED6', '#FFFFFF', '#8D939C'], ['#4A4F57', '#8D939C', '#3A3F47']]
};
function inviteText(g, d, occ, lang, x, y, w, h) {
  const o = occById(occ);
  const en = lang === 'en';
  const cq = w / 100;
  const a = en ? enOf(o.d1) : o.d1;
  const b = o.two ? (en ? enOf(o.d2) : o.d2) : '';
  const look = d.look || 'classic';
  const fam = en ? 'Cormorant' : d.font === 'naskh' ? 'Amiri' : d.font === 'modern' ? 'Alexandria' : '"Aref Ruqaa"';
  const nw = en ? 'italic 500' : '700';
  const serif = en ? 'Cormorant' : 'Amiri';
  const k = d.font === 'modern' && !en ? 0.8 : 1;
  const dir = en ? 'ltr' : 'rtl';
  const rows = [];
  g.font = look === 'modern' ? `500 ${3.5 * cq}px Alexandria` : `400 ${4.4 * cq}px ${serif}`;
  wrap(g, en ? o.lineEn : o.line, w * 0.8, 2).forEach((l) => rows.push({ t: l, font: g.font, color: d.soft, sz: 4.4 * cq, lh: 1.5 }));
  rows.push({ t: a, font: `${nw} ${nameSize(a) * cq * k}px ${fam}`, foil: true, sz: nameSize(a) * cq * k, lh: 1.25 });
  if (b) {
    rows.push({ t: en ? '&' : 'و', font: `${nw} ${7 * cq}px ${fam}`, foil: true, sz: 7 * cq, lh: 1.0 });
    rows.push({ t: b, font: `${nw} ${nameSize(b) * cq * k}px ${fam}`, foil: true, sz: nameSize(b) * cq * k, lh: 1.25 });
  }
  if (look === 'bigdate') rows.push({ big: dateParts(KIT_DATE, lang), sz: 15 * cq, lh: 1.3, mt: 2.6 * cq });
  else rows.push({ t: fmtDate(KIT_DATE, lang), font: look === 'modern' ? `600 ${3.6 * cq}px Alexandria` : `400 ${4.6 * cq}px ${serif}`, color: d.ink, sz: 4.6 * cq, lh: 1.5, mt: 2.4 * cq });
  rows.push({ t: fmtTime('20:00', lang), font: look === 'modern' ? `400 ${3.3 * cq}px Alexandria` : `400 ${4 * cq}px ${serif}`, color: d.soft, sz: 4 * cq, lh: 1.5 });
  const total = rows.reduce((t, r) => t + (r.mt || 0) + r.sz * r.lh, 0);
  const top = y + (h * d.zone[0]) / 100;
  const zh = (h * (d.zone[1] - d.zone[0])) / 100;
  const ed = look === 'editorial';
  const ax = ed ? (en ? x + w * 0.11 : x + w * 0.89) : x + w / 2;
  const align = ed ? (en ? 'left' : 'right') : 'center';
  const tone = d.tone === 'dark' ? 0 : 1;
  let cur = top + Math.max(0, (zh - total) / 2);
  for (const r of rows) {
    cur += r.mt || 0;
    const base = cur + r.sz * r.lh * 0.74;
    if (r.big) {
      const cx = x + w / 2;
      g.fillStyle = d.ink; g.strokeStyle = d.ink; g.lineWidth = Math.max(1, 0.35 * cq);
      g.font = `700 ${15 * cq}px ${serif}`; g.direction = dir; g.textAlign = 'center';
      const dw = g.measureText(r.big.day).width + 6 * cq;
      g.fillText(r.big.day, cx, base);
      g.beginPath(); g.moveTo(cx - dw / 2, base - 12 * cq); g.lineTo(cx - dw / 2, base + 2 * cq); g.moveTo(cx + dw / 2, base - 12 * cq); g.lineTo(cx + dw / 2, base + 2 * cq); g.stroke();
      g.font = `400 ${4 * cq}px ${serif}`;
      const [first, second] = en ? [r.big.wd, r.big.my] : [r.big.my, r.big.wd];
      g.textAlign = 'right'; g.fillText(first, cx - dw / 2 - 3.4 * cq, base - 4.5 * cq);
      g.textAlign = 'left'; g.fillText(second, cx + dw / 2 + 3.4 * cq, base - 4.5 * cq);
    } else if (r.foil) {
      g.font = r.font; g.direction = dir; g.textAlign = align;
      const f = FOIL[d.foil];
      if (f) {
        const [c0, c1, c2] = f[tone];
        const gr = g.createLinearGradient(0, base - r.sz * 0.9, 0, base + r.sz * 0.2);
        gr.addColorStop(0, c0); gr.addColorStop(0.45, c1); gr.addColorStop(1, c2);
        g.fillStyle = gr;
      } else g.fillStyle = d.ink;
      if (tone === 0) { g.save(); g.shadowColor = 'rgba(0,0,0,.35)'; g.shadowBlur = cq * 2; g.shadowOffsetY = cq * 0.4; g.fillText(r.t, ax, base); g.restore(); } else g.fillText(r.t, ax, base);
    } else {
      text(g, r.t, ax, base, { font: r.font, color: r.color, align, dir });
    }
    cur += r.sz * r.lh;
  }
}
function invite(g, d, occ, lang, img, cx, cy, w, rot, T) {
  const h = (w * 16) / 9;
  g.save();
  g.translate(cx, cy); g.rotate(rot);
  g.save();
  g.shadowColor = 'rgba(0,0,0,.42)'; g.shadowBlur = w * 0.09; g.shadowOffsetY = w * 0.035;
  rrect(g, -w / 2, -h / 2, w, h, w * 0.05); g.fillStyle = d.base || '#222'; g.fill();
  g.restore();
  g.save();
  rrect(g, -w / 2, -h / 2, w, h, w * 0.05); g.clip();
  if (img) g.drawImage(img, -w / 2, -h / 2, w, h);
  inviteText(g, d, occ, lang, -w / 2, -h / 2, w, h);
  g.restore();
  g.strokeStyle = T.line; g.lineWidth = 2; rrect(g, -w / 2, -h / 2, w, h, w * 0.05); g.stroke();
  g.restore();
}

async function fontsReady() {
  const specs = ['700 40px "Aref Ruqaa"', '400 40px Amiri', '700 40px Amiri', '400 40px Alexandria', '600 40px Alexandria', '800 40px Alexandria', 'italic 500 40px Cormorant'];
  try { await Promise.all(specs.map((f) => document.fonts.load(f))); } catch (e) { /* system fonts will do */ }
}

export function kitDesigns(set, lang) {
  const s = KIT_SETS.find((x) => x.id === set) || KIT_SETS[0];
  return s.pick[lang].map((id) => {
    const d = designById(id);
    return { d, occ: d.occ.find((x) => s.occ.includes(x)) || d.occ[0] };
  });
}

/* ---------- the three layouts ---------- */
export async function drawKit(cv, o) {
  const F = KIT_FORMATS.find((x) => x.id === o.kind) || KIT_FORMATS[0];
  const T = THEMES[o.theme] || THEMES.dark;
  const cp = COPY[o.lang] || COPY.eg;
  const en = o.lang === 'en';
  const dir = en ? 'ltr' : 'rtl';
  const L = en ? 'en' : 'ar';
  await fontsReady();
  const ds = kitDesigns(o.set, o.lang);
  const imgs = await Promise.all(ds.map((x) => loadImg(artOf(x.d))));
  cv.width = F.w; cv.height = F.h;
  const g = cv.getContext('2d');
  const Wd = F.w, Ht = F.h, cx = Wd / 2;
  // background: a soft vertical wash and a warm glow behind the invitations
  const bg = g.createLinearGradient(0, 0, 0, Ht);
  bg.addColorStop(0, T.bg0); bg.addColorStop(0.55, T.bg1); bg.addColorStop(1, T.bg0);
  g.fillStyle = bg; g.fillRect(0, 0, Wd, Ht);
  const fanY = { story: 1010, post: 700, flyer: 862 }[F.id];
  const rg = g.createRadialGradient(cx, fanY, 10, cx, fanY, Wd * 0.62);
  rg.addColorStop(0, T.glow); rg.addColorStop(1, 'rgba(0,0,0,0)');
  g.fillStyle = rg; g.fillRect(0, 0, Wd, Ht);
  // fine gold frame
  const inset = F.id === 'flyer' ? 40 : 36;
  g.strokeStyle = T.line; g.lineWidth = 2; rrect(g, inset, inset, Wd - inset * 2, Ht - inset * 2, 26); g.stroke();
  g.lineWidth = 1; rrect(g, inset + 10, inset + 10, Wd - inset * 2 - 20, Ht - inset * 2 - 20, 20); g.stroke();

  const code = String(o.code || '').toUpperCase();
  const offer = o.disc > 0 ? cp.off(o.disc) : cp.nooff;
  const url = location.host + '/?ref=' + code;
  const by = o.showName && (o.name || '').trim() ? cp.by(o.name.trim()) : '';

  const headBlock = (y, size, min, maxW) => {
    const r = fitLines(g, cp.head[o.set] || cp.head.wedding, 700, en ? 'Cormorant' : '"Aref Ruqaa"', size, min, maxW, 2);
    r.lines.forEach((l, i) => text(g, l, cx, y + i * r.sz * 1.22, { font: `${en ? 'italic 600' : '700'} ${r.sz}px ${en ? 'Cormorant' : '"Aref Ruqaa"'}`, color: T.text, dir }));
    return y + (r.lines.length - 1) * r.sz * 1.22;
  };
  const subBlock = (y, size, maxW) => {
    g.font = `400 ${size}px Alexandria`;
    // one line when it fits, otherwise break after the first comma so the two lines read as phrases
    let ls = [cp.sub];
    if (g.measureText(cp.sub).width > maxW) {
      const i = cp.sub.search(/[،,] /);
      ls = i > 0 ? [cp.sub.slice(0, i + 1), cp.sub.slice(i + 2)] : [];
      if (!ls.length || ls.some((l) => g.measureText(l).width > maxW)) ls = wrap(g, cp.sub, maxW, 2);
    }
    ls.forEach((l, i) => text(g, l, cx, y + i * size * 1.5, { font: `400 ${size}px Alexandria`, color: T.dim, dir }));
    return y + (ls.length - 1) * size * 1.5;
  };
  const fan = (y, wc, ws, dx) => {
    const order = [[1, -1], [2, 1], [0, 0]];
    for (const [i, side] of order) {
      const x = ds[i];
      if (!x) continue;
      const w = side ? ws : wc;
      invite(g, x.d, x.occ, L, imgs[i], cx + side * dx, y + (side ? 34 : 0), w, side * 0.14, T);
    }
  };
  const pill = (y, w, h) => {
    g.save(); g.shadowColor = 'rgba(0,0,0,.25)'; g.shadowBlur = 24; g.shadowOffsetY = 8;
    rrect(g, cx - w / 2, y, w, h, h * 0.22); g.fillStyle = T.gold; g.fill(); g.restore();
    text(g, offer, cx, y + h * 0.38, { font: `600 ${h * 0.2}px Alexandria`, color: T.onGold, dir });
    text(g, code, cx, y + h * 0.8, { font: `800 ${h * 0.34}px Alexandria`, color: T.onGold, dir: 'ltr' });
  };

  if (F.id === 'story') {
    logo(g, cx, 170, 64, T);
    const hy = headBlock(330, 92, 60, 900);
    subBlock(hy + 92, 34, 860);
    fan(fanY, 380, 318, 292);
    pill(1470, 720, 200);
    if (by) text(g, by, cx, 1740, { font: `500 34px Alexandria`, color: T.text, dir });
    text(g, url, cx, by ? 1800 : 1760, { font: '400 30px Alexandria', color: T.dim, dir: 'ltr' });
  } else if (F.id === 'post') {
    logo(g, cx, 122, 54, T);
    const hy = headBlock(232, 76, 50, 940);
    subBlock(hy + 64, 28, 880);
    fan(fanY + 18, 286, 238, 236);
    pill(1036, 600, 160);
    if (by) text(g, by, cx, 1244, { font: `500 28px Alexandria`, color: T.text, dir });
    text(g, url, cx, by ? 1290 : 1262, { font: '400 26px Alexandria', color: T.dim, dir: 'ltr' });
  } else {
    logo(g, cx, 146, 66, T);
    const hy = headBlock(316, 96, 64, 1060);
    subBlock(hy + 86, 34, 1000);
    fan(fanY, 360, 300, 320);
    // three steps
    const sy = 1268;
    cp.steps.forEach((s, i) => {
      const x = en ? cx + (i - 1) * 360 : cx - (i - 1) * 360;
      g.beginPath(); g.arc(x, sy, 32, 0, Math.PI * 2); g.strokeStyle = T.gold; g.lineWidth = 3; g.stroke();
      text(g, cp.num(i + 1), x, sy + 13, { font: '700 36px Alexandria', color: T.gold, dir });
      text(g, s, x, sy + 82, { font: '500 30px Alexandria', color: T.text, dir });
    });
    // the box with the QR, the offer and the link
    const bx = 100, by0 = 1392, bw = Wd - 200, bh = 236;
    rrect(g, bx, by0, bw, bh, 28); g.fillStyle = T.glow; g.fill(); g.strokeStyle = T.line; g.lineWidth = 2; g.stroke();
    const qs = 196;
    const qx = en ? bx + bw - 20 - qs : bx + 20;
    qrTile(g, kitLink(code), qx, by0 + 20, qs, '#17120D');
    const tx = en ? bx + 40 : bx + bw - 40;
    const al = en ? 'left' : 'right';
    text(g, offer, tx, by0 + 60, { font: '600 36px Alexandria', color: T.text, align: al, dir });
    text(g, code, tx, by0 + 130, { font: '800 64px Alexandria', color: T.gold, align: al, dir: 'ltr' });
    text(g, cp.scan, tx, by0 + 178, { font: '500 28px Alexandria', color: T.dim, align: al, dir });
    text(g, url, tx, by0 + 214, { font: '400 24px Alexandria', color: T.dim, align: al, dir: 'ltr' });
    if (by) text(g, by, cx, 1678, { font: '500 28px Alexandria', color: T.dim, dir });
  }
}

/* ---------- the window ---------- */
export function PromoKit({ p, onClose, show, admin = false }) {
  const [kind, setKind] = useState('story');
  const [lang, setLang] = useState('eg');
  const [set, setSet] = useState('wedding');
  const [theme, setTheme] = useState('');
  const [showName, setShowName] = useState(true);
  const [img, setImg] = useState('');
  const cv = useRef(null);
  if (!cv.current && typeof document !== 'undefined') cv.current = document.createElement('canvas');
  const th = theme || (kind === 'flyer' ? 'light' : 'dark');
  useEffect(() => {
    let live = true;
    setImg('');
    const tm = setTimeout(async () => {
      try { await drawKit(cv.current, { kind, lang, set, theme: th, name: p.name, code: p.code, disc: Number(p.disc) || 0, showName }); if (live) setImg(cv.current.toDataURL('image/png')); } catch (e) { if (live) setImg(''); }
    }, 60);
    return () => { live = false; clearTimeout(tm); };
  }, [kind, lang, set, th, showName, p.code, p.name, p.disc]);
  const F = KIT_FORMATS.find((x) => x.id === kind);
  const fname = `talla-${p.code}-${kind}.png`;
  const blob = () => new Promise((ok) => { try { cv.current.toBlob((b) => ok(b), 'image/png'); } catch (e) { ok(null); } });
  const save = async () => {
    const b = await blob();
    if (!b) { show('مقدرناش نعمل الصورة. جرّب تاني.'); return; }
    const a = document.createElement('a'); a.href = URL.createObjectURL(b); a.download = fname; document.body.appendChild(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(a.href), 4000);
  };
  const canShare = typeof navigator !== 'undefined' && !!navigator.canShare && (() => { try { return navigator.canShare({ files: [new File([new Blob(['x'])], 'x.png', { type: 'image/png' })] }); } catch (e) { return false; } })();
  const share = async () => {
    const b = await blob();
    if (!b) { show('مقدرناش نعمل الصورة. جرّب تاني.'); return; }
    try { await navigator.share({ files: [new File([b], fname, { type: 'image/png' })] }); } catch (e) { if (e && e.name !== 'AbortError') save(); }
  };
  const chips = (label, opts, val, set_) => (
    <div className="pk-row"><span className="pk-lbl">{label}</span><div className="chips" role="group" aria-label={label}>{opts.map(([k, l]) => <button key={k} type="button" className="chip" aria-pressed={val === k} onClick={() => set_(k)}>{l}</button>)}</div></div>
  );
  return (
    <Modal title={admin ? 'مواد دعاية لـ' + p.name : 'مواد دعاية جاهزة باسمك'} onClose={onClose} wide>
      <div className="pk">
        <div className="pk-opts">
          {chips('الشكل', KIT_FORMATS.map((x) => [x.id, x.ar]), kind, setKind)}
          {chips('اللهجة', KIT_DIALECTS, lang, setLang)}
          {chips('المناسبات', KIT_SETS.map((x) => [x.id, x.ar]), set, setSet)}
          {chips('الألوان', [['dark', 'غامق'], ['light', 'فاتح']], th, setTheme)}
          <label className="pk-chk"><input type="checkbox" checked={showName} onChange={(e) => setShowName(e.target.checked)} />{admin ? 'اسم الشريك على التصميم' : 'اسمك على التصميم'}</label>
          <p className="dim ak-hint">{F.note}{Number(p.disc) > 0 ? '' : ' الكود من غير خصم للعميل، فمكتوب عليه «اطلبها بالكود».'}</p>
          <div className="chips pk-acts">
            <button type="button" className="btn btn--gold btn--sm" disabled={!img} onClick={save}><Icon n="photo" size={16} />نزّل الصورة</button>
            {canShare && <button type="button" className="btn btn--ghost btn--sm" disabled={!img} onClick={share}><Icon n="send" size={16} />شاركها</button>}
            {kind === 'flyer' && <button type="button" className="btn btn--ghost btn--sm" disabled={!img} onClick={() => window.print()}><Icon n="card" size={16} />اطبع أو احفظ PDF</button>}
          </div>
        </div>
        <div className={'pk-pv pk-pv--' + kind}>{img ? <img src={img} alt={'شكل ال' + F.ar} /> : <span className="dim">بنجهّز التصميم…</span>}</div>
      </div>
      {img && kind === 'flyer' && createPortal(<div className="pk-print" aria-hidden="true"><img src={img} alt="" /></div>, document.body)}
    </Modal>
  );
}
