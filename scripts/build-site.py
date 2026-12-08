#!/usr/bin/env python3
"""Builds the website in every language: the home page (/, /es/, /de/, ...) and the
legal pages (/privacy/, /terms/, /eula/, /delete-account/, each with /es/, /de/, ...),
plus sitemap.xml and legal.css. Run from the repository root after changing anything:

    python3 scripts/build-site.py

Texts live in scripts/content/<code>.json, one file per language (home page, mini
puzzle, terms, EULA, account deletion). The privacy policy comes from
scripts/privacy.json, exported from the backend (src/platform/legal/privacy-text.ts),
so the app's link and the website say the same. The home page's layout is
scripts/templates/home.html.
"""
import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = 'https://www.playcluegrid.app'
EMAIL = 'privacy@playcluegrid.app'

# Page languages, in menu order: code (URL path), hreflang, own name, the backend's
# privacy policy code, Open Graph locale.
LANGS = [
    ('en', 'en', 'English', 'en', 'en_US'),
    ('es', 'es', 'Español', 'es', 'es_ES'),
    ('tr', 'tr', 'Türkçe', 'tr', 'tr_TR'),
    ('ru', 'ru', 'Русский', 'ru', 'ru_RU'),
    ('de', 'de', 'Deutsch', 'de', 'de_DE'),
    ('fr', 'fr', 'Français', 'fr', 'fr_FR'),
    ('ja', 'ja', '日本語', 'ja', 'ja_JP'),
    ('pt-br', 'pt-BR', 'Português (Brasil)', 'pt', 'pt_BR'),
]
CODES = [c for c, *_ in LANGS]
NAMES = {c: n for c, _, n, *_ in LANGS}
HREFLANG = {c: h for c, h, *_ in LANGS}

# The languages players can choose in the app, as shown on the home page: a word in the
# language and part of its keyboard (highlighted keys are the language's own letters).
LANGUAGE_CARDS = [
    ('COLOR', 'English (US)', 'QWERTY', ''),
    ('COLOUR', 'English (UK)', 'QWERTY', ''),
    ('MAÑANA', 'Español', 'LÑZXCV', 'Ñ'),
    ('GÜNEŞ', 'Türkçe', 'ĞÜŞİÖÇ', 'ĞÜŞİÖÇ'),
    ('СЛОВО', 'Русский', 'ЙЦУКЕН', ''),
    ('GRÜN', 'Deutsch', 'ZUIOPÜ', 'ZÜ'),
    ('BONJOUR', 'Français', 'AZERTY', 'AZ'),
    ('コトバ', '日本語', 'アカサタナハ', ''),
    ('SAUDADE', 'Português (Brasil)', 'QWERTY', ''),
]

PAGES = ['privacy', 'terms', 'eula', 'delete-account']


def path(page, code):
    """The address of a page in a language: /privacy for English, /privacy/de (Vercel
    serves folders without a trailing slash, see vercel.json)."""
    if page == 'home':
        return '/' if code == 'en' else f'/{code}'
    return f'/{page}' if code == 'en' else f'/{page}/{code}'


def file_for(page, code):
    """Where that page's index.html goes in the repository."""
    p = path(page, code).strip('/')
    return f'{p}/index.html' if p else 'index.html'


def esc(s):
    return html.escape(s, quote=True)


def load(code):
    return json.loads((ROOT / 'scripts' / 'content' / f'{code}.json').read_text(encoding='utf-8'))


def write(rel, content):
    p = ROOT / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding='utf-8')
    print('wrote', p.relative_to(ROOT))


def alternates(page, indent='  '):
    links = [f'{indent}<link rel="alternate" hreflang="{HREFLANG[c]}" href="{SITE}{path(page, c)}">' for c in CODES]
    links.append(f'{indent}<link rel="alternate" hreflang="x-default" href="{SITE}{path(page, "en")}">')
    return '\n'.join(links)


# ---------------------------------------------------------------- home page

def tiles(letters, good=False):
    cls = 'mini-tile good' if good else 'mini-tile'
    return ''.join(f'<div class="{cls}">{esc(ch)}</div>' for ch in letters)


def lines(s):
    """Clue text with line breaks (\\n) for the small demo squares."""
    return '<br>'.join(esc(part) for part in s.split('\n'))


