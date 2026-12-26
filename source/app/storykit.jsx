/* The host's own invitation as a picture to post: a 1080x1920 story or WhatsApp status and a 1080x1350 post.
   It draws the real design with the real names, date, time and venue, either the full invitation or "Save the date",
   with an optional QR to the invitation link (counted as its own source) and a small Talla credit.
   Everything is drawn on a canvas in the browser; nothing is uploaded. */
import React, { useEffect, useRef, useState } from 'react';
import { Icon, wa, copyText } from './components.jsx';
import { designById, occById, artOf, dateParts, fmtDate, fmtTime, styleOf } from './designs.js';
import { inviteUrl } from './store.js';
import { qrMatrix } from './qr.js';
import { enOf, t } from './i18n.js';

export const PIC_FORMATS = [
  { id: 'story', ar: 'ستوري وحالة', w: 1080, h: 1920 },
  { id: 'post', ar: 'بوست', w: 1080, h: 1350 }
];
export const COPY = {
  eg: { std: 'احفظوا الميعاد', invite: 'يسعدنا حضوركم', scan: 'امسح الكود وافتح الدعوة', made: 'اتعملت بحب على طلّة' },
  gulf: { std: 'احفظوا الموعد', invite: 'يسعدنا حضوركم', scan: 'امسح الرمز وافتح الدعوة', made: 'صُممت بحب على طلّة' },
  en: { std: 'Save the date', invite: 'You are invited', scan: 'Scan to open the invitation', made: 'Made with love on Talla' }
};
export const isGulfDesign = (d) => ['sa', 'kw', 'ae', 'gulf'].includes(styleOf(d));

/* ---------- canvas helpers ---------- */
const imgCache = new Map();
export const loadImg = (src) => {
  if (!imgCache.has(src)) imgCache.set(src, new Promise((ok) => { const im = new Image(); im.onload = () => ok(im); im.onerror = () => { imgCache.delete(src); ok(null); }; im.src = src; }));
  return imgCache.get(src);
};
export function rrect(g, x, y, w, h, r) {
  g.beginPath(); g.moveTo(x + r, y); g.arcTo(x + w, y, x + w, y + h, r); g.arcTo(x + w, y + h, x, y + h, r); g.arcTo(x, y + h, x, y, r); g.arcTo(x, y, x + w, y, r); g.closePath();
}
export function wrap(g, text, maxW) {
  const words = String(text || '').split(/\s+/).filter(Boolean);
  const lines = [];
  let cur = '';
  for (const w of words) {
    const t = cur ? cur + ' ' + w : w;
    if (!cur || g.measureText(t).width <= maxW) cur = t; else { lines.push(cur); cur = w; }
  }
  if (cur) lines.push(cur);
  return lines;
}
// the same lines at the narrowest width that still fits them, as CSS text-wrap: balance does
function balanced(g, text, maxW) {
  const lines = wrap(g, text, maxW);
  let lo = maxW / 3; let hi = maxW;
  if (lines.length < 2) return lines;
  for (let i = 0; i < 12; i++) { const mid = (lo + hi) / 2; if (wrap(g, text, mid).length > lines.length) lo = mid; else hi = mid; }
  return wrap(g, text, hi);
}
export const spacing = (g, v) => { if ('letterSpacing' in g) g.letterSpacing = v; };
export async function fontsReady() {
  const specs = ['700 40px "Aref Ruqaa"', '400 40px Amiri', '700 40px Amiri', '400 40px Alexandria', '500 40px Alexandria', '600 40px Alexandria', '700 40px Alexandria', 'italic 500 40px Cormorant', '600 40px Cormorant'];
  try { await Promise.all(specs.map((f) => document.fonts.load(f))); } catch (e) { /* system fonts will do */ }
}

