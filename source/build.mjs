// Build the Talla static site into the repo root (served as-is by Vercel).
// Usage: node source/build.mjs   (esbuild + React come from the local node_modules)
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
import { createRequire } from 'module';

const here = path.dirname(fileURLToPath(import.meta.url));
const root = path.resolve(here, '..');
const NODE_MODULES = process.env.NODE_MODULES || '/opt/npm-tools/node_modules';
const require = createRequire(path.join(NODE_MODULES, 'x.js'));
const esbuild = require('esbuild');

const SITE = 'https://talla-ochre.vercel.app';
const HOME_DESC = 'دعوات فرح وخطوبة وكتب كتاب وسبوع وعيد ميلاد ديجيتال بتصاميم فاخرة متحركة وموسيقى. كل ضيف بياخد لينك باسمه، والردود بتتعدّ لوحدها. ابنيها ببلاش وادفع لما تنشر.';
const GULF_DESC = 'دعوات زواج وملكة وخطوبة ومواليد إلكترونية بتصاميم فاخرة متحركة وموسيقى. كل ضيف يوصله رابط باسمه، والردود تنحسب لحالها، وتاريخ هجري. سوّها ببلاش وادفع لما تنشرها.';
const PAGES = [
  { file: 'index.html', entry: 'home', title: 'طلّة | دعوات ديجيتال بتتفتح زي الهدية', desc: HOME_DESC },
  { file: 'sa.html', entry: 'home', market: 'sa', locale: 'ar_SA', title: 'طلّة السعودية | دعوات زواج إلكترونية فاخرة', desc: GULF_DESC },
  { file: 'kw.html', entry: 'home', market: 'kw', locale: 'ar_KW', title: 'طلّة الكويت | دعوات أعراس إلكترونية فاخرة', desc: GULF_DESC },
  { file: 'om.html', entry: 'home', market: 'om', locale: 'ar_OM', title: 'طلّة عُمان | دعوات أعراس إلكترونية فاخرة', desc: GULF_DESC },
  { file: 'ae.html', entry: 'home', market: 'ae', locale: 'ar_AE', title: 'طلّة الإمارات | دعوات زواج إلكترونية فاخرة', desc: GULF_DESC },
  { file: 'qa.html', entry: 'home', market: 'qa', locale: 'ar_QA', title: 'طلّة قطر | دعوات زواج إلكترونية فاخرة', desc: GULF_DESC },
  { file: 'bh.html', entry: 'home', market: 'bh', locale: 'ar_BH', title: 'طلّة البحرين | دعوات زواج إلكترونية فاخرة', desc: GULF_DESC },
  { file: 'create.html', entry: 'create', title: 'اعمل دعوتك | طلّة', desc: 'اختار المناسبة والتصميم والموسيقى واكتب أساميكم، وشوفوا دعوتكم كاملة زي ما الضيوف هيشوفوها.' },
  { file: 'i.html', entry: 'invite', title: 'دعوة | طلّة', desc: 'افتح الدعوة.', noindex: true },
  { file: 'dashboard.html', entry: 'dashboard', title: 'دعواتي | طلّة', desc: 'تابع ضيوفك وردودهم وابعتلهم الدعوة.', noindex: true },
  { file: 'admin.html', entry: 'admin', title: 'الإدارة | طلّة', desc: 'إدارة طلّة.', noindex: true, manifest: '/admin.webmanifest', app: 'إدارة طلّة' },
  { file: 'partner.html', entry: 'partner', title: 'لوحة الشريك | طلّة', desc: 'تابع زيارات لينكك وطلباتك وعمولتك من طلّة.', noindex: true },
  { file: 'wall.html', entry: 'wall', title: 'شاشة الصور | طلّة', desc: 'صور الضيوف لايف.', noindex: true },
  { file: 'door.html', entry: 'door', title: 'الباب | طلّة', desc: 'تسجيل وصول الضيوف.', noindex: true },
  { file: 'add.html', entry: 'add', title: 'ضيفوا ضيوفكم | طلّة', desc: 'ضيفوا أسامي ضيوفكم للمناسبة من موبايلكم.', noindex: true },
  { file: 'sites.html', entry: 'sites', title: 'موقعك بصورك وفيديوهاتك في دقايق | طلّة', desc: 'موقع شخصي أو موقع لشغلك بصورك وفيديوهاتك من تيك توك وإنستجرام، بزرار واتساب ونموذج استفسارات ولينك باسمك.' },
  { file: 'mysite.html', entry: 'mysite', title: 'موقعي | طلّة', desc: 'ابني موقعك على طلّة وعدّله من أي موبايل.', noindex: true },
  { file: 'site.html', entry: 'site', title: 'طلّة', desc: 'موقع على طلّة.', noindex: true },
  { file: 'partners.html', entry: 'partners', title: 'برنامج شركاء طلّة', desc: 'لمنظمي الأفراح والمصورين والقاعات وصنّاع المحتوى: كود ولينك باسمك ونسبة من كل طلب.' },
  { file: 'about.html', entry: 'legal', doc: 'about', title: 'عن طلّة | دعوات ديجيتال من مصر للخليج', desc: 'طلّة منصة مصرية للدعوات الديجيتال والمواقع، لعملاء في مصر والخليج وكل الدول.' },
  { file: 'contact.html', entry: 'legal', doc: 'contact', title: 'تواصل معانا | طلّة', desc: 'كلّم طلّة على واتساب أو الإيميل.' },
  { file: 'privacy.html', entry: 'legal', doc: 'privacy', title: 'سياسة الخصوصية | طلّة', desc: 'إزاي طلّة بتتعامل مع بياناتك وبيانات ضيوفك.' },
  { file: 'terms.html', entry: 'legal', doc: 'terms', title: 'الشروط والأحكام | طلّة', desc: 'شروط استخدام طلّة.' },
  { file: 'refund.html', entry: 'legal', doc: 'refund', title: 'سياسة الاسترجاع | طلّة', desc: 'سياسة الاسترجاع في طلّة.' }
];