def build_home(code, c):
    h, p = c['home'], c['puzzle']
    labels = c['labels']
    menu = '\n'.join(
        f'        <li><a href="{path("home", x)}" hreflang="{HREFLANG[x]}" lang="{HREFLANG[x]}"'
        + (' aria-current="page"' if x == code else '') + f'>{esc(NAMES[x])}</a></li>'
        for x in CODES
    )
    cards = []
    for word, name, keys, own in LANGUAGE_CARDS:
        kbd = ''.join(f'<kbd class="hl">{esc(k)}</kbd>' if k in own else f'<kbd>{esc(k)}</kbd>' for k in keys)
        cards.append(f'        <li><span class="flag-word">{esc(word)}</span><b>{esc(name)}</b><span class="keyrow">{kbd}</span></li>')
    data = {
        'locale': HREFLANG[code],
        'solution': p['solution'],
        'across': p['across'],
        'down': p['down'],
        'keys': p['keys'],
        'tiles': p['tiles'],
        't': p['t'],
    }
    values = {
        **{k: esc(v) for k, v in h.items() if isinstance(v, str)},
        'lang': HREFLANG[code],
        'og_locale': dict((x, o) for x, _, _, _, o in LANGS)[code],
        'canonical': SITE + path('home', code),
        'alternates': alternates('home'),
        'language_short': esc(NAMES[code]),
        'language_menu': menu,
        'language_cards': '\n'.join(cards),
        'demo1_clue': lines(h['demo1_clue']),
        'demo1_tiles': tiles(h['demo1_answer']),
        'demo2_picture': esc(h['demo2_picture']),
        'demo2_word': esc(h['demo2_word']),
        'demo2_tiles': tiles(h['demo2_answer']),
        'demo3_across': lines(h['demo3_across']),
        'demo3_down': lines(h['demo3_down']),
        'demo3_tiles': tiles(h['demo3_answer'], good=True),
        'privacy_href': path('privacy', code),
        'terms_href': path('terms', code),
        'eula_href': path('eula', code),
        'delete_href': path('delete-account', code),
        'foot_privacy': esc(labels['privacy']),
        'foot_terms': esc(labels['terms']),
        'foot_eula': esc(labels['eula']),
        'foot_delete': esc(labels['delete']),
        # Inside <script>: only "</" could end it early.
        'puzzle_json': json.dumps(data, ensure_ascii=False).replace('</', '<\\/'),
    }
    out = (ROOT / 'scripts' / 'templates' / 'home.html').read_text(encoding='utf-8')
    out = re.sub(r'\{\{(\w+)\}\}', lambda m: values[m.group(1)], out)
    write(file_for('home', code), out)


# ---------------------------------------------------------------- legal pages

LEGAL_CSS = """:root{--sky:#2D7BF0;--outline:#1B3F8A;--panel:#FFF7E8;--panel-ink:#7A4A1E;--ink:#1d2433;--muted:#5b647a;--line:#E2C9A0;
--display:'Nunito','Arial Rounded MT Bold',system-ui,sans-serif;--body:'Jost','Avenir Next','Segoe UI',system-ui,sans-serif;color-scheme:light}
html:lang(ja){--display:'Nunito','Hiragino Maru Gothic ProN','Hiragino Sans','Yu Gothic','Noto Sans JP','Meiryo',sans-serif;--body:'Jost','Hiragino Sans','Yu Gothic','Noto Sans JP','Meiryo',system-ui,sans-serif}
@font-face{font-family:'Nunito';src:url('/assets/fonts/Nunito-Variable.ttf') format('truetype');font-weight:200 1000;font-display:swap}
@font-face{font-family:'Jost';src:url('/assets/fonts/Jost-Regular.ttf') format('truetype');font-weight:400;font-display:swap}
@font-face{font-family:'Jost';src:url('/assets/fonts/Jost-Medium.ttf') format('truetype');font-weight:500;font-display:swap}
*{box-sizing:border-box}body{margin:0;background:linear-gradient(180deg,#2D7BF0,#6CC3FF) fixed;color:var(--ink);font:500 17px/1.65 var(--body)}
a{color:#1F5FCC}a:focus-visible{outline:3px solid #FFC83D;outline-offset:2px;border-radius:4px}
.bar{display:flex;align-items:center;gap:16px;padding:10px max(16px,calc((100% - 860px)/2));background:rgba(31,95,204,.9)}
.bar a.brand{display:flex;align-items:center;gap:8px;color:#fff;text-decoration:none;font:900 21px/1 var(--display)}.bar img{width:44px}
.bar nav{margin-left:auto;display:flex;gap:14px;flex-wrap:wrap}.bar nav a{color:#fff;font:800 14px/1 var(--display);text-decoration:none}
.bar nav a[aria-current]{text-decoration:underline;text-underline-offset:5px}
main{max-width:860px;margin:28px auto 48px;padding:32px clamp(18px,4vw,48px);background:var(--panel);border-radius:28px;box-shadow:0 0 0 6px rgba(45,123,240,.9),0 10px 0 6px #1F5FCC;width:calc(100% - 32px)}
h1{font:900 clamp(28px,4.5vw,40px)/1.15 var(--display);color:#fff;-webkit-text-stroke:.14em var(--outline);paint-order:stroke fill;text-shadow:0 .08em 0 var(--outline);margin:0 0 14px;text-wrap:balance}
h2{font:900 20px/1.3 var(--display);color:var(--panel-ink);margin:28px 0 6px}p{margin:8px 0;max-width:70ch}
.langs{font:700 14px/1 var(--display);color:var(--muted);margin-bottom:14px;display:flex;gap:12px;flex-wrap:wrap}.langs b{color:var(--outline)}
.intro{font-size:18px}footer{text-align:center;color:#fff;padding:0 16px 36px;font-size:14px}footer a{color:#fff}
ol{margin:0 0 14px;padding-left:22px}ol li{margin:0 0 8px;padding-left:4px}ol li::marker{font-weight:800;color:var(--outline)}"""


