#!/usr/bin/env python3
"""Build the localized general-trailers landing pages and category links."""
from __future__ import annotations

from html import escape
from html.parser import HTMLParser
import json
import re
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "catalog-localization"))
import sync_product_category_menus

DATA_DIR = Path(__file__).resolve().parent
BASE_URL = "https://www.scor-sy.de"
TRAILER_IMAGE = "/assets/img/scor-products/trailers/T1.jpg"
TRAILER_ASSET_PATH = "/assets/img/scor-products/trailers"
TRAILER_IMAGE_GROUPS = {
    "flatbed": ("flatbed-2.jpg", "flatbed-1.jpg", "flatbed-3.jpg"),
    "lowbed": tuple(f"lowbed-{i}.jpg" for i in range(1, 4)),
    "tipper": ("tipper-2.jpg", "tipper-1.jpg", "tipper-3.jpg"),
    "skeletal-chassis": ("skeletal-chassis-2.jpg", "skeletal-chassis-1.jpg", "skeletal-chassis-3.jpg"),
    "fence-side-wall": tuple(f"fence-side-wall-{i}.jpg" for i in range(1, 3)),
    "box-refrigerated": ("box-refrigerated-2.jpg", "box-refrigerated-1.jpg", "box-refrigerated-3.jpg"),
    "car-carrier": tuple(f"car-carrier-{i}.jpg" for i in range(1, 3)),
}
LANGS = ("en", "ar", "de", "tr", "fr", "es-419", "pt-br", "af")
HTML_LANG = {"en": "en", "ar": "ar", "de": "de", "tr": "tr", "fr": "fr", "es-419": "es-419", "pt-br": "pt-BR", "af": "af"}
HREFLANG = {**HTML_LANG, "x-default": "en"}
LANG_NAMES = {
    "en": "English", "ar": "العربية", "de": "Deutsch", "tr": "Türkçe",
    "fr": "Français", "es-419": "Español (Latinoamérica)",
    "pt-br": "Português (Brasil)", "af": "Afrikaans",
}
LANG_SHORT = {"en": "EN", "ar": "AR", "de": "DE", "tr": "TR", "fr": "FR", "es-419": "ES-419", "pt-br": "PT-BR", "af": "AF"}
FLAG_PATH = {
    "en": "/assets/img/flags/en.svg", "ar": "/assets/img/flags/syria-new.svg",
    "de": "/assets/img/flags/de.svg", "tr": "/assets/img/flags/tr.svg",
    "fr": "/assets/img/flags/fr.svg", "es-419": "/assets/img/flags/es-419.svg",
    "pt-br": "/assets/img/flags/pt-br.svg", "af": "/assets/img/flags/af.svg",
}
TANKER_LABELS = {
    "en": "Tankers", "ar": "الصهاريج", "de": "Tankauflieger", "tr": "Tankerler",
    "fr": "Citernes", "es-419": "Tanques cisterna", "pt-br": "Semirreboques-tanque",
    "af": "Tanker-sleepwaens",
}
NAV = {
    "en": {"home": "Home", "products": "Products", "contact": "Contact", "language": "Language", "breadcrumb": "Breadcrumb", "skip": "Skip to content", "types": "types"},
    "ar": {"home": "الرئيسية", "products": "المنتجات", "contact": "اتصلوا بنا", "language": "اللغة", "breadcrumb": "مسار التنقل", "skip": "انتقل إلى المحتوى", "types": "أنواع"},
    "de": {"home": "Startseite", "products": "Produkte", "contact": "Kontakt", "language": "Sprache", "breadcrumb": "Brotkrumennavigation", "skip": "Zum Inhalt springen", "types": "Typen"},
    "tr": {"home": "Ana sayfa", "products": "Ürünler", "contact": "İletişim", "language": "Dil", "breadcrumb": "Gezinme yolu", "skip": "İçeriğe geç", "types": "tip"},
    "fr": {"home": "Accueil", "products": "Produits", "contact": "Contact", "language": "Langue", "breadcrumb": "Fil d’Ariane", "skip": "Aller au contenu", "types": "types"},
    "es-419": {"home": "Inicio", "products": "Productos", "contact": "Contacto", "language": "Idioma", "breadcrumb": "Ruta de navegación", "skip": "Saltar al contenido", "types": "tipos"},
    "pt-br": {"home": "Início", "products": "Produtos", "contact": "Contato", "language": "Idioma", "breadcrumb": "Trilha de navegação", "skip": "Pular para o conteúdo", "types": "tipos"},
    "af": {"home": "Tuis", "products": "Produkte", "contact": "Kontak", "language": "Taal", "breadcrumb": "Broodkrummelnavigasie", "skip": "Spring na inhoud", "types": "tipes"},
}