// the foil texture the invitation page uses for names, toned down on light cards the way the page's CSS filter does
const foilCache = new Map();
export async function foilCanvas(kind, tone) {
  const k = kind + tone;
  if (foilCache.has(k)) return foilCache.get(k);
  const im = await loadImg(`/assets/art/foil-${kind}.jpg`);
  let c = null;
  if (im) {
    c = document.createElement('canvas');
    c.width = im.naturalWidth; c.height = im.naturalHeight;
    const cg = c.getContext('2d');
    cg.drawImage(im, 0, 0);
    if (tone === 'light') {
      try {
        const px = cg.getImageData(0, 0, c.width, c.height);
        const d = px.data;
        for (let i = 0; i < d.length; i += 4) {
          let r = d[i] * 0.7, gg = d[i + 1] * 0.7, b = d[i + 2] * 0.7;
          const l = 0.2126 * r + 0.7152 * gg + 0.0722 * b;
          r = l + (r - l) * 1.35; gg = l + (gg - l) * 1.35; b = l + (b - l) * 1.35;
          d[i] = (r - 128) * 1.1 + 128; d[i + 1] = (gg - 128) * 1.1 + 128; d[i + 2] = (b - 128) * 1.1 + 128;
        }
        cg.putImageData(px, 0, 0);
      } catch (e) { /* keep it as it is */ }
    }
  }
  foilCache.set(k, c);
  return c;
}
export const FOIL_FALLBACK = { gold: ['#E9C46A', '#FFF1C4', '#B8892E'], rose: ['#E3A58E', '#FFE6DA', '#B76E5A'], silver: ['#C9CED6', '#FFFFFF', '#8D939C'] };

/* ---------- the invitation itself, as the guest page lays it out ---------- */
const nameSize = (t) => { const L = (t || '').length; return L <= 4 ? 16 : L <= 6 ? 14 : L <= 9 ? 11.5 : L <= 13 ? 9 : 7.5; };

export async function drawCard(g, d, o, x, y, w, h, radius) {
  const art = await loadImg(artOf(d));
  g.save();
  rrect(g, x, y, w, h, radius); g.clip();
  g.fillStyle = d.base || '#222'; g.fillRect(x, y, w, h);
  if (art) g.drawImage(art, x, y, w, h);
  await cardText(g, d, o, x, y, w, h);
  g.restore();
}

