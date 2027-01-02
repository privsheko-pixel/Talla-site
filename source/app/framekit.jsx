/* «كادر الفرح»: a guest's own photo in a frame made from the invitation, to post as a story or WhatsApp status and to
   add to the event album. Two frames: the photo in a window over the design's own colours with the names and the date
   under it, or the photo full-bleed with the invitation card itself tucked in a corner like a printed card. Story
   1080x1920 or post 1080x1350. The guest drags the photo and zooms to place it. Only the names and the date go on the
   picture, never the time or the place. Everything is drawn on a canvas in the browser: nothing leaves the phone
   unless the guest adds it to the album. */
import React, { useEffect, useRef, useState } from 'react';
import { createPortal } from 'react-dom';
import { Icon } from './components.jsx';
import { designById, occById, fmtDate, artOf } from './designs.js';
import { PIC_FORMATS, COPY, isGulfDesign, drawCard, fontsReady, loadImg, rrect, spacing, blurredBackdrop, foilCanvas, FOIL_FALLBACK, credit } from './storykit.jsx';
import { shrinkImage, errText } from './api.js';
import { gulfDate } from './when.js';
import { enOf } from './i18n.js';

const OCC_AR = { wedding: 'الفرح', engage: 'الخطوبة', katb: 'كتب الكتاب', henna: 'الحنّة', sebou: 'السبوع', bday: 'عيد الميلاد', grad: 'التخرّج', gather: 'اللمّة' };
const OCC_GULF = { wedding: 'العرس', engage: 'الخطوبة', katb: 'الملكة', henna: 'الحنّاء', bday: 'عيد الميلاد', grad: 'التخرّج' };
export const frameTitle = (occ, lang, voice) => (lang === 'en' ? 'Photo frame' : voice === 'gulf' ? `إطار ${OCC_GULF[occ] || 'الحفل'}` : `كادر ${OCC_AR[occ] || 'الصور'}`);

const WORDS = {
  ar: {
    intro: 'صوّر أو اختار صورة، وهتطلع في كادر فيه الأسامي والتاريخ بتصميم الدعوة. نزّلها ستوري أو حالة، أو حطّها في الألبوم.',
    drag: 'اسحب الصورة بصباعك عشان تظبط مكانها.', camera: 'افتح الكاميرا', pick: 'اختار من صورك', another: 'صورة تانية',
    lang: 'لغة الصورة', kind: 'الشكل', story: 'ستوري وحالة', post: 'بوست', layout: 'الكادر', frame: 'برواز', card: 'كارت الدعوة', zoom: 'كبّر',
    brand: 'اسم طلّة صغير تحت', save: 'نزّل الصورة', share: 'شاركها', upload: 'حطّها في الألبوم', added: 'اتحطّت في الألبوم',
    yourName: 'اسمك', needName: 'اكتب اسمك الأول، عشان أصحاب الدعوة يعرفوا الصورة من مين.', uploading: 'بتترفع…',
    uploaded: 'اتحطّت في الألبوم، شكرًا!', saved: 'اتنزّلت الصورة.', demoOnly: 'الرفع على الألبوم شغال في الدعوة الحقيقية. التنزيل والمشاركة شغالين دلوقتي.',
    close: 'اقفل', making: 'بنجهّز الكادر…', here: 'صورتك هنا', bad: 'مقدرناش نفتح الصورة دي. جرّب صورة تانية.', fail: 'مقدرناش نعمل الصورة. جرّب تاني.', preview: 'شكل الصورة'
  },
  // the Gulf voice, for the page of a Gulf invitation
  gulf: {
    intro: 'صوّر أو اختر صورة، وبتطلع في إطار فيه الأسماء والتاريخ بتصميم الدعوة. نزّلها ستوري أو حالة، أو حطّها في الألبوم.',
    drag: 'اسحب الصورة بإصبعك حتى تضبط مكانها.', camera: 'افتح الكاميرا', pick: 'اختر من صورك', another: 'صورة ثانية',
    lang: 'لغة الصورة', kind: 'الشكل', story: 'ستوري وحالة', post: 'بوست', layout: 'الإطار', frame: 'برواز', card: 'بطاقة الدعوة', zoom: 'كبّر',
    brand: 'اسم طلّة صغير تحت', save: 'نزّل الصورة', share: 'شاركها', upload: 'حطّها في الألبوم', added: 'انحطّت في الألبوم',
    yourName: 'اسمك', needName: 'اكتب اسمك أول، حتى يعرف أصحاب الدعوة الصورة من مين.', uploading: 'جاري الرفع…',
    uploaded: 'انحطّت في الألبوم، شكرًا!', saved: 'انحفظت الصورة.', demoOnly: 'الرفع على الألبوم يشتغل في الدعوة الحقيقية. التنزيل والمشاركة شغّالين الحين.',
    close: 'سكّر', making: 'قاعدين نجهّز الإطار…', here: 'صورتك هنا', bad: 'ما قدرنا نفتح هالصورة. جرّب صورة ثانية.', fail: 'ما قدرنا نسوّي الصورة. جرّب مرة ثانية.', preview: 'شكل الصورة'
  },
  en: {
    intro: 'Take or choose a photo and it goes into a frame with the names and the date, in the invitation\'s design. Save it for your story or status, or add it to the album.',
    drag: 'Drag the photo to place it.', camera: 'Open the camera', pick: 'Choose a photo', another: 'Another photo',
    lang: 'Language', kind: 'Size', story: 'Story & status', post: 'Post', layout: 'Frame', frame: 'Window', card: 'Invitation card', zoom: 'Zoom',
    brand: 'Small Talla credit', save: 'Save the photo', share: 'Share', upload: 'Add to the album', added: 'Added to the album',
    yourName: 'Your name', needName: 'Write your name first, so the hosts know who it\'s from.', uploading: 'Uploading…',
    uploaded: 'Added to the album, thank you!', saved: 'The photo is saved.', demoOnly: 'Adding to the album works on the real invitation. Saving and sharing work now.',
    close: 'Close', making: 'Getting the frame ready…', here: 'Your photo here', bad: 'We couldn\'t open that photo. Try another one.', fail: 'We couldn\'t make the picture. Please try again.', preview: 'The picture'
  }
};