const outJs = path.join(root, 'assets', 'js');
fs.rmSync(outJs, { recursive: true, force: true });
const entries = [...new Set(PAGES.map((p) => p.entry))];
const result = await esbuild.build({
  entryPoints: Object.fromEntries(entries.map((e) => [e, path.join(here, 'app', e + '.jsx')])),
  bundle: true, splitting: true, format: 'esm', minify: true, target: ['es2020', 'safari15'],
  outdir: outJs, entryNames: '[name]-[hash]', chunkNames: 'c-[hash]', jsx: 'automatic',
  nodePaths: [NODE_MODULES], define: { 'process.env.NODE_ENV': '"production"' }, metafile: true, legalComments: 'none'
});
const css = await esbuild.build({ entryPoints: [path.join(here, 'app', 'styles.css')], bundle: true, minify: true, write: false, external: ['/assets/*', '/fonts/*'], loader: { '.css': 'css' } });
const cssHash = (await import('crypto')).createHash('md5').update(css.outputFiles[0].contents).digest('hex').slice(0, 8);
fs.mkdirSync(path.join(root, 'assets', 'css'), { recursive: true });
for (const f of fs.readdirSync(path.join(root, 'assets', 'css'))) fs.rmSync(path.join(root, 'assets', 'css', f));
const cssName = `app-${cssHash}.css`;
fs.writeFileSync(path.join(root, 'assets', 'css', cssName), css.outputFiles[0].contents);

const entryFile = {};
for (const [out, meta] of Object.entries(result.metafile.outputs)) {
  if (meta.entryPoint) entryFile[path.basename(meta.entryPoint, '.jsx')] = '/' + path.relative(root, out).split(path.sep).join('/');
}

const fav = '/favicon.svg';
for (const p of PAGES) {
  const html = `<!doctype html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>${p.title}</title>
<meta name="description" content="${p.desc}">
${p.noindex ? '<meta name="robots" content="noindex">' : `<link rel="canonical" href="${SITE}/${p.file === 'index.html' ? '' : p.file.replace('.html', '')}">`}
<meta name="theme-color" content="#140A33">
<meta property="og:type" content="website">
<meta property="og:locale" content="${p.locale || 'ar_EG'}">
<meta property="og:site_name" content="طلّة">
<meta property="og:title" content="${p.title}">
<meta property="og:description" content="${p.desc}">
<meta property="og:image" content="${SITE}/assets/og.jpg">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="${fav}" type="image/svg+xml">
<link rel="apple-touch-icon" href="/assets/icon-180.png">
<link rel="manifest" href="${p.manifest || '/manifest.webmanifest'}">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-title" content="${p.app || 'طلّة'}">
<link rel="preload" href="/fonts/ArefRuqaa-Bold.woff" as="font" type="font/woff" crossorigin>
<link rel="preload" href="/fonts/Alexandria.woff" as="font" type="font/woff" crossorigin>
<link rel="stylesheet" href="/assets/css/${cssName}">
</head>
<body data-entry="${p.entry}"${p.doc ? ` data-doc="${p.doc}"` : ''}${p.market ? ` data-market="${p.market}"` : ''}>
<div id="app"></div>
<noscript><p style="padding:24px;color:#FFF4E6">شغّل الجافاسكريبت عشان تشوف طلّة.</p></noscript>
<script type="module" src="${entryFile[p.entry]}"></script>
</body>
</html>
`;
  fs.writeFileSync(path.join(root, p.file), html);
}

