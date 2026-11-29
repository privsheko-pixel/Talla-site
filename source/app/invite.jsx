import React, { useEffect, useMemo, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { Invitation, Opener, Icon, useNow, Mark } from './components.jsx';
import { designById, occById, fmtDate, fmtTime, arNum } from './designs.js';
import { decodeInvite, getMyRsvp, saveMyRsvp, demoInvite, getInvite } from './store.js';

const T = {
  ar: { days: 'يوم', hours: 'ساعة', mins: 'دقيقة', secs: 'ثانية', until: 'فاضل على اليوم الكبير', story: 'حكايتنا', program: 'برنامج اليوم', place: 'المكان', map: 'افتح الخريطة', cal: 'ضيفها للتقويم', rsvp: 'هتشرّفنا؟', name: 'اسمك', yes: 'جاي إن شاء الله', maybe: 'لسه مش متأكد', no: 'مش هقدر، ألف مبروك', with: 'معاك كام واحد؟', note: 'كلمة للعرسان (اختياري)', send: 'ابعت ردّي', thanks: 'اتسجّل ردّك، شكرًا!', change: 'غيّر ردّك', made: 'اتعملت بحب على طلّة', demo: 'دي دعوة تجريبية. اعمل دعوتك', hosts: 'بدعوة من', rsvpNote: 'ردّك بيوصل لأصحاب الدعوة.' },
  en: { days: 'Days', hours: 'Hours', mins: 'Minutes', secs: 'Seconds', until: 'Until the big day', story: 'Our story', program: 'Schedule', place: 'Venue', map: 'Open map', cal: 'Add to calendar', rsvp: 'Will you join us?', name: 'Your name', yes: 'Joyfully accept', maybe: 'Not sure yet', no: 'Regretfully decline', with: 'Guests with you', note: 'A note for the couple (optional)', send: 'Send my reply', thanks: 'Your reply is saved. Thank you!', change: 'Change reply', made: 'Made with love on Talla', demo: 'This is a sample invitation. Make yours', hosts: 'Hosted by', rsvpNote: 'Your reply goes to the hosts.' }
};

function icsFor(inv) {
  const d = (inv.date || '').replace(/-/g, '');
  const t = (inv.time || '20:00').replace(':', '') + '00';
  const o = occById(inv.occ);
  const title = `${o.ar} ${inv.n1 || o.d1}${o.two ? ' و ' + (inv.n2 || o.d2) : ''}`;
  const body = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//Talla//AR', 'BEGIN:VEVENT', `UID:${inv.id || 'talla'}@talla`, `DTSTAMP:${new Date().toISOString().replace(/[-:]/g, '').slice(0, 15)}Z`,
    `DTSTART:${d}T${t}`, 'DURATION:PT4H', `SUMMARY:${title}`, `LOCATION:${[inv.venue, inv.address].filter(Boolean).join('، ')}`, 'END:VEVENT', 'END:VCALENDAR'].join('\r\n');
  return URL.createObjectURL(new Blob([body], { type: 'text/calendar' }));
}

function Countdown({ inv, t, light }) {
  const now = useNow(1000);
  const target = new Date(`${inv.date}T${inv.time || '20:00'}:00`).getTime();
  let diff = Math.max(0, target - now);
  const parts = [864e5, 36e5, 6e4, 1e3].map((u) => { const v = Math.floor(diff / u); diff -= v * u; return v; });
  const labels = [t.days, t.hours, t.mins, t.secs];
  return (
    <div className="ig-card">
      <p className="ig-kicker">{t.until}</p>
      <div className="ig-count">
        {parts.map((v, i) => <div key={i}><b>{inv.lang === 'en' ? String(v).padStart(i ? 2 : 1, '0') : arNum(String(v).padStart(i ? 2 : 1, '0'))}</b><span>{labels[i]}</span></div>)}
      </div>
    </div>
  );
}