/* ---------- drawing ---------- */
const gulfOf = (inv, d) => (inv.voice ? inv.voice === 'gulf' : isGulfDesign(d));
// where the photo sits in each frame
export function windowOf(kind, layout) {
  const F = PIC_FORMATS.find((x) => x.id === kind) || PIC_FORMATS[0];
  if (layout === 'card') return { x: 0, y: 0, w: F.w, h: F.h, r: 0 };
  return kind === 'story' ? { x: 60, y: 150, w: F.w - 120, h: 1250, r: 40 } : { x: 50, y: 50, w: F.w - 100, h: 1000, r: 32 };
}
// the photo covers its window, zoomed (z ≥ 1) and slid (px, py from 0 to 1, a half is the middle)
export function placePhoto(photo, win, v) {
  const s = Math.max(win.w / photo.width, win.h / photo.height) * (v.z || 1);
  const w = photo.width * s; const h = photo.height * s;
  return { x: win.x - (w - win.w) * v.px, y: win.y - (h - win.h) * v.py, w, h };
}
function namesOf(inv, en) {
  const occ = occById(inv.occ);
  const hide = !!inv.hideBride && occ.two;
  const d1 = en ? enOf(occ.d1) : occ.d1;
  const d2 = en ? enOf(occ.d2) : occ.d2;
  const a = hide ? ((inv.n2 || '').trim() || d2) : (inv.n1 || '').trim() || d1;
  const b = (inv.n2 || '').trim() || d2 || '';
  return occ.two && !hide && b ? (en ? `${a} & ${b}` : `${a} و${b}`) : a;
}
// the names in the invitation's own name font, as the card picks it
function nameFont(d, inv, en) {
  const f = inv.font || d.font || '';
  if (f === 'naskh') return { fam: 'Amiri', wt: (en ? 'italic ' : '') + '700', k: 1 };
  if (f === 'modern') return { fam: 'Alexandria', wt: (en ? 'italic ' : '') + '700', k: 0.82 };
  if (en) return { fam: 'Cormorant', wt: 'italic 600', k: 1.06 };
  return { fam: '"Aref Ruqaa"', wt: '700', k: 1 };
}
async function foilFill(g, d, dark, cx, cy, W, sz) {
  const fc = d.foil && d.foil !== 'none' ? await foilCanvas(d.foil, dark ? 'dark' : 'light') : null;
  if (fc && typeof g.createPattern === 'function' && typeof DOMMatrix !== 'undefined') {
    const pat = g.createPattern(fc, 'repeat');
    const s = (W * 0.6) / fc.width;
    if (pat && pat.setTransform) { pat.setTransform(new DOMMatrix().translateSelf(cx - W * 0.3, cy - (fc.height * s) / 2).scaleSelf(s, s)); return pat; }
  }
  if (FOIL_FALLBACK[d.foil]) {
    const gr = g.createLinearGradient(0, cy - sz * 0.6, 0, cy + sz * 0.5);
    const [c0, c1, c2] = FOIL_FALLBACK[d.foil];
    gr.addColorStop(0, c0); gr.addColorStop(0.45, c1); gr.addColorStop(1, c2);
    return gr;
  }
  return null;
}
const canvasOf = (w, h) => { const c = document.createElement('canvas'); c.width = w; c.height = h; return c; };