CSS = r"""
:root{color-scheme:light;--ink:#17202c;--muted:#5e6877;--line:#e3e7ed;--paper:#fff;--navy:#172536;--accent:#f3b600;--accent-dark:#d99c00;--radius:18px;--shadow:0 12px 34px rgba(23,32,44,.08)}
*{box-sizing:border-box}html{scroll-behavior:smooth}body{margin:0;background:var(--paper);color:var(--ink);font-family:system-ui,-apple-system,"Segoe UI",Arial,sans-serif;line-height:1.65}a{color:inherit}a:focus-visible,button:focus-visible,summary:focus-visible{outline:3px solid #b78400;outline-offset:3px}.skip-link{position:absolute;inset-inline-start:12px;top:-60px;z-index:30;background:#fff;color:var(--ink);padding:10px 14px;border-radius:8px}.skip-link:focus{top:10px}.site-header{position:relative;z-index:10;background:#fff;border-bottom:1px solid var(--line)}.header-inner{width:min(1180px,calc(100% - 36px));min-height:82px;margin:auto;display:flex;align-items:center;justify-content:space-between;gap:18px;flex-wrap:wrap;padding:12px 0}.brand{display:inline-flex;align-items:center;gap:10px;text-decoration:none;white-space:nowrap}.brand-mark{font-size:1.65rem;font-weight:900;letter-spacing:.055em;color:var(--navy);line-height:1}.brand-mark b{color:var(--accent-dark)}.brand-tagline{font-size:.67rem;letter-spacing:.13em;font-weight:700;color:#667085}.main-nav{display:flex;align-items:center;gap:clamp(9px,1.15vw,17px);flex-wrap:wrap}.main-nav a{text-decoration:none;font-size:.86rem;font-weight:700}.main-nav a:hover{text-decoration:underline;text-decoration-color:var(--accent-dark);text-underline-offset:4px}.language-switcher{position:relative;z-index:20}.language-switcher summary{list-style:none;display:flex;align-items:center;gap:7px;min-height:40px;padding:7px 11px;border:1px solid rgba(217,156,0,.7);border-radius:999px;background:#17202c;color:#f5b400;font-size:.78rem;font-weight:800;cursor:pointer}.language-switcher summary::-webkit-details-marker{display:none}.language-switcher summary img,.language-menu img{display:block;flex:0 0 26px;width:26px;height:17px;object-fit:cover;border:1px solid rgba(16,24,40,.18);border-radius:3px}.language-chevron{font-size:1rem;line-height:1}.language-menu{position:absolute;top:calc(100% + 8px);inset-inline-end:0;display:none;flex-direction:column;min-width:230px;max-height:min(72vh,460px);overflow:auto;padding:7px;border:1px solid var(--line);border-radius:12px;background:#fff;box-shadow:0 16px 38px rgba(23,32,44,.18)}.language-switcher[open] .language-menu{display:flex}.language-menu a{display:flex;align-items:center;gap:10px;min-height:42px;padding:8px 10px;border:1px solid transparent;border-radius:8px;color:#344054;text-decoration:none;font-size:.9rem}.language-menu a:hover,.language-menu a:focus-visible{border-color:var(--accent);background:#fff8df;color:#17202c}.language-menu a[aria-current=page]{background:#fff8df;color:#5a4300;font-weight:800}.container{width:min(1180px,calc(100% - 36px));margin-inline:auto}.breadcrumbs{display:flex;gap:9px;align-items:center;flex-wrap:wrap;padding:18px 0 8px;color:var(--muted);font-size:.84rem}.breadcrumbs a{text-decoration:none}.breadcrumbs a:hover{text-decoration:underline}.breadcrumbs .separator{color:#9aa3af}.breadcrumbs [aria-current=page]{color:var(--ink);font-weight:650}.hero{margin:18px auto 24px;padding:clamp(25px,5vw,54px);border-radius:var(--radius);background:linear-gradient(125deg,#142337,#26364a);color:#fff;box-shadow:var(--shadow);border-bottom:4px solid var(--accent)}.eyebrow{margin:0 0 8px;color:#ffd65b;font-size:.82rem;font-weight:800;letter-spacing:.08em;text-transform:uppercase}.hero h1{margin:0 0 12px;font-size:clamp(2rem,4.4vw,3.3rem);line-height:1.12;letter-spacing:-.025em}.hero-lead{max-width:800px;margin:0;color:#e6ebf2;font-size:1.06rem}.hero-actions{display:flex;gap:10px;flex-wrap:wrap;margin-top:22px}.button{display:inline-flex;align-items:center;justify-content:center;min-height:44px;padding:10px 17px;border-radius:9px;background:var(--accent);color:#17202c;text-decoration:none;font-weight:800;font-size:.9rem;border:1px solid var(--accent);transition:transform .15s ease,background .15s ease}.button:hover{background:#ffd04a;transform:translateY(-1px)}.status-panel{display:grid;grid-template-columns:auto minmax(0,1fr);align-items:start;gap:16px;margin:0 auto 42px;padding:clamp(20px,3vw,30px);border:1px solid var(--line);border-inline-start:5px solid var(--accent);border-radius:14px;background:#fbfcfe}.status-icon{display:grid;place-items:center;width:38px;height:38px;border-radius:50%;background:#fff4cf;color:#705300;font-size:1.3rem;font-weight:900}.status-panel h2{margin:0 0 6px;font-size:clamp(1.15rem,2vw,1.45rem);line-height:1.3}.status-panel p{margin:0;color:var(--muted);font-size:.98rem}.site-footer{margin-top:42px;background:var(--navy);color:#e8edf4}.footer-inner{width:min(1180px,calc(100% - 36px));margin:auto;padding:24px 0;display:flex;align-items:center;justify-content:space-between;gap:16px;flex-wrap:wrap}.footer-brand{font-weight:900;letter-spacing:.05em;color:#fff}.footer-note{font-size:.83rem;color:#cbd3dd;margin:0}.footer-links{display:flex;gap:14px;flex-wrap:wrap}.footer-links a{font-size:.84rem;color:#e8edf4;text-decoration:none}.footer-links a:hover{text-decoration:underline;text-underline-offset:3px}
@media(max-width:960px){.header-inner{justify-content:space-between}.brand{margin-inline-end:auto}.main-nav{order:3;width:100%;justify-content:center;border-top:1px solid var(--line);padding-top:10px}.language-switcher{margin-inline-start:0}.language-menu{inset-inline-end:0}}
@media(max-width:640px){.container,.header-inner,.footer-inner{width:min(100% - 26px,1180px)}.header-inner{gap:12px;padding:12px 0}.brand-mark{font-size:1.45rem}.brand-tagline{font-size:.58rem}.main-nav{gap:12px}.main-nav a{font-size:.82rem}.hero{margin-top:12px}.breadcrumbs{font-size:.78rem}.status-panel{grid-template-columns:1fr;gap:10px}.footer-inner{align-items:flex-start;flex-direction:column}.language-menu{position:fixed;top:68px;inset-inline:13px;min-width:0;max-height:calc(100vh - 88px)}}
@media(prefers-reduced-motion:reduce){html{scroll-behavior:auto}*,*::before,*::after{transition:none!important}}
"""