fs.writeFileSync(path.join(root, '404.html'), `<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>الصفحة مش موجودة | طلّة</title><link rel="icon" href="${fav}"><link rel="stylesheet" href="/assets/css/${cssName}"></head><body><main style="min-height:100vh;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:18px;text-align:center;padding:24px"><p class="h2">الصفحة دي مش موجودة.</p><p class="muted">يمكن اللينك اتكتب غلط.</p><a class="btn btn--gold" href="/">ارجع للرئيسية</a></main></body></html>\n`);

fs.writeFileSync(path.join(root, 'vercel.json'), JSON.stringify({
  cleanUrls: true,
  rewrites: [
    { source: '/i/:id', destination: '/api/t?a=page&id=:id' },
    { source: '/s/:h', destination: '/site.html' },
    { source: '/w/:id', destination: '/wall.html' },
    { source: '/q/:id/:gid', destination: '/door.html' },
    { source: '/add/:id', destination: '/add.html' },
    { source: '/health', destination: '/api/t?a=health' }
  ],
  headers: [
    { source: '/assets/js/(.*)', headers: [{ key: 'Cache-Control', value: 'public, max-age=31536000, immutable' }] },
    { source: '/assets/css/(.*)', headers: [{ key: 'Cache-Control', value: 'public, max-age=31536000, immutable' }] },
    { source: '/(assets/art|assets/music|fonts)/(.*)', headers: [{ key: 'Cache-Control', value: 'public, max-age=604800' }] },
    { source: '/sw.js', headers: [{ key: 'Cache-Control', value: 'no-cache' }] }
  ]
}, null, 2) + '\n');

fs.writeFileSync(path.join(root, 'manifest.webmanifest'), JSON.stringify({
  name: 'طلّة', short_name: 'طلّة', lang: 'ar', dir: 'rtl', start_url: '/dashboard', display: 'standalone',
  background_color: '#140A33', theme_color: '#140A33', icons: [{ src: '/assets/icon-180.png', sizes: '180x180', type: 'image/png' }, { src: '/assets/icon-512.png', sizes: '512x512', type: 'image/png' }]
}, null, 2) + '\n');

// the admin installs as its own app (opens on /admin), and its service worker shows order alerts
fs.writeFileSync(path.join(root, 'admin.webmanifest'), JSON.stringify({
  name: 'إدارة طلّة', short_name: 'إدارة طلّة', lang: 'ar', dir: 'rtl', start_url: '/admin', scope: '/admin', display: 'standalone',
  background_color: '#140A33', theme_color: '#140A33', icons: [{ src: '/assets/icon-180.png', sizes: '180x180', type: 'image/png' }, { src: '/assets/icon-512.png', sizes: '512x512', type: 'image/png' }]
}, null, 2) + '\n');
fs.copyFileSync(path.join(here, 'app', 'sw.js'), path.join(root, 'sw.js'));

fs.writeFileSync(path.join(root, 'robots.txt'), `User-agent: *\nAllow: /\nDisallow: /i\nDisallow: /dashboard\nDisallow: /admin\nDisallow: /door\nDisallow: /w/\nDisallow: /q/\nDisallow: /add\nDisallow: /api/\nSitemap: ${SITE}/sitemap.xml\n`);
fs.writeFileSync(path.join(root, 'sitemap.xml'), `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${PAGES.filter((p) => !p.noindex).map((p) => `  <url><loc>${SITE}/${p.file === 'index.html' ? '' : p.file.replace('.html', '')}</loc></url>`).join('\n')}\n</urlset>\n`);
console.log('built', Object.keys(entryFile).length, 'entries', cssName);