function Rsvp({ inv, guest, t }) {
  const id = inv.id || 'demo';
  const [saved, setSaved] = useState(null);
  const [name, setName] = useState(guest || '');
  const [st, setSt] = useState('yes');
  const [count, setCount] = useState(1);
  const [note, setNote] = useState('');
  useEffect(() => { const r = getMyRsvp(id); if (r) { setSaved(r); setName(r.name); setSt(r.status); setCount(r.count || 1); setNote(r.note || ''); } }, [id]);
  const submit = (e) => { e.preventDefault(); const r = { name: name.trim(), status: st, count: st === 'yes' ? count : 0, note }; saveMyRsvp(id, r); setSaved({ ...r }); };
  if (saved) {
    return (
      <div className="ig-card ig-thanks" role="status">
        <span className="ig-check"><Icon n="check" size={30} sw={2.6} /></span>
        <h3>{t.thanks}</h3>
        <p>{saved.status === 'yes' ? (inv.lang === 'en' ? `See you there${saved.count > 1 ? `, party of ${saved.count}` : ''}!` : `مستنيينك${saved.count > 1 ? ` انت و${arNum(saved.count - 1)} معاك` : ''}!`) : saved.status === 'maybe' ? (inv.lang === 'en' ? 'Let them know when you decide.' : 'عرّفهم أول ما تتأكد.') : (inv.lang === 'en' ? 'Thank you for letting them know.' : 'شكرًا إنك عرّفتهم.')}</p>
        <button type="button" className="ig-link" onClick={() => setSaved(null)}>{t.change}</button>
      </div>
    );
  }
  return (
    <form className="ig-card ig-form" onSubmit={submit}>
      <h3 className="ig-h">{t.rsvp}</h3>
      <label className="ig-field">{t.name}<input required value={name} onChange={(e) => setName(e.target.value)} /></label>
      <div className="ig-opts" role="radiogroup" aria-label={t.rsvp}>
        {[['yes', t.yes], ['maybe', t.maybe], ['no', t.no]].map(([k, l]) => (
          <button type="button" key={k} role="radio" aria-checked={st === k} className={'ig-opt' + (st === k ? ' on' : '')} onClick={() => setSt(k)}>
            <span>{l}</span>{st === k && <Icon n="check" size={18} sw={2.6} />}
          </button>
        ))}
      </div>
      {st === 'yes' && (
        <div className="ig-step"><span>{t.with}</span>
          <div><button type="button" aria-label="أقل" onClick={() => setCount(Math.max(1, count - 1))}>−</button><b>{inv.lang === 'en' ? count : arNum(count)}</b><button type="button" aria-label="أكتر" onClick={() => setCount(Math.min(12, count + 1))}>+</button></div>
        </div>
      )}
      <label className="ig-field">{t.note}<textarea rows="3" value={note} onChange={(e) => setNote(e.target.value)} /></label>
      <button className="ig-btn" type="submit">{t.send}</button>
      <p className="ig-small">{t.rsvpNote}</p>
    </form>
  );
}