// the window frame: the design's colours softened, a hole for the photo, the names and the date under it
async function frameOverlay(inv, d, F, lang, brand) {
  const en = lang === 'en';
  const cv = canvasOf(F.w, F.h);
  const g = cv.getContext('2d');
  const dark = d.tone === 'dark';
  const T = dark ? { text: '#FFF6E8', dim: 'rgba(255,246,232,.82)', gold: '#E2BE73', hole: '#1A1410', veil: ['rgba(10,6,4,.50)', 'rgba(10,6,4,.30)', 'rgba(10,6,4,.62)'] }
    : { text: d.ink, dim: d.soft, gold: '#B8893A', hole: '#FFFDF8', veil: ['rgba(255,252,246,.58)', 'rgba(255,252,246,.40)', 'rgba(255,252,246,.70)'] };
  blurredBackdrop(g, await loadImg(artOf(d)), F.w, F.h, d.base);
  const vg = g.createLinearGradient(0, 0, 0, F.h);
  vg.addColorStop(0, T.veil[0]); vg.addColorStop(0.5, T.veil[1]); vg.addColorStop(1, T.veil[2]);
  g.fillStyle = vg; g.fillRect(0, 0, F.w, F.h);
  const win = windowOf(F.id, 'frame');
  // a soft shadow round the window, then the window itself cut out
  g.save(); g.shadowColor = 'rgba(0,0,0,.38)'; g.shadowBlur = 46; g.shadowOffsetY = 16; rrect(g, win.x, win.y, win.w, win.h, win.r); g.fillStyle = '#000'; g.fill(); g.restore();
  g.save(); g.globalCompositeOperation = 'destination-out'; g.fillStyle = '#000'; rrect(g, win.x, win.y, win.w, win.h, win.r); g.fill(); g.restore();
  g.strokeStyle = dark ? 'rgba(226,190,115,.8)' : 'rgba(184,137,58,.75)'; g.lineWidth = 3;
  rrect(g, win.x - 1.5, win.y - 1.5, win.w + 3, win.h + 3, win.r + 1.5); g.stroke();
  // the names, a little gold rule and the date
  const story = F.id === 'story';
  const nf = nameFont(d, inv, en);
  const names = namesOf(inv, en);
  const cx = F.w / 2;
  const below = win.y + win.h;
  let sz = (story ? 112 : 90) * nf.k;
  const maxW = win.w - 60;
  g.direction = en ? 'ltr' : 'rtl'; g.textAlign = 'center'; g.textBaseline = 'middle'; spacing(g, '0px');
  g.font = `${nf.wt} ${sz}px ${nf.fam}`;
  while (sz > 40 && g.measureText(names).width > maxW) { sz -= 3; g.font = `${nf.wt} ${sz}px ${nf.fam}`; }
  const ny = below + (story ? 112 : 92);
  const fill = await foilFill(g, d, dark, cx, ny, F.w, sz);
  if (fill) {
    g.save(); g.fillStyle = dark ? 'rgba(255,255,255,.25)' : 'rgba(255,255,255,.55)'; g.fillText(names, cx, ny + 2); g.restore();
    g.save(); g.shadowColor = dark ? 'rgba(40,20,0,.5)' : 'rgba(60,30,0,.28)'; g.shadowBlur = 8; g.shadowOffsetY = 3; g.fillStyle = fill; g.fillText(names, cx, ny); g.restore();
  } else {
    g.save(); if (dark) { g.shadowColor = 'rgba(0,0,0,.45)'; g.shadowBlur = 18; g.shadowOffsetY = 4; } g.fillStyle = T.text; g.fillText(names, cx, ny); g.restore();
  }
  const ry = ny + sz * 0.62 + (story ? 22 : 14);
  g.fillStyle = T.gold; g.fillRect(cx - 44, ry, 88, 3);
  if (inv.date) {
    g.font = `400 ${story ? 42 : 36}px ${en ? 'Cormorant' : 'Amiri'}`; g.fillStyle = T.dim;
    g.fillText(en ? fmtDate(inv.date, 'en') : gulfOf(inv, d) ? gulfDate(inv.date) : fmtDate(inv.date, 'ar'), cx, ry + (story ? 52 : 42));
  }
  g.textBaseline = 'alphabetic';
  if (brand) credit(g, (en ? COPY.en : gulfOf(inv, d) ? COPY.gulf : COPY.eg).made, cx, story ? 1720 : F.h - 34, T, en);
  return cv;
}