CSS += r"""
.type-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:20px;margin:0 0 32px}
.type-card{display:flex;min-width:0;flex-direction:column;overflow:hidden;border:1px solid var(--line);border-radius:15px;background:#fff;box-shadow:0 5px 20px rgba(23,32,44,.05)}
.type-card:hover{transform:translateY(-2px);box-shadow:var(--shadow);transition:transform .18s ease,box-shadow .18s ease}
.type-card-photo{display:block;width:100%;height:176px;object-fit:contain;padding:10px 14px;background:#fff;border-bottom:1px solid var(--line)}
.type-photo-gallery{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:7px;padding:0 10px 10px}
.type-card-extra-photo{display:block;width:100%;height:92px;object-fit:contain;padding:4px;border:1px solid var(--line);border-radius:9px;background:#fff}
.photo-note{margin:5px 0 0;color:var(--muted);font-size:.82rem}
.type-card-content{display:flex;flex:1;flex-direction:column;padding:18px 19px 20px}
.type-card h3{margin:0 0 11px;font-size:1.16rem;line-height:1.32}
.type-use{margin:0 0 15px;color:var(--muted);font-size:.92rem}
.field-label{color:var(--ink);font-weight:800}
.type-detail-section{margin-top:8px}
.type-detail-section h4{margin:0 0 6px;font-size:.91rem;line-height:1.35;color:#28384b}
.type-detail-section ul,.common-options{margin:0;padding-inline-start:1.2rem}
.type-detail-section li,.common-options li{margin:0 0 6px;font-size:.88rem;line-height:1.5;overflow-wrap:anywhere}
.customization-panel{margin:26px 0 28px;padding:clamp(20px,3vw,30px);border:1px solid var(--line);border-radius:15px;background:var(--soft)}
.customization-panel h2{margin:0 0 16px;font-size:clamp(1.35rem,2vw,1.8rem);line-height:1.25}
.common-options{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));column-gap:32px;row-gap:3px}
.cta-panel{display:flex;align-items:center;justify-content:space-between;gap:22px;flex-wrap:wrap;margin:28px 0 42px;padding:clamp(21px,3.4vw,34px);border-inline-start:5px solid var(--accent);border-radius:14px;background:#fff9e6}
.cta-copy{flex:1 1 520px;min-width:0}
.cta-panel h2{margin:0 0 7px;font-size:1.25rem;line-height:1.35}
.cta-panel p{margin:0;color:#4b5563}
.cta-panel .button{flex:0 0 auto}
@media(max-width:960px){.type-grid{grid-template-columns:repeat(2,minmax(0,1fr))}.common-options{grid-template-columns:1fr 1fr}}
@media(max-width:640px){.type-grid,.common-options{grid-template-columns:1fr}.type-card-photo{height:156px}.cta-panel{align-items:flex-start;flex-direction:column}}
"""