async function cardText(g, d, o, x, y, w, h) {
  const en = o.lang === 'en';
  const occ = occById(o.occ);
  const hide = !!o.hideBride && occ.two;
  const d1 = en ? enOf(occ.d1) : occ.d1;
  const d2 = en ? enOf(occ.d2) : occ.d2;
  const a = hide ? ((o.n2 || '').trim() || d2) : (o.n1 || '').trim() || d1;
  const b = (o.n2 || '').trim() || d2 || '';
  const two = occ.two && !hide && !!b;
  const line = o.line || (hide ? (en ? 'invite you to celebrate the wedding of' : 'يتشرّفون بدعوتكم لحفل زفاف') : en ? occ.lineEn : occ.line);
  const k0 = d.ts || 1;                  // some designs set all their text a little smaller, about its own middle
  const cq = (w / 100) * k0;
  const look = d.look || 'classic';
  const f = o.font || d.font || '';
  const dir = en ? 'ltr' : 'rtl';
  const serif = en ? 'Cormorant' : 'Amiri';
  const dark = d.tone === 'dark';
  // fonts for the names, as the page's CSS picks them
  let nf;
  if (f === 'naskh') nf = { fam: 'Amiri', wt: (en ? 'italic ' : '') + '700', lh: 1.35, k: 1, ls: en ? '0.02em' : '0px' };
  else if (f === 'modern') nf = { fam: 'Alexandria', wt: (en ? 'italic ' : '') + '700', lh: 1.3, k: 0.8, ls: '-0.01em' };
  else if (en) nf = { fam: 'Cormorant', wt: 'italic 500', lh: 1.18, k: 1, ls: '0.02em' };
  else nf = { fam: '"Aref Ruqaa"', wt: '700', lh: 1.18, k: 1, ls: '0px' };
  const ed = look === 'editorial';
  const modern = look === 'modern';
  const side = ed ? 11 : d.pad || 8;
  const bw = (w - (2 * w * side) / 100 - w * 0.06) * k0;
  const bx = x + (w - bw) / 2;
  const ax = ed ? (en ? bx : bx + bw) : bx + bw / 2;
  const align = ed ? (en ? 'left' : 'right') : 'center';
  const gap = 0.4 * cq;
  const rows = [];
  // the line above the names
  const lf = modern ? `500 ${3.5 * cq}px Alexandria` : `400 ${4.4 * cq}px ${serif}`;
  g.font = lf; spacing(g, modern ? '0.04em' : '0px');
  (d.bal ? balanced : wrap)(g, line, ed ? bw * 0.8 : bw).forEach((t, i) => rows.push({ t, font: lf, ls: modern ? '0.04em' : '0px', color: d.soft, sz: (modern ? 3.5 : 4.4) * cq, lh: 1.5, kind: 'line', cont: i > 0 }));
  const nameRow = (t) => {
    let sz = nameSize(t) * cq * nf.k;
    g.font = `${nf.wt} ${sz}px ${nf.fam}`; spacing(g, nf.ls);
    const pad = ed ? 0 : 2 * cq;
    while (sz > 4 * cq && g.measureText(t).width > bw - pad * 2) { sz -= cq * 0.25; g.font = `${nf.wt} ${sz}px ${nf.fam}`; }
    return { t, font: `${nf.wt} ${sz}px ${nf.fam}`, ls: nf.ls, foil: true, sz, lh: nf.lh, kind: 'name' };
  };
  rows.push(nameRow(a));
  if (two) {
    rows.push({ t: en ? '&' : 'و', font: `${nf.wt} ${7 * cq}px ${nf.fam}`, ls: '0px', foil: true, sz: 7 * cq, lh: 1, mt: -1 * cq, mb: -1 * cq, kind: 'amp' });
    rows.push(nameRow(b));
  }
  if (o.date) {
    if (look === 'bigdate') rows.push({ big: dateParts(o.date, en ? 'en' : 'ar'), sz: 15 * cq, lh: 1, mt: 2.6 * cq, mb: 0.6 * cq, kind: 'big' });
    else if (modern) rows.push({ t: fmtDate(o.date, en ? 'en' : 'ar'), font: `600 ${3.6 * cq}px Alexandria`, ls: '0.03em', color: d.ink, sz: 3.6 * cq, lh: 1.5, mt: 3 * cq, padV: 1.2 * cq, rule: 'block', kind: 'date' });
    else rows.push({ t: fmtDate(o.date, en ? 'en' : 'ar'), font: `400 ${4.6 * cq}px ${serif}`, ls: '0px', color: d.ink, sz: 4.6 * cq, lh: 1.5, mt: (ed ? 3.4 : 2.4) * cq, rule: ed ? 'start' : '', kind: 'date' });
  }
  if (o.time) rows.push({ t: fmtTime(o.time, en ? 'en' : 'ar'), font: modern ? `400 ${3.3 * cq}px Alexandria` : `400 ${4 * cq}px ${serif}`, ls: '0px', color: d.soft, sz: (modern ? 3.3 : 4) * cq, lh: 1.5, kind: 'time' });
  if (o.venue) {
    const vf = modern ? `400 ${3.3 * cq}px Alexandria` : `400 ${3.8 * cq}px ${serif}`;
    g.font = vf; spacing(g, '0px');
    wrap(g, o.venue, bw).slice(0, 2).forEach((t, i) => rows.push({ t, font: vf, ls: '0px', color: d.soft, sz: (modern ? 3.3 : 3.8) * cq, lh: 1.5, mt: i ? 0 : 1 * cq, kind: 'venue', cont: i > 0 }));
  }
  const rowH = (r) => (r.mt || 0) + (r.mb || 0) + r.sz * r.lh + (r.padV || 0) * 2;
  const total = rows.reduce((t, r, i) => t + rowH(r) + (i && !r.cont ? gap : 0), 0);
  const top = y + (h * d.zone[0]) / 100;
  const zh = (h * (d.zone[1] - d.zone[0])) / 100;
  let cur = top + (zh - total) / 2;
  const foilC = d.foil && d.foil !== 'none' ? await foilCanvas(d.foil, dark ? 'dark' : 'light') : null;
  g.direction = dir;
  g.textBaseline = 'middle';
  rows.forEach((r, i) => {
    if (i && !r.cont) cur += gap;
    cur += r.mt || 0;
    const mid = cur + (r.padV || 0) + (r.sz * r.lh) / 2;
    if (r.big) {
      g.fillStyle = d.ink; g.strokeStyle = d.ink; g.lineWidth = Math.max(1, 0.35 * cq);
      spacing(g, '0px');
      g.font = `700 ${15 * cq}px ${serif}`;
      const dw = g.measureText(r.big.day).width + 6 * cq + 0.7 * cq;
      g.font = `400 ${4 * cq}px ${serif}`;
      const [rt, lt] = en ? [r.big.my, r.big.wd] : [r.big.wd, r.big.my];
      const rw = Math.max(18 * cq, g.measureText(rt).width);
      const lw = Math.max(18 * cq, g.measureText(lt).width);
      const totalW = lw + dw + rw + 6.8 * cq;
      const left = x + w / 2 - totalW / 2;
      const dl = left + lw + 3.4 * cq;
      const dcx = dl + dw / 2;
      g.textAlign = 'left'; g.fillText(rt, dl + dw + 3.4 * cq, mid);
      g.textAlign = 'right'; g.fillText(lt, dl - 3.4 * cq, mid);
      g.font = `700 ${15 * cq}px ${serif}`; g.textAlign = 'center';
      g.fillText(r.big.day, dcx, mid);
      const bh = 15 * cq;
      g.beginPath(); g.moveTo(dl + 0.175 * cq, mid - bh / 2); g.lineTo(dl + 0.175 * cq, mid + bh / 2); g.moveTo(dl + dw - 0.175 * cq, mid - bh / 2); g.lineTo(dl + dw - 0.175 * cq, mid + bh / 2); g.stroke();
    } else if (r.foil) {
      g.font = r.font; spacing(g, r.ls); g.textAlign = align;
      const tx = ax;
      let fill = d.ink;
      if (foilC && typeof g.createPattern === 'function') {
        const pat = g.createPattern(foilC, 'repeat');
        const s = (60 * cq) / foilC.width;
        if (pat && pat.setTransform && typeof DOMMatrix !== 'undefined') { pat.setTransform(new DOMMatrix().translateSelf(x + w / 2 - 30 * cq, y + h / 2 - (foilC.height * s) / 2).scaleSelf(s, s)); fill = pat; } else if (FOIL_FALLBACK[d.foil]) {
          const gr = g.createLinearGradient(0, mid - r.sz * 0.6, 0, mid + r.sz * 0.5);
          const [c0, c1, c2] = FOIL_FALLBACK[d.foil]; gr.addColorStop(0, c0); gr.addColorStop(0.45, c1); gr.addColorStop(1, c2); fill = gr;
        }
      }
      if (fill !== d.ink) {
        // a thin light edge below and a soft shadow, like the page's drop-shadows
        g.save(); g.fillStyle = dark ? 'rgba(255,255,255,.28)' : 'rgba(255,255,255,.55)'; g.fillText(r.t, tx, mid + (dark ? 0.25 : 0.2) * cq); g.restore();
        g.save(); g.shadowColor = dark ? 'rgba(40,20,0,.45)' : 'rgba(60,30,0,.3)'; g.shadowBlur = (dark ? 0.6 : 0.45) * cq * 2; g.shadowOffsetY = (dark ? 0.5 : 0.35) * cq; g.fillStyle = fill; g.fillText(r.t, tx, mid); g.restore();
      } else {
        g.save(); if (dark) { g.shadowColor = 'rgba(0,0,0,.45)'; g.shadowBlur = 3 * cq; g.shadowOffsetY = 0.6 * cq; } g.fillStyle = d.ink; g.fillText(r.t, tx, mid); g.restore();
      }
    } else {
      g.font = r.font; spacing(g, r.ls); g.textAlign = align; g.fillStyle = r.color;
      if (r.rule === 'start') {
        g.fillText(r.t, en ? ax + 3.6 * cq : ax - 3.6 * cq, mid);
        g.fillRect(en ? ax : ax - 0.6 * cq, mid - r.sz * 0.75, 0.6 * cq, r.sz * 1.5);
      } else if (r.rule === 'block') {
        g.fillText(r.t, ax, mid);
        const tw = g.measureText(r.t).width + 8 * cq;
        const lx = ed ? (en ? ax : ax - tw) : ax - tw / 2;
        g.fillRect(lx, cur, tw, 0.3 * cq);
        g.fillRect(lx, cur + r.sz * r.lh + r.padV * 2 - 0.3 * cq, tw, 0.3 * cq);
      } else g.fillText(r.t, ax, mid);
    }
    cur += r.sz * r.lh + (r.padV || 0) * 2 + (r.mb || 0);
  });
  spacing(g, '0px');
  g.textBaseline = 'alphabetic';
}