// the card frame: the invitation card itself, tucked in a bottom corner on the reading side, a little tilted
async function cardOverlay(inv, d, F, lang, brand) {
  const en = lang === 'en';
  const cv = canvasOf(F.w, F.h);
  const g = cv.getContext('2d');
  const story = F.id === 'story';
  const cw = story ? 372 : 300; const ch = Math.round((cw * 16) / 9); const bd = Math.round(cw * 0.04);
  const card = canvasOf(cw + bd * 2, ch + bd * 2);
  const cg = card.getContext('2d');
  cg.fillStyle = '#FFFDF8'; rrect(cg, 0, 0, card.width, card.height, bd * 0.9); cg.fill();
  const info = { occ: inv.occ, n1: inv.n1, n2: inv.n2, date: inv.date, time: '', venue: '', lang: en ? 'en' : 'ar', font: inv.font, hideBride: inv.hideBride, line: (en ? inv.lineEn : inv.line) || '' };
  await drawCard(cg, d, info, bd, bd, cw, ch, bd * 0.6);
  if (brand) {
    // a soft fade at the bottom so the credit reads on any photo
    const fh = story ? 420 : 300;
    const gr = g.createLinearGradient(0, F.h - fh, 0, F.h);
    gr.addColorStop(0, 'rgba(0,0,0,0)'); gr.addColorStop(1, 'rgba(0,0,0,.42)');
    g.fillStyle = gr; g.fillRect(0, F.h - fh, F.w, fh);
  }
  const ccx = en ? 70 + card.width / 2 : F.w - 70 - card.width / 2;
  const ccy = F.h - (story ? 250 : 64) - card.height / 2;
  g.save(); g.translate(ccx, ccy); g.rotate(((en ? 4 : -4) * Math.PI) / 180);
  g.shadowColor = 'rgba(0,0,0,.45)'; g.shadowBlur = 44; g.shadowOffsetY = 18;
  g.drawImage(card, -card.width / 2, -card.height / 2);
  g.restore();
  if (brand) {
    const free = en ? [ccx + card.width / 2 + 20, F.w] : [0, ccx - card.width / 2 - 20];
    credit(g, (en ? COPY.en : gulfOf(inv, d) ? COPY.gulf : COPY.eg).made, (free[0] + free[1]) / 2, story ? F.h - 176 : F.h - 40, { text: '#FFFFFF', gold: '#E2BE73', hole: '#1A1410' }, en);
  }
  return cv;
}

