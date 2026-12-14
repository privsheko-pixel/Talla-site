// /i?vote=… : a friend or relative picks the nicest of the designs a host shortlisted, with the host's names on them,
// and sends the pick back on WhatsApp with a link that reopens the host's invitation on that design.
import React, { useEffect, useMemo, useState } from 'react';
import { Invitation, Icon, Mark } from './components.jsx';
import { designById, HIDDEN } from './designs.js';
import { readVote, replyLink, voteTitle } from './votelink.js';
import { initPixels, hit, track } from './api.js';

const TX = {
  eg: {
    ask: (f) => (f ? `سؤال من ${f}` : 'محتاجين رأيك'), h: 'أنهي تصميم أحلى؟', for: (t) => `لدعوة ${t}`,
    sub: 'دوس على التصميم اللي عاجبك، وابعت اختيارك على واتساب.', open: 'افتحه كامل', note: 'كلمة مع اختيارك (اختياري)',
    notePh: 'كلهم حلوين، بس ده أشيك', send: 'ابعت اختيارك على واتساب', pickFirst: 'اختار تصميم الأول',
    reply: (n, t) => `اخترت «${n}» لدعوة ${t} 🤍`, cont: 'كمّلوا بيه من هنا:', thanks: 'شكرًا! اختيارك اتجهّز في واتساب 🤍',
    you: 'عندك مناسبة انت كمان؟', make: 'اعمل دعوتك على طلّة', bad: 'اللينك ده ناقص. اطلب من اللي بعته يبعته تاني.', home: 'شوف تصاميم طلّة', title: 'أنهي تصميم أحلى؟'
  },
  gulf: {
    ask: (f) => (f ? `سؤال من ${f}` : 'نبي رأيك'), h: 'أي تصميم أحلى؟', for: (t) => `لدعوة ${t}`,
    sub: 'اضغط على التصميم اللي يعجبك، وأرسل اختيارك على واتساب.', open: 'شوفه كامل', note: 'كلمة مع اختيارك (اختياري)',
    notePh: 'كلها حلوة، بس هذا أفخم', send: 'أرسل اختيارك على واتساب', pickFirst: 'اختر تصميم أول',
    reply: (n, t) => `اخترت «${n}» لدعوة ${t} 🤍`, cont: 'كمّلوا فيه من هنا:', thanks: 'شكرًا! اختيارك جاهز في واتساب 🤍',
    you: 'عندك مناسبة؟', make: 'سوّ دعوتك على طلّة', bad: 'الرابط ناقص. اطلب من اللي أرسله يرسله مرة ثانية.', home: 'شوف تصاميم طلّة', title: 'أي تصميم أحلى؟'
  },
  en: {
    ask: (f) => (f ? `A question from ${f}` : 'We need your opinion'), h: 'Which design is nicer?', for: (t) => `For ${t} invitation`,
    sub: 'Tap the design you like, then send your pick on WhatsApp.', open: 'See it in full', note: 'A word with your pick (optional)',
    notePh: 'They are all lovely, but this one is the most elegant', send: 'Send my pick on WhatsApp', pickFirst: 'Pick a design first',
    reply: (n, t) => `I picked “${n}” for ${t} invitation 🤍`, cont: 'Carry on with it here:', thanks: 'Thank you! Your pick is ready in WhatsApp 🤍',
    you: 'Got an occasion of your own?', make: 'Make your invitation on Talla', bad: 'This link is incomplete. Ask whoever sent it to share it again.', home: 'See Talla designs', title: 'Which design is nicer?'
  }
};