def e(value: object) -> str:
    return escape(str(value), quote=True)


def locale_path(lang: str, relative: str) -> str:
    return f"/{lang}/{relative.lstrip('/')}"


def absolute_url(path: str) -> str:
    return BASE_URL + path


def trailer_image_paths(slug: str) -> list[str]:
    filenames = TRAILER_IMAGE_GROUPS.get(slug, ())
    if not filenames:
        return [TRAILER_IMAGE]
    return [f"{TRAILER_ASSET_PATH}/{filename}" for filename in filenames]


def load_data(lang: str) -> dict:
    return json.loads((DATA_DIR / f"{lang}.json").read_text(encoding="utf-8"))


def alternates(relative_path: str) -> str:
    lines = []
    for lang in LANGS:
        lines.append(f'<link rel="alternate" hreflang="{HREFLANG[lang]}" href="{e(absolute_url(locale_path(lang, relative_path)))}">')
    lines.append(f'<link rel="alternate" hreflang="x-default" href="{e(absolute_url(locale_path("en", relative_path)))}">')
    return "\n".join(lines)


def head(lang: str, data: dict) -> str:
    relative = "products/trailers.html"
    canonical = absolute_url(locale_path(lang, relative))
    ui = data["ui"]
    title = f"{ui['heroTitle']} | SCOR"
    return f'''<!doctype html>
<html lang="{HTML_LANG[lang]}" dir="{'rtl' if lang == 'ar' else 'ltr'}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#172536">
<title>{e(title)}</title>
<meta name="description" content="{e(ui['metaDescription'])}">
<meta property="og:site_name" content="SCOR">
<meta property="og:type" content="website">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(ui['metaDescription'])}">
<meta property="og:url" content="{e(canonical)}">
<link rel="icon" href="/favicon-16x16.png" sizes="16x16" type="image/png">
<link rel="canonical" href="{e(canonical)}">
{alternates(relative)}
<style>{CSS}</style>
</head>'''