// before the guest picks a photo: a soft stand-in so the frame shows what it will look like
function standIn(text, en) {
  const c = canvasOf(900, 1200);
  const g = c.getContext('2d');
  const gr = g.createLinearGradient(0, 0, 0, 1200);
  gr.addColorStop(0, '#D8D0C6'); gr.addColorStop(1, '#9E968C');
  g.fillStyle = gr; g.fillRect(0, 0, 900, 1200);
  g.fillStyle = 'rgba(255,255,255,.5)';
  g.beginPath(); g.arc(450, 520, 150, 0, Math.PI * 2); g.fill();
  g.beginPath(); g.ellipse(450, 1160, 340, 330, 0, Math.PI, 0); g.fill();
  g.font = '600 54px Alexandria'; g.textAlign = 'center'; g.direction = en ? 'ltr' : 'rtl'; g.fillStyle = 'rgba(255,255,255,.92)';
  g.fillText(text, 450, 250);
  return c;
}

// the guest's photo, turned the right way up (browsers follow the photo's own orientation) and no bigger than needed
function loadPhoto(file) {
  return new Promise((ok, no) => {
    const url = URL.createObjectURL(file);
    const im = new Image();
    im.onload = () => {
      const s = Math.min(1, 2400 / Math.max(im.naturalWidth, im.naturalHeight));
      const c = canvasOf(Math.max(1, Math.round(im.naturalWidth * s)), Math.max(1, Math.round(im.naturalHeight * s)));
      c.getContext('2d').drawImage(im, 0, 0, c.width, c.height);
      URL.revokeObjectURL(url);
      ok(c);
    };
    im.onerror = () => { URL.revokeObjectURL(url); no(new Error('image')); };
    im.src = url;
  });
}

export function paintFrame(g, kind, layout, photo, v, overlay) {
  const F = PIC_FORMATS.find((x) => x.id === kind) || PIC_FORMATS[0];
  const win = windowOf(kind, layout);
  g.clearRect(0, 0, F.w, F.h);
  g.save();
  if (win.r) { rrect(g, win.x, win.y, win.w, win.h, win.r); g.clip(); }
  g.fillStyle = '#1A1714'; g.fillRect(win.x, win.y, win.w, win.h);
  const p = placePhoto(photo, win, v);
  g.imageSmoothingEnabled = true; g.imageSmoothingQuality = 'high';
  g.drawImage(photo, p.x, p.y, p.w, p.h);
  g.restore();
  if (overlay) g.drawImage(overlay, 0, 0);
}

const clamp = (v) => Math.max(0, Math.min(1, v));
const CENTER = { z: 1, px: 0.5, py: 0.5 };

/* ---------- the window ----------
   inv: the invitation (design, occ, n1, n2, date, font, hideBride, line, lineEn, sid). lang: the words around it;
   picLang: the words on the picture. upload: async ({ mime, data, by }) => void, or null where the album can't take
   photos yet (the demo). name: who is uploading, when it is already known. */
