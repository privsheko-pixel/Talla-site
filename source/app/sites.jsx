import React, { useState } from 'react';
import { createRoot } from 'react-dom/client';
import { Page, Icon, wa, PRICES, money, useCur, saleOn, FULL } from './components.jsx';
import { SiteView, SITE_THEMES } from './sitekit.jsx';

const DEMO = {
  type: 'biz', theme: 'warm', lang: 'ar', name: 'حلويات نور', bio: 'تورت وحلويات بيتي في مدينة نصر. الأوردرات قبلها بيومين.', phone: '01090858139',
  links: { instagram: 'noor.bakes', tiktok: 'noor.bakes' }, photos: [], videos: [],
  services: [{ t: 'تورتة عيد ميلاد', p: 'من 650 ج.م' }, { t: 'بوكس حلويات', p: '320 ج.م' }, { t: 'كب كيك (12 قطعة)', p: '280 ج.م' }],
  hours: 'كل يوم من 12 الظهر لـ 10 بالليل', address: 'مدينة نصر، القاهرة'
};

function App() {
  const [theme, setTheme] = useState('warm');
  const [type, setType] = useState('biz');
  const [cur] = useCur();
  const m = money(cur);
  const demo = { ...DEMO, theme, type, name: type === 'biz' ? DEMO.name : 'عمر للتصوير', bio: type === 'biz' ? DEMO.bio : 'مصوّر أفراح وسيشنات في القاهرة والساحل.' };
  return (
    <Page current="/sites">
      <section className="section st-top">
        <div className="wrap hm-split">
          <div>
            <h1 className="h1" style={{ fontSize: 'clamp(44px,6.5vw,92px)' }}>موقعك بصورك<br />وفيديوهاتك.</h1>
            <p className="lead">اعمل حساب، وارفع صورك، والزق لينكات فيديوهاتك من تيك توك وإنستجرام ويوتيوب، واختار الشكل. موقعك بيبقى جاهز بلينك باسمك، وفيه زرار واتساب وخدماتك وأسعارك.</p>
            <div className="hm-ctas"><a className="btn btn--gold btn--lg" href="/mysite">ابني موقعك</a><a className="btn btn--ghost btn--lg" href={wa('محتاج مساعدة في عمل موقع على طلّة')} target="_blank" rel="noopener"><Icon n="chat" size={18} />محتاج مساعدة؟</a></div>
            <p className="dim" style={{ fontSize: 14 }}>بتبنيه وتشوفه ببلاش، وبتدفع لما تحب تنشره.</p>
          </div>
          <div className="st-demo">
            <div className="chips" style={{ justifyContent: 'center' }}>{[['biz', 'موقع لشغلك'], ['me', 'موقع شخصي']].map(([k, l]) => <button key={k} type="button" className="chip chip--sm" aria-pressed={type === k} onClick={() => setType(k)}>{l}</button>)}</div>
            <div className="ms-phone"><SiteView s={demo} preview /></div>
            <div className="chips" style={{ justifyContent: 'center' }} role="group" aria-label="الشكل">{SITE_THEMES.map((x) => <button key={x.id} type="button" className="chip chip--sm" aria-pressed={theme === x.id} onClick={() => setTheme(x.id)}>{x.ar}</button>)}</div>
          </div>
        </div>
      </section>

      <section className="section" style={{ background: 'var(--night2)' }}>
        <div className="wrap">
          <h2 className="h2">إزاي بيتعمل.</h2>
          <div className="grid3" style={{ marginTop: 32 }}>
            {[['user', 'اعمل حسابك', 'بإيميلك وباسورد، واختار لينك موقعك. ممكن يكون نفس اسمك على إنستجرام.'], ['photo', 'ضيف صورك وفيديوهاتك', 'ارفع صور شغلك، والزق لينكات فيديوهاتك من تيك توك وإنستجرام ويوتيوب، وهتشتغل جوه الموقع.'], ['globe', 'انشره', 'ادفع اشتراك السنة بالتحويل، وموقعك يفتح للناس. وتقدر تعدّله في أي وقت.']].map(([ic, h, d]) => (
              <div key={h} className="panel"><Icon n={ic} size={26} color="var(--gold)" /><h3 style={{ margin: '12px 0 6px' }}>{h}</h3><p className="dim" style={{ margin: 0 }}>{d}</p></div>
            ))}
          </div>
        </div>
      </section>

      <section className="section">
        <div className="wrap">
          <div className="hm-split" style={{ alignItems: 'flex-end' }}><div><h2 className="h2">باقتين للمواقع، وتجربة ببلاش.</h2><p className="lead">موقع شخصي أو موقع لشغلك. ابنيه وشوفه قبل ما تدفع، والسعر بيظهر بعملة بلدك.</p></div></div>
          <div className="grid2" style={{ marginTop: 40 }}>
            {[['موقع شخصي', 'عرّف بنفسك وبشغلك، بلينك واحد.', PRICES.per, ['صورك وفيديوهاتك من تيك توك وإنستجرام ويوتيوب', 'لينكات كل حساباتك وزرار واتساب', 'لينك باسمك', '6 أشكال، عربي أو إنجليزي']], ['موقع لشغلك', 'مكان واحد عملاءك يلاقوك فيه ويطلبوا منه.', PRICES.biz, ['خدماتك وأسعارك، وزرار طلب على واتساب لكل خدمة', 'المواعيد والعنوان والخريطة', 'نموذج استفسارات ورسايل العملاء عندك', 'عدد زيارات موقعك']]].map(([tt, d, p, f], i) => (
              <div key={tt} className={'hm-plan' + (i ? ' hl' : '')}>
                <h3 style={{ marginTop: 0 }}>{tt}</h3><p className="dim">{d}</p>
                <p className="hm-price" key={cur}><b>{m.big(p)}</b><span>{m.unit}</span></p>{saleOn() && <p className="hm-was"><s>{m.big(i ? FULL.biz : FULL.per)} {m.unit}</s><em>خصم ٥٠٪</em></p>}<p className="dim" style={{ fontSize: 14, margin: 0 }}>في السنة</p>
                <ul>{f.map((x) => <li key={x}><Icon n="check" size={18} sw={2.4} color="var(--mint)" />{x}</li>)}</ul>
                <a className={'btn btn--block ' + (i ? 'btn--gold' : 'btn--ghost')} href="/mysite">ابدأ</a>
              </div>
            ))}
          </div>
        </div>
      </section>
    </Page>
  );
}

createRoot(document.getElementById('app')).render(<App />);