def header(lang: str, data: dict) -> str:
    nav = NAV[lang]
    ui = data["ui"]
    current_relative = "products/trailers.html"
    home_href = "/" if lang == "en" else f"/{lang}/"
    products_href = locale_path(lang, "products.html")
    tanker_href = locale_path(lang, "products/tankers.html")
    trailer_href = locale_path(lang, current_relative)
    contact_href = locale_path(lang, "contact.html")
    language_items = []
    for other in LANGS:
        current = ' aria-current="page"' if other == lang else ""
        language_items.append(
            f'<a href="{e(locale_path(other, current_relative))}" hreflang="{HREFLANG[other]}" lang="{HTML_LANG[other]}"{current}>'
            f'<img src="{e(FLAG_PATH[other])}" alt="" width="26" height="17" decoding="async"><span>{e(LANG_NAMES[other])}</span></a>'
        )
    return f'''<a class="skip-link" href="#main">{e(nav['skip'])}</a>
<header class="site-header"><div class="header-inner">
  <a class="brand" href="{e(home_href)}" aria-label="SCOR"><span class="brand-mark">SC<b>O</b>R</span><span class="brand-tagline">STAY AHEAD</span></a>
  <nav class="main-nav" aria-label="{e(nav['products'])}">
    <a href="{e(home_href)}">{e(nav['home'])}</a><a href="{e(products_href)}">{e(nav['products'])}</a>
    <a href="{e(tanker_href)}">{e(TANKER_LABELS[lang])}</a><a href="{e(trailer_href)}" aria-current="page">{e(ui['category'])}</a>
    <a href="{e(contact_href)}">{e(nav['contact'])}</a>
  </nav>
  <details class="language-switcher" aria-label="{e(nav['language'])}">
    <summary aria-label="{e(nav['language'])}"><img src="{e(FLAG_PATH[lang])}" alt="" width="26" height="17"><span>{e(LANG_SHORT[lang])}</span><span class="language-chevron" aria-hidden="true">⌄</span></summary>
    <nav class="language-menu" aria-label="{e(nav['language'])}">{''.join(language_items)}</nav>
  </details>
</div></header>'''