def legal_page(page, code, c, doc):
    labels = c['labels']
    current = ' aria-current="page"'
    nav = ''.join(
        f'<a href="{path(key, code)}"{current if key == page else ""}>{esc(labels[label])}</a>'
        for key, label in [('privacy', 'privacy_short'), ('terms', 'terms_short'), ('eula', 'eula_short'), ('delete-account', 'delete_short')]
    )
    langs = ' '.join(
        f'<b>{esc(NAMES[x])}</b>' if x == code else f'<a href="{path(page, x)}" hreflang="{HREFLANG[x]}" lang="{HREFLANG[x]}">{esc(NAMES[x])}</a>'
        for x in CODES
    )
    title = doc['title']
    return f"""<!DOCTYPE html>
<html lang="{HREFLANG[code]}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>ClueGrid · {esc(title)}</title>
<link rel="canonical" href="{SITE}{path(page, code)}">
{alternates(page, '')}
<link rel="icon" type="image/png" href="/assets/favicon.png">
<link rel="stylesheet" href="/legal.css">
</head>
<body>
<header class="bar"><a class="brand" href="{path('home', code)}"><img src="/assets/logo.webp" alt="" width="44" height="37">ClueGrid</a><nav aria-label="{esc(labels['legal_nav'])}">{nav}</nav></header>
<main>
<div class="langs">{langs}</div>
<h1>{esc(title)}</h1>
{render(doc, filler(c))}
</main>
<footer><a href="{path('home', code)}">playcluegrid.app</a> · <a href="mailto:{EMAIL}">{EMAIL}</a></footer>
</body>
</html>
"""


def render(doc, fill):
    out = [f'<p class="intro">{fill(doc["intro"])}</p>']
    for heading, paras in doc['sections']:
        out.append(f'<h2>{esc(heading)}</h2>')
        for p in paras:
            # A list is numbered steps.
            if isinstance(p, list):
                out.append('<ol>' + ''.join(f'<li>{fill(i)}</li>' for i in p) + '</ol>')
            else:
                out.append(f'<p>{fill(p)}</p>')
    return '\n'.join(out)


def filler(c):
    operator = esc(c['operator'])
    date = esc(c['updated'])

    def fill(text):
        s = html.escape(text, quote=False)
        # Our own links in the texts (an <a href="/..."> to another page of this site).
        s = re.sub(r'&lt;a href="(/[^"<>]*)"&gt;(.*?)&lt;/a&gt;', r'<a href="\1">\2</a>', s)
        s = s.replace('{controller}', operator).replace('{operator}', operator)
        s = s.replace('{date}', date)
        return s.replace('{email}', f'<a href="mailto:{EMAIL}">{EMAIL}</a>')
    return fill


# ---------------------------------------------------------------- sitemap

def sitemap(lastmod):
    out = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"',
           '        xmlns:xhtml="http://www.w3.org/1999/xhtml">']
    for page in ['home'] + PAGES:
        for code in CODES:
            out.append('  <url>')
            out.append(f'    <loc>{SITE}{path(page, code)}</loc>')
            out.append(f'    <lastmod>{lastmod}</lastmod>')
            out.append(f'    <priority>{"1.0" if page == "home" else "0.5"}</priority>')
            for x in CODES:
                out.append(f'    <xhtml:link rel="alternate" hreflang="{HREFLANG[x]}" href="{SITE}{path(page, x)}"/>')
            out.append(f'    <xhtml:link rel="alternate" hreflang="x-default" href="{SITE}{path(page, "en")}"/>')
            out.append('  </url>')
    out.append('</urlset>')
    return '\n'.join(out) + '\n'


def main():
    write('legal.css', LEGAL_CSS + '\n')
    privacy = json.loads((ROOT / 'scripts' / 'privacy.json').read_text(encoding='utf-8'))
    for code, _, _, privacy_code, _ in LANGS:
        c = load(code)
        build_home(code, c)
        write(file_for('privacy', code), legal_page('privacy', code, c, privacy[privacy_code]))
        write(file_for('terms', code), legal_page('terms', code, c, c['terms']))
        write(file_for('eula', code), legal_page('eula', code, c, c['eula']))
        write(file_for('delete-account', code), legal_page('delete-account', code, c, c['delete']))
    write('sitemap.xml', sitemap(load('en')['lastmod']))


if __name__ == '__main__':
    main()