export function VotePage() {
  const v = useMemo(() => readVote(location.search), []);
  const en = v.lang === 'en';
  const t = en ? TX.en : v.gulf ? TX.gulf : TX.eg;
  const designs = v.ids.filter((id) => !HIDDEN.has(id)).map(designById);
  const [pick, setPick] = useState('');
  const [note, setNote] = useState('');
  const [sent, setSent] = useState(false);
  const [hint, setHint] = useState(false);
  const ttl = voteTitle(v, v.lang);
  useEffect(() => {
    document.title = `${t.title} | ${en ? 'Talla' : 'طلّة'}`;
    initPixels();
    hit('view');
    track('view', { content_type: 'design_vote' });
  }, []);
  const chosen = pick ? designById(pick) : null;
  const msg = chosen ? [t.reply(en ? chosen.en : chosen.ar, ttl), note.trim() ? `«${note.trim().slice(0, 140)}»` : '', t.cont, replyLink({ origin: location.origin, id: pick, occ: v.occ, n1: v.n1, n2: v.n2, hideBride: v.hideBride, k: v.k })].filter(Boolean).join('\n') : '';
  const demo = (d) => `/i?demo=${d.id}&occ=${v.occ}${v.n1 ? '&n1=' + encodeURIComponent(v.n1) : ''}${v.n2 ? '&n2=' + encodeURIComponent(v.n2) : ''}${en ? '&lang=en' : ''}`;
  return (
    <div className="vt" dir={en ? 'ltr' : 'rtl'} lang={en ? 'en' : 'ar'}>
      <header className="vt-top"><a className="vt-logo" href="/?src=vote" aria-label={en ? 'Talla' : 'طلّة'}><Mark size={24} /><b>{en ? 'Talla' : 'طلّة'}</b></a></header>
      <main className="vt-main">
        {designs.length === 0 ? (
          <div className="vt-empty"><p>{t.bad}</p><a className="btn btn--gold" href="/?src=vote">{t.home}</a></div>
        ) : (
          <>
            <p className="vt-kicker"><Icon n="heart" size={16} />{t.ask(v.from)}</p>
            <h1 className="vt-h">{t.h}</h1>
            <p className="vt-for">{t.for(ttl)}</p>
            <p className="vt-sub">{t.sub}</p>
            <div className={'vt-grid vt-grid--' + designs.length} role="radiogroup" aria-label={t.h}>
              {designs.map((d) => (
                <div className="vt-item" key={d.id}>
                  <button type="button" role="radio" aria-checked={pick === d.id} className={'vt-card' + (pick === d.id ? ' on' : '')} onClick={() => { setPick(d.id); setHint(false); setSent(false); }}>
                    <span className="vt-card__inv"><Invitation design={d} occ={v.occ} n1={v.n1} n2={v.n2} date="" time="" lang={v.lang} hideBride={v.hideBride} small still /></span>
                    <span className="vt-card__name">{en ? d.en : d.ar}</span>
                    {pick === d.id && <span className="vt-tick"><Icon n="check" size={16} sw={3} /></span>}
                  </button>
                  <a className="vt-open" href={demo(d)} target="_blank" rel="noopener"><Icon n="eye" size={14} />{t.open}</a>
                </div>
              ))}
            </div>
            <label className="vt-note">{t.note}<input className="input" value={note} maxLength={140} placeholder={t.notePh} onChange={(e) => setNote(e.target.value)} /></label>
            {chosen
              ? <a className="btn btn--gold vt-send" href={`https://wa.me/?text=${encodeURIComponent(msg)}`} target="_blank" rel="noopener" onClick={() => { setSent(true); track('contact', { content_type: 'design_vote' }); }}><Icon n="send" size={18} />{t.send}</a>
              : <button type="button" className="btn btn--gold vt-send" aria-disabled="true" onClick={() => setHint(true)}><Icon n="send" size={18} />{t.send}</button>}
            {hint && !chosen && <p className="vt-hint" role="status">{t.pickFirst}</p>}
            {sent && <p className="vt-hint" role="status">{t.thanks}</p>}
          </>
        )}
      </main>
      <footer className="vt-foot">
        <p>{t.you}</p>
        <a className="btn btn--ghost" href="/?src=vote"><Icon n="spark" size={16} />{t.make}</a>
      </footer>
    </div>
  );
}