export function PhotoFrame({ inv, lang = 'ar', voice = '', picLang, onClose, upload, name: knownName = '' }) {
  const en = lang === 'en';
  const w = WORDS[en ? 'en' : voice === 'gulf' ? 'gulf' : 'ar'];
  const d = designById(inv.design);
  const [kind, setKind] = useState('story');
  const [pl, setPl] = useState(picLang || lang);
  const [layout, setLayout] = useState('frame');
  const [brand, setBrand] = useState(true);
  const [photo, setPhoto] = useState(null);
  const [view, setView] = useState(CENTER);
  const [ov, setOv] = useState(null);
  const [msg, setMsg] = useState('');
  const [busy, setBusy] = useState('');
  const [name, setName] = useState(knownName);
  const [sent, setSent] = useState('');
  const cvRef = useRef(null);
  const camRef = useRef(null);
  const pickRef = useRef(null);
  const nameRef = useRef(null);
  const drag = useRef(null);
  const stand = useRef(null);
  const F = PIC_FORMATS.find((x) => x.id === kind);
  const key = `${kind}|${layout}|${brand ? 1 : 0}|${pl}`;
  const shot = `${key}|${photo ? photo.width + 'x' + photo.height : ''}|${view.z.toFixed(3)}|${view.px.toFixed(3)}|${view.py.toFixed(3)}`;

  useEffect(() => {
    const k = (e) => { if (e.key === 'Escape') onClose(); };
    window.addEventListener('keydown', k);
    const was = document.body.style.overflow;
    document.body.style.overflow = 'hidden';
    return () => { window.removeEventListener('keydown', k); document.body.style.overflow = was; };
  }, []);
  // the frame itself is drawn once per size, frame and language; moving the photo only repaints the photo under it
  useEffect(() => {
    let live = true;
    (async () => {
      await fontsReady();
      const cv = layout === 'card' ? await cardOverlay(inv, d, F, pl, brand) : await frameOverlay(inv, d, F, pl, brand);
      if (live) setOv({ key, cv });
    })().catch(() => { if (live) setMsg(w.fail); });
    return () => { live = false; };
  }, [key, inv.design, inv.n1, inv.n2, inv.date]);
  useEffect(() => {
    const cv = cvRef.current;
    if (!cv || !ov || ov.key !== key) return;
    if (cv.width !== F.w || cv.height !== F.h) { cv.width = F.w; cv.height = F.h; }
    const src = photo || stand.current || (stand.current = standIn(w.here, en));
    paintFrame(cv.getContext('2d'), kind, layout, src, photo ? view : CENTER, ov.cv);
  }, [ov, photo, view, key]);

  const onFile = async (f) => {
    if (!f) return;
    setMsg(''); setBusy('load');
    try { setPhoto(await loadPhoto(f)); setView(CENTER); setSent(''); } catch (e) { setMsg(w.bad); }
    setBusy('');
  };
  const onDown = (e) => {
    if (!photo) return;
    try { e.currentTarget.setPointerCapture(e.pointerId); } catch (er) { /* fine without */ }
    drag.current = { x: e.clientX, y: e.clientY, v: view };
  };
  const onMove = (e) => {
    const s = drag.current;
    if (!s || !photo) return;
    const r = cvRef.current.getBoundingClientRect();
    const k = F.w / Math.max(1, r.width);
    const win = windowOf(kind, layout);
    const p = placePhoto(photo, win, s.v);
    const ox = p.w - win.w; const oy = p.h - win.h;
    setView({ ...s.v, px: ox > 1 ? clamp(s.v.px - ((e.clientX - s.x) * k) / ox) : 0.5, py: oy > 1 ? clamp(s.v.py - ((e.clientY - s.y) * k) / oy) : 0.5 });
  };
  const onUp = () => { drag.current = null; };

  const blob = () => new Promise((ok) => { try { cvRef.current.toBlob((b) => ok(b), 'image/jpeg', 0.92); } catch (e) { ok(null); } });
  const fname = `talla-${inv.sid || 'demo'}-${kind}.jpg`;
  const save = async () => {
    const b = await blob();
    if (!b) { setMsg(w.fail); return; }
    const a = document.createElement('a'); a.href = URL.createObjectURL(b); a.download = fname; document.body.appendChild(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(a.href), 4000);
    setMsg(w.saved);
  };
  const canShare = typeof navigator !== 'undefined' && !!navigator.canShare && (() => { try { return navigator.canShare({ files: [new File([new Blob(['x'])], 'x.jpg', { type: 'image/jpeg' })] }); } catch (e) { return false; } })();
  const share = async () => {
    const b = await blob();
    if (!b) { setMsg(w.fail); return; }
    try { await navigator.share({ files: [new File([b], fname, { type: 'image/jpeg' })] }); } catch (e) { if (e && e.name !== 'AbortError') save(); }
  };
  const add = async () => {
    if (!upload) { setMsg(w.demoOnly); return; }
    if (!name.trim()) { setMsg(w.needName); if (nameRef.current) nameRef.current.focus(); return; }
    setBusy('up'); setMsg(w.uploading);
    try {
      const b = await blob();
      if (!b) throw new Error('canvas');
      const s = await shrinkImage(b, 1600);
      await upload({ mime: s.mime, data: s.data, by: name.trim() });
      setSent(shot); setMsg(w.uploaded);
    } catch (e) { setMsg(e && e.message === 'canvas' ? w.fail : errText(e)); }
    setBusy('');
  };
  const chips = (label, opts, val, set_) => (
    <div className="fk__opt"><span className="fk__lbl">{label}</span><div className="fk__chips" role="group" aria-label={label}>{opts.map(([k, l]) => <button key={k} type="button" className="fk__chip" aria-pressed={val === k} onClick={() => set_(k)}>{l}</button>)}</div></div>
  );
  const title = frameTitle(inv.occ, lang, voice);
  // on the body itself: a card with a backdrop blur round the button would otherwise hold the fixed window inside it
  return createPortal(
    <div className="fk" role="dialog" aria-modal="true" aria-label={title} dir={en ? 'ltr' : 'rtl'} lang={lang} onClick={onClose}>
      <div className="fk__box" onClick={(e) => e.stopPropagation()}>
        <div className="fk__head">
          <h3>{title}</h3>
          <button type="button" className="fk__x" aria-label={w.close} onClick={onClose} autoFocus><Icon n="close" size={20} /></button>
        </div>
        <p className="fk__note">{photo ? w.drag : w.intro}</p>
        <div className={'fk__pv fk__pv--' + kind}>
          <canvas ref={cvRef} width={F.w} height={F.h} role="img" aria-label={w.preview} className={photo ? 'is-drag' : ''} onPointerDown={onDown} onPointerMove={onMove} onPointerUp={onUp} onPointerCancel={onUp} />
          {(!ov || ov.key !== key || busy === 'load') && <span className="fk__wait">{w.making}</span>}
        </div>
        {!photo ? (
          <div className="fk__row">
            <button type="button" className="fk__btn fk__btn--gold" onClick={() => camRef.current.click()}><Icon n="camera" size={18} />{w.camera}</button>
            <button type="button" className="fk__btn" onClick={() => pickRef.current.click()}><Icon n="photo" size={18} />{w.pick}</button>
          </div>
        ) : (
          <>
            <div className="fk__opts">
              {chips(w.layout, [['frame', w.frame], ['card', w.card]], layout, (v) => { setLayout(v); setView(CENTER); })}
              {chips(w.kind, [['story', w.story], ['post', w.post]], kind, (v) => { setKind(v); setView(CENTER); })}
              {inv.lang === 'both' && chips(w.lang, [['ar', 'عربي'], ['en', 'English']], pl, setPl)}
              <label className="fk__opt fk__zoom"><span className="fk__lbl">{w.zoom}</span><input type="range" min="1" max="3" step="0.01" value={view.z} onChange={(e) => setView({ ...view, z: Number(e.target.value) })} /></label>
              <label className="fk__chk"><input type="checkbox" checked={brand} onChange={(e) => setBrand(e.target.checked)} />{w.brand}</label>
            </div>
            {upload && !knownName && <label className="fk__name">{w.yourName}<input ref={nameRef} value={name} maxLength={40} onChange={(e) => setName(e.target.value)} /></label>}
            <div className="fk__row">
              <button type="button" className="fk__btn fk__btn--gold" disabled={!ov || ov.key !== key} onClick={save}><Icon n="download" size={18} />{w.save}</button>
              {canShare && <button type="button" className="fk__btn" disabled={!ov || ov.key !== key} onClick={share}><Icon n="share" size={18} />{w.share}</button>}
              {upload !== undefined && <button type="button" className="fk__btn" disabled={busy === 'up' || sent === shot || !ov || ov.key !== key} onClick={add}><Icon n={sent === shot ? 'check' : 'photo'} size={18} />{sent === shot ? w.added : w.upload}</button>}
              <button type="button" className="fk__btn fk__btn--link" onClick={() => pickRef.current.click()}><Icon n="repeat" size={16} />{w.another}</button>
            </div>
          </>
        )}
        {msg && <p className="fk__msg" role="status">{msg}</p>}
        <input ref={camRef} type="file" accept="image/*" capture="user" hidden onChange={(e) => { onFile(e.target.files && e.target.files[0]); e.target.value = ''; }} />
        <input ref={pickRef} type="file" accept="image/*" hidden onChange={(e) => { onFile(e.target.files && e.target.files[0]); e.target.value = ''; }} />
      </div>
    </div>,
    document.body
  );
}