/* ---------- the picture around it ---------- */
export function blurredBackdrop(g, art, W, H, base) {
  g.fillStyle = base || '#1A1410'; g.fillRect(0, 0, W, H);
  if (!art) return;
  // shrink the art to a few pixels, then grow it back in steps: a soft blur that works in every browser
  let src = art; let sw = 18; let sh = 32;
  const steps = [[18, 32], [72, 128], [288, 512]];
  for (const [w_, h_] of steps) {
    const c = document.createElement('canvas'); c.width = w_; c.height = h_;
    const cg = c.getContext('2d'); cg.imageSmoothingEnabled = true; cg.imageSmoothingQuality = 'high';
    cg.drawImage(src, 0, 0, w_, h_);
    src = c; sw = w_; sh = h_;
  }
  const s = Math.max(W / sw, H / sh);
  g.imageSmoothingEnabled = true; g.imageSmoothingQuality = 'high';
  g.drawImage(src, (W - sw * s) / 2, (H - sh * s) / 2, sw * s, sh * s);
}
function qrTile(g, link, x, y, size) {
  g.save();
  g.shadowColor = 'rgba(0,0,0,.22)'; g.shadowBlur = size * 0.08; g.shadowOffsetY = size * 0.02;
  g.fillStyle = '#FFFFFF'; rrect(g, x, y, size, size, size * 0.08); g.fill();
  g.restore();
  const m = qrMatrix(link);
  const n = m.length + 6;
  const cell = Math.floor(size / n);
  const off = Math.round((size - cell * m.length) / 2);
  g.fillStyle = '#16110D';
  m.forEach((row, j) => row.forEach((v, i) => { if (v) g.fillRect(x + off + i * cell, y + off + j * cell, cell, cell); }));
}
export function mark(g, cx, cy, size, color, hole) {
  const s = size * 0.55;
  g.save(); g.translate(cx, cy); g.fillStyle = color;
  g.fillRect(-s / 2, -s / 2, s, s); g.rotate(Math.PI / 4); g.fillRect(-s / 2, -s / 2, s, s);
  g.restore();
  g.beginPath(); g.arc(cx, cy, size * 0.125, 0, Math.PI * 2); g.fillStyle = hole; g.fill();
}
export function credit(g, text, cx, y, T, en) {
  g.font = `500 26px Alexandria`; spacing(g, '0px');
  g.direction = en ? 'ltr' : 'rtl';
  const tw = g.measureText(text).width;
  const ms = 26;
  const total = tw + ms + 12;
  const left = cx - total / 2;
  g.globalAlpha = 0.85;
  if (en) { mark(g, left + ms / 2, y - 9, ms, T.gold, T.hole); g.textAlign = 'left'; g.fillStyle = T.text; g.fillText(text, left + ms + 12, y); } else { mark(g, left + total - ms / 2, y - 9, ms, T.gold, T.hole); g.textAlign = 'right'; g.fillStyle = T.text; g.fillText(text, left + total - ms - 12, y); }
  g.globalAlpha = 1;
}
const short = (u) => String(u || '').replace(/^https?:\/\//, '').replace(/\?.*$/, '');

export function picLink(inv, mode) {
  const base = inv.sid ? inviteUrl(inv, null, 'st') : `${location.origin}/i?demo=${encodeURIComponent(inv.design)}&occ=${encodeURIComponent(inv.occ)}`;
  return mode === 'std' ? base + (base.includes('?') ? '&' : '?') + 'std=1' : base;
}

/* o: { kind, mode: 'invite'|'std', lang: 'ar'|'en', qr, brand } */
export async function drawPic(cv, inv, o) {
  const F = PIC_FORMATS.find((x) => x.id === o.kind) || PIC_FORMATS[0];
  const d = designById(inv.design);
  const en = o.lang === 'en';
  const cp = en ? COPY.en : isGulfDesign(d) ? COPY.gulf : COPY.eg;
  const dir = en ? 'ltr' : 'rtl';
  await fontsReady();
  const art = await loadImg(artOf(d));
  cv.width = F.w; cv.height = F.h;
  const g = cv.getContext('2d');
  const Wd = F.w, Ht = F.h, cx = Wd / 2;
  const darkTone = d.tone === 'dark';
  const T = darkTone ? { text: '#FFF6E8', dim: 'rgba(255,246,232,.78)', gold: '#E2BE73', hole: '#1A1410', veil: ['rgba(10,6,4,.55)', 'rgba(10,6,4,.30)', 'rgba(10,6,4,.62)'] }
    : { text: d.ink, dim: d.soft, gold: '#B8893A', hole: '#FFFDF8', veil: ['rgba(255,252,246,.62)', 'rgba(255,252,246,.40)', 'rgba(255,252,246,.66)'] };
  blurredBackdrop(g, art, Wd, Ht, d.base);
  const vg = g.createLinearGradient(0, 0, 0, Ht);
  vg.addColorStop(0, T.veil[0]); vg.addColorStop(0.5, T.veil[1]); vg.addColorStop(1, T.veil[2]);
  g.fillStyle = vg; g.fillRect(0, 0, Wd, Ht);
  const std = o.mode === 'std';
  const card = { occ: inv.occ, n1: inv.n1, n2: inv.n2, date: inv.date, time: std ? '' : inv.time, venue: std ? '' : inv.venue, lang: en ? 'en' : 'ar', font: inv.font, hideBride: inv.hideBride, line: (en ? inv.lineEn : inv.line) || '' };
  const link = picLink(inv, o.mode);
  const shadowCard = (x, y, w, h, r) => {
    g.save(); g.shadowColor = 'rgba(0,0,0,.42)'; g.shadowBlur = 70; g.shadowOffsetY = 26;
    rrect(g, x, y, w, h, r); g.fillStyle = d.base || '#222'; g.fill(); g.restore();
  };
  const head = std ? cp.std : cp.invite;
  const headFont = (sz) => `${en ? 'italic 600' : '700'} ${sz}px ${en ? 'Cormorant' : '"Aref Ruqaa"'}`;
  g.textBaseline = 'alphabetic';

  if (F.id === 'story') {
    // keep the important parts clear of the app's own bars at the top and bottom of a story
    let hs = std ? 92 : 70;
    g.font = headFont(hs); g.direction = dir;
    while (g.measureText(head).width > 900 && hs > 40) { hs -= 4; g.font = headFont(hs); }
    g.fillStyle = T.text; g.textAlign = 'center';
    g.fillText(head, cx, 236);
    const cw = 700, ch = Math.round((cw * 16) / 9), cy = 290;
    shadowCard(cx - cw / 2, cy, cw, ch, 30);
    await drawCard(g, d, card, cx - cw / 2, cy, cw, ch, 30);
    g.strokeStyle = darkTone ? 'rgba(226,190,115,.45)' : 'rgba(184,137,58,.45)'; g.lineWidth = 2; rrect(g, cx - cw / 2, cy, cw, ch, 30); g.stroke();
    const fy = cy + ch + 40;
    if (o.qr) {
      const qs = 172;
      g.font = '600 32px Alexandria'; g.direction = dir;
      const tw = Math.max(g.measureText(cp.scan).width, (g.font = '400 24px Alexandria', g.measureText(short(link)).width));
      const total = qs + 30 + tw;
      const left = cx - total / 2;
      const qx = en ? left : left + total - qs;
      qrTile(g, link, qx, fy, qs);
      const tx = en ? left + qs + 30 : left + total - qs - 30;
      g.textAlign = en ? 'left' : 'right';
      g.font = '600 32px Alexandria'; g.fillStyle = T.text; g.direction = dir; g.fillText(cp.scan, tx, fy + 76);
      g.font = '400 24px Alexandria'; g.fillStyle = T.dim; g.direction = 'ltr'; g.fillText(short(link), tx, fy + 120);
    }
    if (o.brand) credit(g, cp.made, cx, o.qr ? fy + 262 : fy + 60, T, en);
  } else {
    // post: the card on the reading side, the date, place and QR beside it
    const ch = 1080, cw = Math.round((ch * 9) / 16), cy = (Ht - ch) / 2;
    const cxL = en ? 64 : Wd - 64 - cw;
    shadowCard(cxL, cy, cw, ch, 26);
    await drawCard(g, d, card, cxL, cy, cw, ch, 26);
    g.strokeStyle = darkTone ? 'rgba(226,190,115,.45)' : 'rgba(184,137,58,.45)'; g.lineWidth = 2; rrect(g, cxL, cy, cw, ch, 26); g.stroke();
    const colL = en ? cxL + cw + 44 : 56;
    const colR = en ? Wd - 56 : cxL - 44;
    const colW = colR - colL;
    const ccx = colL + colW / 2;
    g.direction = dir; g.textAlign = 'center';
    let hs = std ? 72 : 60;
    g.font = headFont(hs);
    let lines = wrap(g, head, colW);
    while ((lines.length > 2 || lines.some((l) => g.measureText(l).width > colW)) && hs > 34) { hs -= 4; g.font = headFont(hs); lines = wrap(g, head, colW); }
    const parts = inv.date ? dateParts(inv.date, en ? 'en' : 'ar') : null;
    const blocks = [];
    blocks.push({ h: lines.length * hs * 1.2, draw: (y) => { g.font = headFont(hs); g.fillStyle = T.text; lines.forEach((l, i) => g.fillText(l, ccx, y + hs * 0.95 + i * hs * 1.2)); } });
    if (parts) {
      blocks.push({ h: 24, draw: (y) => { g.fillStyle = T.gold; g.fillRect(ccx - 40, y + 11, 80, 2); } });
      blocks.push({ h: 210, draw: (y) => {
        g.fillStyle = T.text; g.font = `400 34px ${en ? 'Cormorant' : 'Amiri'}`; g.fillText(parts.wd, ccx, y + 34);
        g.font = `700 128px ${en ? 'Cormorant' : 'Amiri'}`; g.fillText(parts.day, ccx, y + 150);
        g.font = `400 34px ${en ? 'Cormorant' : 'Amiri'}`; g.fillText(parts.my, ccx, y + 200);
      } });
    }
    if (!std && inv.time) blocks.push({ h: 46, draw: (y) => { g.font = '500 28px Alexandria'; g.fillStyle = T.dim; g.fillText(fmtTime(inv.time, en ? 'en' : 'ar'), ccx, y + 34); } });
    if (!std && inv.venue) {
      g.font = `400 30px ${en ? 'Cormorant' : 'Amiri'}`;
      const vl = wrap(g, inv.venue, colW).slice(0, 2);
      blocks.push({ h: vl.length * 42 + 6, draw: (y) => { g.font = `400 30px ${en ? 'Cormorant' : 'Amiri'}`; g.fillStyle = T.text; vl.forEach((l, i) => g.fillText(l, ccx, y + 34 + i * 42)); } });
    }
    if (o.qr) {
      const qs = Math.min(196, colW - 40);
      blocks.push({ h: qs + 74, draw: (y) => {
        qrTile(g, link, ccx - qs / 2, y + 16, qs);
        g.font = '500 22px Alexandria'; g.fillStyle = T.dim; g.fillText(cp.scan, ccx, y + qs + 60);
      } });
    }
    const gapB = 26;
    const tot = blocks.reduce((t, b) => t + b.h, 0) + gapB * (blocks.length - 1);
    let y = Math.max(60, (Ht - tot) / 2 - (o.brand ? 20 : 0));
    for (const b of blocks) { g.direction = dir; g.textAlign = 'center'; b.draw(y); y += b.h + gapB; }
    if (o.brand) credit(g, cp.made, ccx, Ht - 70, T, en);
  }
  return cv;
}

/* ---------- the window ---------- */
export function StoryKit({ inv, title, show, video, onVideo }) {
  const d = designById(inv.design);
  const langs = inv.lang === 'both' ? [['ar', 'عربي'], ['en', 'English']] : null;
  const [kind, setKind] = useState('story');
  const [mode, setMode] = useState('std');
  const [lang, setLang] = useState(inv.lang === 'en' ? 'en' : 'ar');
  const [qr, setQr] = useState(true);
  const [brand, setBrand] = useState(true);
  const [img, setImg] = useState('');
  const cv = useRef(null);
  const blobRef = useRef(null);
  if (!cv.current && typeof document !== 'undefined') cv.current = document.createElement('canvas');
  useEffect(() => {
    let live = true;
    setImg(''); blobRef.current = null;
    const tm = setTimeout(async () => {
      try {
        await drawPic(cv.current, inv, { kind, mode, lang, qr, brand });
        if (!live) return;
        setImg(cv.current.toDataURL('image/png'));
        cv.current.toBlob((b) => { if (live) blobRef.current = b; }, 'image/png');
      } catch (e) { if (live) setImg(''); }
    }, 60);
    return () => { live = false; clearTimeout(tm); };
  }, [kind, mode, lang, qr, brand, inv.design, inv.n1, inv.n2, inv.date, inv.time, inv.venue]);
  const link = picLink(inv, mode);
  const fname = `talla-${inv.sid || 'demo'}-${mode === 'std' ? 'save-the-date' : 'invitation'}-${kind}.png`;
  const getBlob = () => (blobRef.current ? Promise.resolve(blobRef.current) : new Promise((ok) => { try { cv.current.toBlob((b) => ok(b), 'image/png'); } catch (e) { ok(null); } }));
  const save = async () => {
    const b = await getBlob();
    if (!b) { show('مقدرناش نعمل الصورة. جرّب تاني.'); return; }
    const a = document.createElement('a'); a.href = URL.createObjectURL(b); a.download = fname; document.body.appendChild(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(a.href), 4000);
  };
  const shareText = (lang === 'en' ? (mode === 'std' ? 'Save the date 🤍 ' : '') + link : (mode === 'std' ? (isGulfDesign(d) ? 'احفظوا الموعد 🤍 ' : 'احفظوا الميعاد 🤍 ') : '') + link);
  const canShare = typeof navigator !== 'undefined' && !!navigator.canShare && (() => { try { return navigator.canShare({ files: [new File([new Blob(['x'])], 'x.png', { type: 'image/png' })] }); } catch (e) { return false; } })();
  const share = async () => {
    const b = blobRef.current;
    if (!b) { save(); return; }
    try { await navigator.share({ files: [new File([b], fname, { type: 'image/png' })], text: shareText }); } catch (e) { if (e && e.name !== 'AbortError') save(); }
  };
  const chips = (label, opts, val, set_) => (
    <div className="pk-row"><span className="pk-lbl">{label}</span><div className="chips" role="group" aria-label={label}>{opts.map(([k, l]) => <button key={k} type="button" className="chip" aria-pressed={val === k} onClick={() => set_(k)}>{l}</button>)}</div></div>
  );
  const F = PIC_FORMATS.find((x) => x.id === kind);
  // the story video add-on: already bought, being checked, or on offer (bought right here when the invitation is live)
  const hasVideo = video ? video === 'own' : (inv.addons || []).includes('video');
  return (
    <div className="pic">
      <h3 style={{ margin: '0 0 4px', fontSize: 22 }}>دعوتكم صورة للستوري والبوست</h3>
      <p className="dim" style={{ margin: '0 0 16px', fontSize: 14 }}>بأساميكم وتصميمكم، جاهزة لحالة الواتساب والستوري والبوست.</p>
      <div className="pk">
        <div className="pk-opts">
          {chips('الشكل', PIC_FORMATS.map((x) => [x.id, x.ar]), kind, setKind)}
          {chips('الصورة', [['std', 'احفظوا الميعاد'], ['invite', 'الدعوة كاملة']], mode, setMode)}
          {langs && chips('اللغة', langs, lang, setLang)}
          <label className="pk-chk"><input type="checkbox" checked={qr} onChange={(e) => setQr(e.target.checked)} />كود QR بيفتح الدعوة</label>
          <label className="pk-chk"><input type="checkbox" checked={brand} onChange={(e) => setBrand(e.target.checked)} />اسم طلّة صغير تحت</label>
          <p className="dim pic-hint">{kind === 'story' ? 'مقاس الستوري 1080 × 1920. في إنستجرام ضيف ستيكر اللينك، وفي الواتساب الصق اللينك مع الصورة.' : 'مقاس البوست 1080 × 1350 لإنستجرام وفيسبوك. حط اللينك في الكابشن.'}{qr ? ' فتحات الكود واللينك ده بتتعدّ لوحدها في «الفتحات جت منين».' : ''}</p>
          <div className="chips pk-acts">
            <button type="button" className="btn btn--gold btn--sm" disabled={!img} onClick={save}><Icon n="photo" size={16} />نزّل الصورة</button>
            {canShare && <button type="button" className="btn btn--ghost btn--sm" disabled={!img} onClick={share}><Icon n="send" size={16} />شاركها</button>}
            <button type="button" className="btn btn--ghost btn--sm" onClick={async () => { await copyText(link); show('اتنسخ اللينك، الصقه مع الصورة'); }}><Icon n="copy" size={16} />انسخ اللينك</button>
          </div>
          {video === 'wait' && !inv.demo && <p className="pic-up"><Icon n="clock" size={16} /><span>بنراجع تحويل فيديو الستوري، وأول ما يتفعّل بيوصلك على الواتساب.</span></p>}
          {!hasVideo && video !== 'wait' && !inv.demo && <p className="pic-up"><Icon n="video" size={16} /><span>عايزها فيديو متحرك بالموسيقى؟ {onVideo ? <button type="button" className="xs-link" onClick={onVideo}>اطلب فيديو الستوري</button> : <a href={wa(t(`أهلًا، عايز «فيديو دعوة للستوري» لدعوة ${title}${inv.sid ? ' (' + inv.sid + ')' : ''}`, `Hi, I'd like the story video for my invitation${inv.sid ? ' (' + inv.sid + ')' : ''}`))} target="_blank" rel="noopener">اطلب فيديو الستوري</a>}</span></p>}
        </div>
        <div className={'pk-pv pk-pv--' + kind}>{img ? <img src={img} alt={'صورة ' + F.ar} /> : <span className="dim">بنجهّز الصورة…</span>}</div>
      </div>
    </div>
  );
}
