import React, { useMemo, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { t } from './i18n.js';
import { Page, Icon, wa, PRICES, money, useCur, CurrencyPicker } from './components.jsx';

const THEMES = [
  { id: 'warm', ar: 'دافي', bg: '#FFFBF5', ink: '#2B1A0E', soft: '#7A6A58', acc: '#C2185B', bar: '#EFE6DA', font: 'var(--ui)' },
  { id: 'bold', ar: 'جريء', bg: '#121018', ink: '#FFF4E6', soft: '#B9B1C9', acc: '#FFC53D', bar: '#1E1B27', font: 'var(--ui)' },
  { id: 'calm', ar: 'هادي', bg: '#F3F6F4', ink: '#1F2A26', soft: '#5E6B66', acc: '#2E7D64', bar: '#E2E9E5', font: 'var(--serif)' }
];
const TILE = ['#F8C8D8', '#F3D9B1', '#FFE6C7', '#E7D3F5', '#FCE1E4', '#E3F2DA'];

function SitePreview({ s, photos }) {
  const t = THEMES.find((x) => x.id === s.theme) || THEMES[0];
  const handle = (s.handle || 'noor.bakes').replace(/^@/, '').replace(/^https?:\/\/(www\.)?(instagram|tiktok)\.com\/@?/, '').replace(/\/.*$/, '') || 'noor.bakes';
  return (
    <div className="st-site" style={{ background: t.bg, color: t.ink, fontFamily: t.font }}>
      <div className="st-bar" style={{ background: t.bar }}><i /><i /><i /><em style={{ background: t.bg, color: t.soft }}>talla › {handle}</em></div>
      <div className="st-hero">
        <span className="st-av" style={{ background: `linear-gradient(135deg,${t.acc},#FF9A62)` }}>{(s.name || 'ن').trim().charAt(0)}</span>
        <div><h3 style={{ margin: 0, fontSize: 24 }}>{s.name || 'حلويات نور'}</h3><p style={{ margin: '4px 0 0', color: t.soft, fontSize: 14, lineHeight: 1.7 }}>{s.bio || 'تورت وحلويات بيتي في مدينة نصر. الأوردرات قبلها بيومين.'}</p></div>
      </div>
      <div className="st-grid">
        {(photos.length ? photos : TILE).slice(0, 6).map((p, i) => <span key={i} style={photos.length ? { backgroundImage: `url(${p})`, backgroundSize: 'cover', backgroundPosition: 'center' } : { background: `radial-gradient(circle at 50% 56%,${t.acc} 0 14%,transparent 15%),radial-gradient(circle at 50% 60%,#fff 0 27%,transparent 28%),linear-gradient(160deg,${p},#fff)` }} />)}
      </div>
      {s.type === 'biz' && (
        <div className="st-services">
          {(s.services || '').split('\n').filter(Boolean).slice(0, 4).map((x) => <div key={x} style={{ borderColor: t.bar }}><span>{x.split('-')[0].trim()}</span><b style={{ color: t.acc }}>{(x.split('-')[1] || '').trim()}</b></div>)}
        </div>
      )}
      <div className="st-cta"><span style={{ background: '#17985A' }}><Icon n="chat" size={18} />{s.type === 'biz' ? 'اطلب على واتساب' : 'كلّمني'}</span>{s.type === 'biz' && <span style={{ border: `1.5px solid ${t.bar}`, color: t.ink }}>المواعيد والعنوان</span>}</div>
    </div>
  );
}

function App() {
  const [s, setS] = useState({ handle: '', name: '', bio: '', type: 'biz', theme: 'warm', services: t('تورتة عيد ميلاد - من 650 ج.م\nبوكس حلويات - 320 ج.م\nكب كيك (12 قطعة) - 280 ج.م', 'Birthday cake - from 650 EGP\nSweets box - 320 EGP\nCupcakes (12 pieces) - 280 EGP') });
  const [photos, setPhotos] = useState([]);
  const [cur, setCur] = useCur();
  const m = money(cur);
  const upd = (p) => setS((v) => ({ ...v, ...p }));
  const onFiles = (e) => setPhotos(Array.from(e.target.files || []).slice(0, 6).map((f) => URL.createObjectURL(f)));
  const helpText = useMemo(() => `عايز موقع على طلّة\nالحساب: ${s.handle || '-'}\nالاسم: ${s.name || '-'}\nالنوع: ${s.type === 'biz' ? 'موقع لشغلي' : 'موقع شخصي'}\nالشكل: ${(THEMES.find((x) => x.id === s.theme) || THEMES[0]).ar}`, [s]);
  return (
    <Page current="/sites">
      <section className="section st-top">
        <div className="wrap hm-split">
          <div>
            <h1 className="h1" style={{ fontSize: 'clamp(48px,7vw,96px)' }}>موقعك من حسابك،<br />في دقيقة.</h1>
            <p className="lead">حط لينك حسابك على إنستجرام أو تيك توك، واختار الشكل، وطلّة تبني موقع بصورك وشغلك وزرار واتساب. ومش بننشر أي حاجة على حسابك.</p>
            <div className="hm-ctas"><a className="btn btn--gold btn--lg" href="#builder">ابني موقعك</a><a className="btn btn--ghost btn--lg" href={wa('محتاج مساعدة في عمل موقع على طلّة')} target="_blank" rel="noopener"><Icon n="chat" size={18} />محتاج مساعدة؟</a></div>
          </div>
          <div style={{ display: 'flex', justifyContent: 'center' }}><div style={{ width: 'min(520px,100%)' }}><SitePreview s={s} photos={photos} /></div></div>
        </div>
      </section>

      <section className="section" id="builder" style={{ background: 'var(--night2)' }}>
        <div className="wrap">
          <h2 className="h2">جرّب تبنيه دلوقتي.</h2>
          <p className="lead">كل حاجة بتكتبها بتظهر في الموقع على طول. ارفع صورك لو عايز تشوفها مكانها.</p>
          <div className="st-builder">
            <div className="st-form panel">
              <label className="field">لينك حسابك أو اسمه<input className="input" dir="ltr" placeholder="instagram.com/noor.bakes" value={s.handle} onChange={(e) => upd({ handle: e.target.value })} /></label>
              <div className="chips">{[['biz', 'موقع لشغلك'], ['me', 'موقع شخصي']].map(([k, l]) => <button key={k} type="button" className="chip" aria-pressed={s.type === k} onClick={() => upd({ type: k })}>{l}</button>)}</div>
              <label className="field">{s.type === 'biz' ? 'اسم الشغل' : 'اسمك'}<input className="input" placeholder={s.type === 'biz' ? 'حلويات نور' : 'عمر للتصوير'} value={s.name} onChange={(e) => upd({ name: e.target.value })} /></label>
              <label className="field">نبذة قصيرة<textarea className="textarea" rows="2" placeholder="تورت وحلويات بيتي في مدينة نصر." value={s.bio} onChange={(e) => upd({ bio: e.target.value })} /></label>
              {s.type === 'biz' && <label className="field">خدماتك وأسعارك (كل واحدة في سطر: الخدمة - السعر)<textarea className="textarea" rows="3" value={s.services} onChange={(e) => upd({ services: e.target.value })} /></label>}
              <p className="cr-label" style={{ margin: '6px 0 0' }}>الشكل</p>
              <div className="chips">{THEMES.map((x) => <button key={x.id} type="button" className="chip" aria-pressed={s.theme === x.id} onClick={() => upd({ theme: x.id })}>{x.ar}</button>)}</div>
              <label className="btn btn--ghost" style={{ cursor: 'pointer' }}><Icon n="photo" size={18} />ارفع صورك (لحد 6)<input type="file" accept="image/*" multiple onChange={onFiles} className="sr" /></label>
              <a className="btn btn--gold btn--block" href={wa(helpText)} target="_blank" rel="noopener">عايز موقعي يتعمل كده</a>
              <p className="dim" style={{ fontSize: 13, margin: 0 }}>فريقنا بيكمّل معاك، ويساعدك لو محتاج أي حاجة في موقعك.</p>
            </div>
            <div className="st-live"><SitePreview s={s} photos={photos} /></div>
          </div>
        </div>
      </section>

      <section className="section">
        <div className="wrap">
          <div className="hm-split" style={{ alignItems: 'flex-end' }}><div><h2 className="h2">باقتين، وتجربة ببلاش.</h2><p className="lead">ابنيه وشوفه قبل ما تدفع. والسعر بيظهر بعملة بلدك.</p></div><CurrencyPicker cur={cur} setCur={setCur} /></div>
          <div className="grid2" style={{ marginTop: 40 }}>
            {[['موقع شخصي', 'عرّف بنفسك وبشغلك، بلينك واحد.', PRICES.per, ['معرض شغلك وسيرتك', 'يتبني من إنستجرام أو تيك توك', 'لينك باسمك', 'عربي وإنجليزي']], ['موقع لشغلك', 'مكان واحد عملاءك يلاقوك فيه ويطلبوا منه.', PRICES.biz, ['خدماتك وأسعارك ومواعيدك', 'زرار طلب على واتساب', 'نموذج استفسارات وصندوق وارد', 'إحصائيات الزيارات', 'دومين باسم شغلك مع السنوي']]].map(([t, d, p, f], i) => (
              <div key={t} className={'hm-plan' + (i ? ' hl' : '')}>
                <h3 style={{ marginTop: 0 }}>{t}</h3><p className="dim">{d}</p>
                <p className="hm-price" key={cur}><b>{m.big(p)}</b><span>{m.unit}</span></p><p className="dim" style={{ fontSize: 14, margin: 0 }}>في السنة</p>
                <ul>{f.map((x) => <li key={x}><Icon n="check" size={18} sw={2.4} color="var(--mint)" />{x}</li>)}</ul>
                <a className={'btn btn--block ' + (i ? 'btn--gold' : 'btn--ghost')} href="#builder">ابدأ</a>
              </div>
            ))}
          </div>
        </div>
      </section>
    </Page>
  );
}

createRoot(document.getElementById('app')).render(<App />);
