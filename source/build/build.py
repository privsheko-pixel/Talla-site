"""Build the static website (for Vercel) from the Design canvas source Main.dc.html.

Output: dist/index.html, dist/app.js, dist/favicon.svg, dist/vercel.json
"""
import html
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC = ROOT.parent / 'project' / 'Main.dc.html'
DIST = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / 'dist'
DIST.mkdir(parents=True, exist_ok=True)

src = SRC.read_text(encoding='utf-8')
xdc = re.search(r'<x-dc>(.*?)</x-dc>', src, re.S).group(1)
helmet_m = re.search(r'<helmet>(.*?)</helmet>', xdc, re.S)
helmet = helmet_m.group(1).strip()
# The canvas loads Google Fonts; the website serves its own copies of the same fonts.
helmet = re.sub(r'<link href="https://fonts\.googleapis\.com[^>]*>\s*', '', helmet)
FONT_CSS = '''<link rel="preload" href="/fonts/ArefRuqaa-Bold.woff" as="font" type="font/woff" crossorigin>
<link rel="preload" href="/fonts/Alexandria.woff" as="font" type="font/woff" crossorigin>
<style>
@font-face{font-family:'Alexandria';src:url(/fonts/Alexandria.woff) format('woff');font-weight:100 900;font-display:swap}
@font-face{font-family:'Aref Ruqaa';src:url(/fonts/ArefRuqaa-Regular.woff) format('woff');font-weight:400;font-display:swap}
@font-face{font-family:'Aref Ruqaa';src:url(/fonts/ArefRuqaa-Bold.woff) format('woff');font-weight:700;font-display:swap}
</style>'''
import shutil
(DIST / 'fonts').mkdir(exist_ok=True)
for f in (ROOT / 'fonts').iterdir():
    shutil.copy(f, DIST / 'fonts' / f.name)
body = (xdc[:helmet_m.start()] + xdc[helmet_m.end():]).strip()
sm = re.search(r"<script type=\"text/x-dc\" data-dc-script data-props='(.*?)'>(.*?)</script>", src, re.S)
props_decl = html.unescape(sm.group(1))
json.loads(props_decl)  # fail early if the declaration is not valid JSON
code = sm.group(2)
assert '</script' not in code.lower()

# Bundle React + the template runtime into one file.
subprocess.run([
    str(ROOT / 'node_modules' / 'esbuild' / 'bin' / 'esbuild'), str(ROOT / 'runtime.js'),
    '--bundle', '--minify', '--format=iife', '--target=es2019', '--legal-comments=none',
    '--define:process.env.NODE_ENV="production"', '--outfile=' + str(DIST / 'app.js'),
], check=True, cwd=ROOT)

desc = 'دعوات ديجيتال متحركة بتتفتح زي الهدية، بتوصل كل ضيف باسمه على واتساب، وبتعدّ الردود لحد الباب. ومواقع لشغلك ولنفسك. من مصر للخليج.'
page = f'''<!doctype html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>طلّة | الفرحة بتبدأ من الدعوة</title>
<meta name="description" content="{desc}">
<meta name="theme-color" content="#140A33">
<meta property="og:type" content="website">
<meta property="og:locale" content="ar_EG">
<meta property="og:title" content="طلّة | الفرحة بتبدأ من الدعوة">
<meta property="og:description" content="{desc}">
<meta name="twitter:card" content="summary">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
{FONT_CSS}
{helmet}
<style>
@media (prefers-reduced-motion:no-preference){{html{{scroll-behavior:smooth}}}}
#app:empty{{min-height:100vh;background:#140A33}}
</style>
</head>
<body>
<div id="app"></div>
<noscript><p style="font-family:sans-serif;color:#FFF4E6;padding:24px">شغّل الجافاسكريبت عشان تشوف الصفحة، أو كلّمنا على واتساب: 01090858139</p></noscript>
<template id="dc-template">
{body}
</template>
<script id="dc-props" type="application/json">{props_decl}</script>
<script id="dc-code" type="text/plain">{code}</script>
<script src="/app.js" defer></script>
</body>
</html>
'''
(DIST / 'index.html').write_text(page, encoding='utf-8')

(DIST / 'favicon.svg').write_text(
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 40 40"><rect width="40" height="40" rx="10" fill="#140A33"/>'
    '<rect x="11" y="11" width="18" height="18" fill="#FFC53D"/><rect x="11" y="11" width="18" height="18" fill="#FFC53D" '
    'transform="rotate(45 20 20)"/><circle cx="20" cy="20" r="4" fill="#140A33"/></svg>\n', encoding='utf-8')

(DIST / 'vercel.json').write_text(json.dumps({
    'cleanUrls': True,
    'headers': [{'source': '/app.js', 'headers': [{'key': 'Cache-Control', 'value': 'public, max-age=3600'}]}],
}, indent=2) + '\n', encoding='utf-8')

print('built', DIST, (DIST / 'index.html').stat().st_size, (DIST / 'app.js').stat().st_size)