function App() {
  const [inv, setInv] = useState(null);
  const [guest, setGuest] = useState('');
  const [opened, setOpened] = useState(false);
  const [lang, setLang] = useState('ar');
  useEffect(() => {
    (async () => {
      const raw = location.hash.slice(1);
      const [code, g] = raw.split('~');
      let data = null;
      if (code) data = await decodeInvite(code);
      if (!data) {
        const q = new URLSearchParams(location.search);
        if (q.get('id')) data = getInvite(q.get('id'));
      }
      if (!data) data = { ...demoInvite(), message: 'بكل الحب، بندعوكم تشاركونا فرحتنا.', program: [{ time: '18:00', title: 'كتب الكتاب' }, { time: '20:00', title: 'الزفّة' }, { time: '21:30', title: 'العشا' }], story: [{ year: '2019', text: 'اتقابلنا أول مرة في الجامعة' }, { year: '2024', text: 'آدم طلبها على البحر في إسكندرية' }, { year: '2027', text: 'والليلة الكبيرة جاية' }], lang: 'both' };
      if (g) setGuest(decodeURIComponent(g));
      setLang(data.lang === 'en' ? 'en' : 'ar');
      setInv(data);
      const o = occById(data.occ);
      document.title = `${o.ar} ${data.n1 || o.d1}${o.two ? ' و ' + (data.n2 || o.d2) : ''} | طلّة`;
    })();
  }, []);
  const d = inv ? designById(inv.design) : null;
  const ics = useMemo(() => (inv ? icsFor(inv) : ''), [inv]);
  if (!inv) return <div className="ig-load"><Mark size={46} /></div>;
  const t = T[lang];
  const o = occById(inv.occ);
  const mapUrl = inv.map || (inv.address || inv.venue ? 'https://www.google.com/maps/search/?api=1&query=' + encodeURIComponent([inv.venue, inv.address].filter(Boolean).join(' ')) : '');
  const light = d.tone === 'light';
  return (
    <div className={'ig ' + (light ? 'ig--light' : 'ig--dark')} style={{ '--bg': d.base, '--ink': d.ink }} dir={lang === 'en' ? 'ltr' : 'rtl'} lang={lang}>
      <div className="ig-backdrop" style={{ backgroundImage: `url(/assets/art/${d.id}-sm.jpg)` }} aria-hidden="true" />
      <div className="ig-col">
        {inv.lang === 'both' && <button type="button" className="ig-lang" onClick={() => setLang(lang === 'ar' ? 'en' : 'ar')}>{lang === 'ar' ? 'English' : 'عربي'}</button>}
        <div className="ig-cover">
          <Invitation design={d} occ={inv.occ} n1={inv.n1} n2={inv.n2} date={inv.date} time={inv.time} venue={inv.venue} lang={lang} />
          <Opener fixed kind={inv.opener || d.opener} seal={d.seal} guest={guest} title={lang === 'en' ? 'Open your invitation' : 'افتح دعوتك'} onOpen={() => setTimeout(() => setOpened(true), 1300)} />
        </div>
        {opened && (
          <div className="ig-body">
            {(inv.message || inv.hosts) && <div className="ig-card ig-msg">{inv.hosts && <p className="ig-kicker">{t.hosts} {inv.hosts}</p>}{inv.message && <p className="ig-quote">{inv.message}</p>}</div>}
            {inv.date && <Countdown inv={{ ...inv, lang }} t={t} light={light} />}
            {inv.story && inv.story.length > 0 && (
              <div className="ig-card"><h3 className="ig-h">{t.story}</h3>
                <ol className="ig-story">{inv.story.map((s, i) => <li key={i}><b>{lang === 'en' ? s.year : arNum(s.year)}</b><span>{s.text}</span></li>)}</ol>
              </div>
            )}
            {inv.program && inv.program.length > 0 && (
              <div className="ig-card"><h3 className="ig-h">{t.program}</h3>
                <ul className="ig-prog">{inv.program.map((p, i) => <li key={i}><span>{p.title}</span><b>{fmtTime(p.time, lang).replace('الساعة ', '')}</b></li>)}</ul>
              </div>
            )}
            {(inv.venue || inv.address) && (
              <div className="ig-card"><h3 className="ig-h">{t.place}</h3>
                <p className="ig-venue"><Icon n="pin" size={22} /><span><b>{inv.venue}</b>{inv.address && <><br />{inv.address}</>}</span></p>
                <p className="ig-when">{fmtDate(inv.date, lang)}، {fmtTime(inv.time, lang)}</p>
                <div className="ig-row">
                  {mapUrl && <a className="ig-btn" href={mapUrl} target="_blank" rel="noopener"><Icon n="pin" size={18} />{t.map}</a>}
                  <a className="ig-btn ig-btn--ghost" href={ics} download="invitation.ics"><Icon n="cal" size={18} />{t.cal}</a>
                </div>
              </div>
            )}
            <Rsvp inv={{ ...inv, lang }} guest={guest} t={t} />
            <a className="ig-made" href="/"><Mark size={22} />{inv.demo ? <>{t.demo}</> : t.made}</a>
          </div>
        )}
      </div>
    </div>
  );
}

createRoot(document.getElementById('app')).render(<App />);