def render_page(lang: str, data: dict) -> str:
    ui = data["ui"]
    nav = NAV[lang]
    home_href = "/" if lang == "en" else f"/{lang}/"
    products_href = locale_path(lang, "products.html")
    contact_href = locale_path(lang, "contact.html")
    tanker_href = locale_path(lang, "products/tankers.html")
    cards = []
    for index, item in enumerate(data["types"]):
        specs = "".join(f'<li dir="auto">{e(value)}</li>' for value in item["specs"])
        features = "".join(f'<li dir="auto">{e(value)}</li>' for value in item["features"])
        loading = "eager" if index == 0 else "lazy"
        image_paths = trailer_image_paths(item["slug"])
        image_alt = item["name"] if item["slug"] in TRAILER_IMAGE_GROUPS else ui["photoAlt"]
        extra_photos = []
        for view_number, image_path in enumerate(image_paths[1:], start=2):
            alt_text = f"{item['name']} — {ui['photoView']} {view_number}"
            extra_photos.append(
                f'''<img class="type-card-extra-photo" src="{e(image_path)}" alt="{e(alt_text)}" loading="lazy" decoding="async">'''
            )
        extra_photo_markup = f'''<div class="type-photo-gallery">{"".join(extra_photos)}</div>''' if extra_photos else ""
        extra_photo_block = f"\n  {extra_photo_markup}" if extra_photo_markup else ""
        cards.append(f'''<article class="type-card" id="{e(item['slug'])}">
  <img class="type-card-photo" src="{e(image_paths[0])}" alt="{e(image_alt)}" width="2079" height="765" decoding="async" loading="{loading}">{extra_photo_block}
  <div class="type-card-content">
    <h3>{e(item['name'])}</h3>
    <p class="type-use"><span class="field-label">{e(ui['use'])}:</span> {e(item['use'])}</p>
    <section class="type-detail-section" aria-label="{e(ui['specifications'])}">
      <h4>{e(ui['specifications'])}</h4><ul>{specs}</ul>
    </section>
    <section class="type-detail-section" aria-label="{e(ui['features'])}">
      <h4>{e(ui['features'])}</h4><ul>{features}</ul>
    </section>
  </div>
</article>''')
    common_options = "".join(f'<li dir="auto">{e(value)}</li>' for value in ui["commonOptions"])
    return f'''{head(lang, data)}
<body>
{header(lang, data)}
<main id="main" class="container">
  <nav class="breadcrumbs" aria-label="{e(nav['breadcrumb'])}">
    <a href="{e(home_href)}">{e(nav['home'])}</a><span class="separator" aria-hidden="true">›</span>
    <a href="{e(products_href)}">{e(nav['products'])}</a><span class="separator" aria-hidden="true">›</span>
    <span aria-current="page">{e(ui['category'])}</span>
  </nav>
  <section class="hero" aria-labelledby="page-title">
    <p class="eyebrow">{e(ui['allTypes'])}</p>
    <h1 id="page-title">{e(ui['heroTitle'])}</h1>
    <p class="hero-lead">{e(ui['description'])}</p>
    <div class="hero-actions"><a class="button" href="{e(contact_href)}">{e(ui['requestQuote'])}</a></div>
  </section>
  <section aria-labelledby="types-title">
    <div class="section-heading"><h2 id="types-title">{e(ui['allTypes'])}</h2><p>{len(data['types'])} {e(NAV[lang]['types'])}</p></div>
    <p class="photo-note">{e(ui['photoNote'])}</p>
    <div class="type-grid">{''.join(cards)}</div>
  </section>
  <section class="customization-panel" aria-labelledby="customization-title">
    <h2 id="customization-title">{e(ui['commonOptionsTitle'])}</h2>
    <ul class="common-options">{common_options}</ul>
  </section>
  <section class="cta-panel" aria-labelledby="axle-weight-title">
    <div class="cta-copy">
      <h2 id="axle-weight-title">{e(ui['axleWeightTitle'])}</h2>
      <p>{e(ui['axleWeightNote'])}</p>
    </div>
    <a class="button" href="{e(contact_href)}">{e(ui['requestQuote'])}</a>
  </section>
</main>
<footer class="site-footer"><div class="footer-inner">
  <span class="footer-brand">SCOR · STAY AHEAD</span><p class="footer-note">{e(ui['category'])}</p>
  <nav class="footer-links" aria-label="{e(nav['products'])}"><a href="{e(tanker_href)}">{e(TANKER_LABELS[lang])}</a><a href="{e(contact_href)}">{e(nav['contact'])}</a></nav>
</div></footer>
</body>
</html>
'''


class ListClosingLocator(HTMLParser):
    """Locate a top-level category list in an existing legacy page."""
    VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}

    def __init__(self, raw: str, target: str):
        super().__init__(convert_charrefs=False)
        self.raw = raw
        self.target = target
        self.stack: list[str] = []
        self.active = False
        self.list_depth: int | None = None
        self.position: int | None = None
        self.line_starts = [0]
        self.line_starts.extend(i + 1 for i, char in enumerate(raw) if char == "\n")

    def _offset(self) -> int:
        line, column = self.getpos()
        return self.line_starts[line - 1] + column

    def handle_starttag(self, tag: str, attrs):
        attrs = dict(attrs)
        if self.target == "homepage" and tag == "section" and attrs.get("id") == "productGroups":
            self.active = True
        elif self.target == "products" and tag == "div" and attrs.get("id") == "products":
            self.active = True
        if tag not in self.VOID:
            self.stack.append(tag)
        if self.active and self.list_depth is None and tag == "ul":
            classes = set((attrs.get("class") or "").split())
            if self.target != "homepage" or "productGroups" in classes:
                self.list_depth = len(self.stack)

    def handle_endtag(self, tag: str):
        if self.list_depth is not None and tag == "ul" and len(self.stack) == self.list_depth:
            self.position = self._offset()
            self.list_depth = None
            self.active = False
        for index in range(len(self.stack) - 1, -1, -1):
            if self.stack[index] == tag:
                del self.stack[index:]
                break


def insertion_point(raw: str, target: str) -> int:
    parser = ListClosingLocator(raw, target)
    parser.feed(raw)
    parser.close()
    if parser.position is None:
        raise RuntimeError(f"Could not locate category list for {target}")
    return parser.position


def upsert_card(raw: str, marker: str, card: str, target: str) -> str:
    marker_pos = raw.find(marker)
    if marker_pos >= 0:
        start = raw.rfind("<li", 0, marker_pos)
        if start < 0:
            raise RuntimeError(f"Could not update existing {target} trailer card")
        depth = 0
        end = None
        for match in re.finditer(r"<li\b[^>]*>|</li\s*>", raw[start:], re.I):
            if match.group(0).lower().startswith("</"):
                depth -= 1
            else:
                depth += 1
            if depth == 0:
                end = start + match.end()
                break
        if end is None:
            raise RuntimeError(f"Could not find the matching closing tag for the {target} trailer card")
        return raw[:start] + card + raw[end:]
    point = insertion_point(raw, target)
    return raw[:point] + card + raw[point:]


def product_card_style() -> str:
    return '''<style id="scor-trailer-category-card-style">
#products li.scor-trailer-category-card .scor-trailer-product-photo{display:block!important;width:100%!important;height:210px!important;min-height:210px!important;max-height:210px!important;padding:12px!important;object-fit:contain!important;background:#fff!important;box-sizing:border-box!important}
#products li.scor-trailer-category-card .scor-trailer-type-list{margin:0;padding-inline-start:1.2rem;color:#505b6b;font-size:13px;line-height:1.45}
#products li.scor-trailer-category-card .scor-trailer-type-list li{margin:0 0 4px}
</style>'''


def upsert_product_card_style(raw: str) -> str:
    style = product_card_style()
    pattern = re.compile(r'<style\b(?=[^>]*\bid="scor-trailer-category-card-style")[^>]*>.*?</style>', re.S)
    if pattern.search(raw):
        return pattern.sub(lambda _match: style, raw, count=1)
    if "</head>" not in raw:
        raise RuntimeError("Could not locate the head for the trailer-card style")
    return raw.replace("</head>", style + "\n</head>", 1)


def home_card(lang: str, data: dict) -> str:
    ui = data["ui"]
    href = locale_path(lang, "products/trailers.html")
    return f'''<li class="columns small-3 scor-trailer-category-card" data-scor-trailer-card="home"><div class="transition"><div class="title"><a href="{e(href)}">{e(ui['category'])}</a></div><div class="sub">{e(ui['allTypes'])}</div><div class="image"><a href="{e(href)}" aria-label="{e(ui['category'])}"><img class="scor-trailer-home-photo" src="{e(TRAILER_IMAGE)}" alt="{e(ui['photoAlt'])}" width="2079" height="765" decoding="async" loading="eager"></a></div></div></li>'''


def products_card(data: dict) -> str:
    ui = data["ui"]
    href = "products/trailers.html"
    type_items = "".join(f'<li>{e(item["name"])}</li>' for item in data["types"])
    return f'''<li class="product scor-trailer-category-card" data-scor-trailer-card="products"><div class="row"><div class="columns small-12 medium-4 large-3"><a href="{e(href)}" aria-label="{e(ui['category'])}"><img class="scor-trailer-product-photo" src="{e(TRAILER_IMAGE)}" alt="{e(ui['photoAlt'])}" width="2079" height="765" decoding="async" loading="lazy"></a></div><div class="columns small-12 medium-8 large-9"><div class="row info"><div class="columns small-12 medium-12 large-6"><a class="name" href="{e(href)}">{e(ui['category'])}</a><div class="description">{e(ui['description'])}<br><strong>{e(ui['cardSubtitle'])}</strong></div><div class="buttons" style="margin-top:14px"><a class="button" href="{e(href)}">{e(ui['viewCategory'])}</a></div></div><div class="columns small-12 medium-12 large-6"><ul class="scor-trailer-type-list">{type_items}</ul></div></div></div></div></li>'''


def add_category_cards(lang: str, data: dict[str, str]) -> None:
    home = ROOT / ("index.html" if lang == "en" else f"{lang}/index.html")
    raw = home.read_text(encoding="utf-8")
    raw = upsert_card(raw, 'data-scor-trailer-card="home"', home_card(lang, data), "homepage")
    home.write_text(raw, encoding="utf-8")

    products = ROOT / lang / "products.html"
    raw = products.read_text(encoding="utf-8")
    raw = upsert_card(raw, 'data-scor-trailer-card="products"', products_card(data), "products")
    raw = upsert_product_card_style(raw)
    products.write_text(raw, encoding="utf-8")


def sitemap_entries() -> str:
    blocks = []
    relative = "products/trailers.html"
    for lang in LANGS:
        loc = absolute_url(locale_path(lang, relative))
        lines = ["  <url>", f"    <loc>{e(loc)}</loc>"]
        for other in LANGS:
            alt = absolute_url(locale_path(other, relative))
            lines.append(f'    <xhtml:link rel="alternate" hreflang="{HREFLANG[other]}" href="{e(alt)}" />')
        lines.append(f'    <xhtml:link rel="alternate" hreflang="x-default" href="{e(absolute_url(locale_path("en", relative)))}" />')
        lines.append("  </url>")
        blocks.append("\n".join(lines))
    return "\n".join(blocks)


def update_sitemap(path: Path) -> None:
    raw = path.read_text(encoding="utf-8")
    marker = "<!-- SCOR general trailers category pages -->"
    closing = "</urlset>"
    if closing not in raw:
        raise RuntimeError(f"Missing urlset closing tag in {path}")
    marker_pos = raw.find(marker)
    if marker_pos >= 0:
        start = raw.rfind("\n", 0, marker_pos) + 1
        end = raw.find(closing, marker_pos)
        block = f"  {marker}\n{sitemap_entries()}\n"
        raw = raw[:start] + block + raw[end:]
    else:
        additions = f"\n  {marker}\n{sitemap_entries()}\n"
        raw = raw.replace(closing, additions + closing, 1)
    path.write_text(raw, encoding="utf-8")


def validate_data() -> dict[str, dict]:
    data = {lang: load_data(lang) for lang in LANGS}
    required_ui = {
        "category", "heroTitle", "cardSubtitle", "description", "allTypes", "use",
        "specifications", "features", "viewCategory", "requestQuote", "back",
        "commonOptionsTitle", "commonOptions", "axleWeightTitle", "axleWeightNote",
        "photoNote", "photoAlt", "photoView", "contact", "metaDescription",
    }
    reference_slugs = [
        "flatbed", "lowbed", "tipper", "skeletal-chassis", "fence-side-wall",
        "box-refrigerated", "car-carrier",
    ]
    unknown_image_slugs = set(TRAILER_IMAGE_GROUPS) - set(reference_slugs)
    if unknown_image_slugs:
        raise ValueError(f"Photo mapping contains unknown trailer types: {sorted(unknown_image_slugs)}")
    missing_image_slugs = set(reference_slugs) - set(TRAILER_IMAGE_GROUPS)
    if missing_image_slugs:
        raise ValueError(f"Photo mapping is missing trailer types: {sorted(missing_image_slugs)}")
    asset_dir = ROOT / "assets" / "img" / "scor-products" / "trailers"
    for filenames in TRAILER_IMAGE_GROUPS.values():
        for filename in filenames:
            if not (asset_dir / filename).is_file():
                raise FileNotFoundError(f"Missing supplied trailer photo: {asset_dir / filename}")
    for lang, locale_data in data.items():
        missing = required_ui - set(locale_data.get("ui", {}))
        if missing:
            raise ValueError(f"{lang}: missing UI fields: {sorted(missing)}")
        ui = locale_data["ui"]
        if len(ui["commonOptions"]) != 6:
            raise ValueError(f"{lang}: expected six common customization options")
        items = locale_data.get("types", [])
        if [item.get("slug") for item in items] != reference_slugs:
            raise ValueError(f"{lang}: expected the same seven trailer types in the approved order")
        for item in items:
            if not item.get("name") or not item.get("use") or not item.get("specs") or not item.get("features"):
                raise ValueError(f"{lang}/{item.get('slug')}: incomplete type content")
    return data


def main() -> None:
    data = validate_data()
    for lang in LANGS:
        out = ROOT / lang / "products" / "trailers.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(render_page(lang, data[lang]), encoding="utf-8")
        add_category_cards(lang, data[lang])
        print(f"{out.relative_to(ROOT)}: page written; homepage and products cards updated")
    update_sitemap(ROOT / "sitemap.xml")
    update_sitemap(ROOT / "sitemap-products.xml")
    sync_product_category_menus.sync_product_category_menus(ROOT)
    print("Updated the localized trailer category pages and both XML sitemaps.")


if __name__ == "__main__":
    main()
