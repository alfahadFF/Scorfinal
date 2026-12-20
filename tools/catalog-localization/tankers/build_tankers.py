#!/usr/bin/env python3
"""Build the localized tanker category and type pages (local-only)."""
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
TANKER_IMAGE = "/assets/img/scor-products/tankers/TANK-1.jpg"
TANKER_ASSET_PATH = "/assets/img/scor-products/tankers"
TANKER_IMAGE_GROUPS = {
    "asphalt-bitumen-tanker": tuple(f"asphalt-bitumen-tanker-{i}.jpg" for i in range(1, 5)),
    "dry-bulk-cement-tanker": tuple(f"dry-bulk-cement-tanker-{i}.jpg" for i in range(1, 6)),
    "chemical-tanker": tuple(f"chemical-tanker-{i}.jpg" for i in range(1, 6)),
    "crude-oil-tanker": tuple(f"crude-oil-tanker-{i}.jpg" for i in range(1, 6)),
    "food-grade-tanker": ("food-grade-tanker-1.jpg",),
}
LANGS = ("en", "ar", "de", "tr", "fr", "es-419", "pt-br", "af")
HTML_LANG = {"en": "en", "ar": "ar", "de": "de", "tr": "tr", "fr": "fr", "es-419": "es-419", "pt-br": "pt-BR", "af": "af"}
HREFLANG = {**HTML_LANG, "x-default": "en"}
OG_LOCALE = {"en": "en_US", "ar": "ar_SY", "de": "de_DE", "tr": "tr_TR", "fr": "fr_FR", "es-419": "es_419", "pt-br": "pt_BR", "af": "af_ZA"}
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
TRAILER_LABELS = {
    "en": "Trailers", "ar": "المقطورات", "de": "Anhänger", "tr": "Römorklar",
    "fr": "Remorques", "es-419": "Remolques", "pt-br": "Reboques", "af": "Sleepwaens",
}
NAV = {
    "en": {"home": "Home", "products": "Products", "contact": "Contact", "language": "Language", "breadcrumb": "Breadcrumb", "overview": "Overview", "types": "Types", "skip": "Skip to content"},
    "ar": {"home": "الرئيسية", "products": "المنتجات", "contact": "اتصل بنا", "language": "اللغة", "breadcrumb": "مسار التنقل", "overview": "نبذة عامة", "types": "الأنواع", "skip": "انتقل إلى المحتوى"},
    "de": {"home": "Startseite", "products": "Produkte", "contact": "Kontakt", "language": "Sprache", "breadcrumb": "Brotkrumennavigation", "overview": "Überblick", "types": "Typen", "skip": "Zum Inhalt springen"},
    "tr": {"home": "Ana sayfa", "products": "Ürünler", "contact": "İletişim", "language": "Dil", "breadcrumb": "Gezinme yolu", "overview": "Genel bakış", "types": "Türler", "skip": "İçeriğe geç"},
    "fr": {"home": "Accueil", "products": "Produits", "contact": "Contact", "language": "Langue", "breadcrumb": "Fil d’Ariane", "overview": "Présentation", "types": "Types", "skip": "Aller au contenu"},
    "es-419": {"home": "Inicio", "products": "Productos", "contact": "Contacto", "language": "Idioma", "breadcrumb": "Ruta de navegación", "overview": "Descripción general", "types": "Tipos", "skip": "Saltar al contenido"},
    "pt-br": {"home": "Início", "products": "Produtos", "contact": "Contato", "language": "Idioma", "breadcrumb": "Trilha de navegação", "overview": "Visão geral", "types": "Tipos", "skip": "Pular para o conteúdo"},
    "af": {"home": "Tuis", "products": "Produkte", "contact": "Kontak", "language": "Taal", "breadcrumb": "Broodkrummelnavigasie", "overview": "Oorsig", "types": "Tipes", "skip": "Spring na inhoud"},
}

CSS = r"""
:root{color-scheme:light;--ink:#17202c;--muted:#5e6877;--line:#e3e7ed;--paper:#fff;--soft:#f5f7fa;--navy:#172536;--accent:#f3b600;--accent-dark:#d99c00;--radius:18px;--shadow:0 12px 34px rgba(23,32,44,.08)}
*{box-sizing:border-box}html{scroll-behavior:smooth}body{margin:0;background:var(--paper);color:var(--ink);font-family:system-ui,-apple-system,"Segoe UI",Arial,sans-serif;line-height:1.65}a{color:inherit}a:focus-visible,button:focus-visible{outline:3px solid #b78400;outline-offset:3px}.skip-link{position:absolute;inset-inline-start:12px;top:-60px;z-index:20;background:#fff;color:var(--ink);padding:10px 14px;border-radius:8px}.skip-link:focus{top:10px}.site-header{background:#fff;border-bottom:1px solid var(--line)}.header-inner{width:min(1180px,calc(100% - 36px));min-height:82px;margin:auto;display:flex;align-items:center;justify-content:space-between;gap:18px;flex-wrap:wrap;padding:12px 0}.brand{display:inline-flex;align-items:center;gap:10px;text-decoration:none;white-space:nowrap}.brand-mark{font-size:1.65rem;font-weight:900;letter-spacing:.055em;color:var(--navy);line-height:1}.brand-mark b{color:var(--accent-dark)}.brand-tagline{font-size:.67rem;letter-spacing:.13em;font-weight:700;color:#667085}.main-nav,.language-links{display:flex;align-items:center;gap:clamp(10px,1.4vw,20px);flex-wrap:wrap}.main-nav a,.language-links a{text-decoration:none;font-size:.88rem;font-weight:650}.main-nav a:hover,.language-links a:hover{text-decoration:underline;text-decoration-color:var(--accent-dark);text-underline-offset:4px}.language-links{gap:8px 10px}.language-links a{font-size:.72rem;color:#596579}.language-links a[aria-current=page]{color:var(--ink);font-weight:850;text-decoration:underline;text-decoration-color:var(--accent);text-underline-offset:4px}.container{width:min(1180px,calc(100% - 36px));margin-inline:auto}.breadcrumbs{display:flex;gap:9px;align-items:center;flex-wrap:wrap;padding:18px 0 8px;color:var(--muted);font-size:.84rem}.breadcrumbs a{text-decoration:none}.breadcrumbs a:hover{text-decoration:underline}.breadcrumbs .separator{color:#9aa3af}.breadcrumbs [aria-current=page]{color:var(--ink);font-weight:650}.hero{margin:18px auto 34px;padding:clamp(24px,5vw,54px);border-radius:var(--radius);background:linear-gradient(125deg,#142337,#26364a);color:#fff;box-shadow:var(--shadow)}.eyebrow{margin:0 0 8px;color:#ffd65b;font-size:.82rem;font-weight:750;letter-spacing:.08em;text-transform:uppercase}.hero h1,.detail-copy h1{margin:0 0 12px;font-size:clamp(2rem,4.4vw,3.3rem);line-height:1.12;letter-spacing:-.025em}.hero-lead{max-width:780px;margin:0;color:#e6ebf2;font-size:1.06rem}.hero-row{display:flex;align-items:flex-end;justify-content:space-between;gap:24px;flex-wrap:wrap}.hero-actions,.detail-actions{display:flex;gap:10px;flex-wrap:wrap;margin-top:22px}.button{display:inline-flex;align-items:center;justify-content:center;min-height:44px;padding:10px 17px;border-radius:9px;background:var(--accent);color:#17202c;text-decoration:none;font-weight:800;font-size:.9rem;border:1px solid var(--accent);transition:transform .15s ease,background .15s ease}.button:hover{background:#ffd04a;transform:translateY(-1px)}.button.secondary{background:transparent;border-color:rgba(255,255,255,.48);color:#fff}.button.secondary:hover{background:rgba(255,255,255,.1)}.button.light{background:#fff;border-color:var(--line);color:var(--ink)}.section-heading{display:flex;justify-content:space-between;align-items:baseline;gap:18px;margin:0 0 18px}.section-heading h2{font-size:clamp(1.35rem,2vw,1.8rem);margin:0;line-height:1.25}.section-heading p{margin:0;color:var(--muted);font-size:.9rem}.type-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:20px;margin:0 0 30px}.type-card{overflow:hidden;border:1px solid var(--line);border-radius:14px;background:#fff;box-shadow:0 5px 20px rgba(23,32,44,.045);display:flex;flex-direction:column;min-width:0}.type-card:hover{box-shadow:var(--shadow);transform:translateY(-2px);transition:box-shadow .18s ease,transform .18s ease}.photo-pending{display:flex;min-height:168px;align-items:center;justify-content:center;padding:20px;text-align:center;border:1px dashed #a9b3c0;border-radius:12px;background:repeating-linear-gradient(135deg,#f6f8fb 0,#f6f8fb 14px,#eef2f6 14px,#eef2f6 28px);color:#586577;font-size:.92rem;font-weight:700}.type-card>.photo-pending{border:0;border-radius:0;min-height:158px}.tanker-photo{display:block;width:100%;object-fit:contain;background:#fff}.type-card>.tanker-photo{height:158px;min-height:158px;padding:10px}.detail-hero>.tanker-photo{height:220px;min-height:220px;padding:10px}.image-gallery{margin:0 0 24px}.image-gallery h2{margin:0 0 14px;font-size:clamp(1.25rem,2vw,1.65rem);line-height:1.3}.tanker-gallery{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:16px}.tanker-gallery figure{margin:0;overflow:hidden;border:1px solid var(--line);border-radius:12px;background:#fff;box-shadow:0 5px 18px rgba(23,32,44,.04)}.tanker-gallery img{display:block;width:100%;height:220px;object-fit:contain;background:#fff;padding:8px}.tanker-gallery figcaption{padding:0 12px 12px;text-align:center;color:var(--muted);font-size:.82rem}.type-card-content{padding:18px 19px 20px;display:flex;flex:1;flex-direction:column;align-items:flex-start}.type-capacity{display:inline-block;margin:0 0 10px;padding:4px 9px;border-radius:999px;background:#fff7df;color:#624900;font-size:.75rem;font-weight:750;line-height:1.45}.type-card h3{margin:0 0 8px;font-size:1.13rem;line-height:1.3}.type-card h3 a{text-decoration:none}.type-card h3 a:hover{text-decoration:underline;text-decoration-color:var(--accent-dark);text-underline-offset:3px}.type-card p.summary{margin:0 0 16px;color:var(--muted);font-size:.91rem}.text-link{margin-top:auto;display:inline-flex;gap:7px;align-items:center;font-weight:800;color:#233a54;text-decoration:none;font-size:.9rem}.text-link:hover{text-decoration:underline;text-decoration-color:var(--accent-dark);text-underline-offset:4px}.notice{margin:28px 0 40px;padding:15px 18px;border-inline-start:4px solid var(--accent);background:#fff9e6;border-radius:8px;color:#433718;font-size:.92rem}.detail-hero{display:grid;grid-template-columns:minmax(0,1.35fr) minmax(250px,.75fr);gap:clamp(20px,4vw,42px);align-items:center;margin:18px auto 28px;padding:clamp(22px,4.5vw,46px);background:#f6f8fb;border:1px solid var(--line);border-radius:var(--radius)}.detail-copy h1{color:var(--ink)}.detail-copy .summary{max-width:700px;margin:0;color:var(--muted);font-size:1.04rem}.detail-hero .photo-pending{min-height:220px}.detail-actions .button.secondary{color:var(--ink);border-color:#cbd3dd}.detail-actions .button.secondary:hover{background:#fff}.content-grid{display:grid;grid-template-columns:1fr 1fr;gap:20px;margin:0 0 24px}.content-panel{border:1px solid var(--line);border-radius:14px;padding:clamp(19px,3vw,28px);background:#fff}.content-panel h2{margin:0 0 17px;font-size:1.32rem;line-height:1.3}.content-panel ul{margin:0;padding-inline-start:1.25rem}.content-panel li{margin:0 0 12px;padding-inline-start:3px;color:#2c3644}.content-panel li:last-child{margin-bottom:0}.spec-panel{background:#fbfcfe}.detail-footer-cta{margin:20px 0 42px;padding:22px 24px;border-radius:14px;background:#f5f7fa;display:flex;align-items:center;justify-content:space-between;gap:16px;flex-wrap:wrap}.detail-footer-cta p{margin:0;color:var(--muted)}.site-footer{margin-top:42px;background:var(--navy);color:#e8edf4}.footer-inner{width:min(1180px,calc(100% - 36px));margin:auto;padding:24px 0;display:flex;align-items:center;justify-content:space-between;gap:16px;flex-wrap:wrap}.footer-brand{font-weight:900;letter-spacing:.05em;color:#fff}.footer-note{font-size:.83rem;color:#cbd3dd;margin:0}.footer-links{display:flex;gap:14px;flex-wrap:wrap}.footer-links a{font-size:.84rem;color:#e8edf4;text-decoration:none}.footer-links a:hover{text-decoration:underline;text-underline-offset:3px}
@media(max-width:960px){.type-grid{grid-template-columns:repeat(2,minmax(0,1fr))}.tanker-gallery{grid-template-columns:repeat(2,minmax(0,1fr))}.header-inner{justify-content:center}.main-nav{order:2}.language-links{justify-content:center}}
@media(max-width:640px){.container,.header-inner,.footer-inner{width:min(100% - 26px,1180px)}.header-inner{gap:12px;padding:14px 0}.brand{margin-inline-end:auto}.main-nav{width:100%;justify-content:center;order:3;border-top:1px solid var(--line);padding-top:10px}.language-links{width:100%;justify-content:center;order:4}.type-grid,.content-grid,.detail-hero,.tanker-gallery{grid-template-columns:1fr}.hero-row{align-items:flex-start}.section-heading{align-items:flex-start;flex-direction:column;gap:4px}.detail-hero .photo-pending{min-height:160px}.detail-hero>.tanker-photo{height:160px;min-height:160px}.detail-footer-cta{align-items:flex-start;flex-direction:column}.breadcrumbs{font-size:.78rem}.type-card>.photo-pending{min-height:138px}}
@media(prefers-reduced-motion:reduce){html{scroll-behavior:auto}*,*::before,*::after{transition:none!important}}
"""

LANGUAGE_SWITCHER_CSS = r"""
.language-switcher{position:relative;z-index:20}.language-switcher summary{list-style:none;display:flex;align-items:center;gap:7px;min-height:40px;padding:7px 11px;border:1px solid rgba(217,156,0,.7);border-radius:999px;background:#17202c;color:#f5b400;font-size:.78rem;font-weight:800;cursor:pointer}.language-switcher summary::-webkit-details-marker{display:none}.language-switcher summary img,.language-menu img{display:block;flex:0 0 26px;width:26px;height:17px;object-fit:cover;border:1px solid rgba(16,24,40,.18);border-radius:3px}.language-chevron{font-size:1rem;line-height:1}.language-menu{position:absolute;top:calc(100% + 8px);inset-inline-end:0;display:none;flex-direction:column;min-width:230px;max-height:min(72vh,460px);overflow:auto;padding:7px;border:1px solid var(--line);border-radius:12px;background:#fff;box-shadow:0 16px 38px rgba(23,32,44,.18);z-index:30}.language-switcher[open] .language-menu{display:flex}.language-menu a{display:flex;align-items:center;gap:10px;min-height:42px;padding:8px 10px;border:1px solid transparent;border-radius:8px;color:#344054;text-decoration:none;font-size:.9rem}.language-menu a:hover,.language-menu a:focus-visible{border-color:var(--accent);background:#fff8df;color:#17202c}.language-menu a[aria-current=page]{background:#fff8df;color:#5a4300;font-weight:800}@media(max-width:640px){.language-menu{position:fixed;top:68px;inset-inline:13px;min-width:0;max-height:calc(100vh - 88px)}}
"""


def e(value: object) -> str:
    return escape(str(value), quote=True)


def locale_path(lang: str, relative: str) -> str:
    return f"/{lang}/{relative.lstrip('/')}"


def absolute_url(path: str) -> str:
    return BASE_URL + path


def tanker_image_paths(slug: str) -> list[str]:
    filenames = TANKER_IMAGE_GROUPS.get(slug, ())
    if not filenames:
        return [TANKER_IMAGE]
    return [f"{TANKER_ASSET_PATH}/{filename}" for filename in filenames]


def alternates(relative_path: str) -> str:
    lines = []
    for lang in LANGS:
        lines.append(f'<link rel="alternate" hreflang="{HREFLANG[lang]}" href="{e(absolute_url(locale_path(lang, relative_path)))}">')
    lines.append(f'<link rel="alternate" hreflang="x-default" href="{e(absolute_url(locale_path("en", relative_path)))}">')
    return "\n".join(lines)


def head(lang: str, relative_path: str, title: str, description: str, page_type: str = "website") -> str:
    canonical = absolute_url(locale_path(lang, relative_path))
    title_escaped = e(title)
    description_escaped = e(description)
    return f'''<!doctype html>
<html lang="{HTML_LANG[lang]}" dir="{'rtl' if lang == 'ar' else 'ltr'}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#172536">
<title>{title_escaped}</title>
<meta name="description" content="{description_escaped}">
<meta property="og:site_name" content="SCOR">
<meta property="og:type" content="{page_type}">
<meta property="og:title" content="{title_escaped}">
<meta property="og:description" content="{description_escaped}">
<meta property="og:url" content="{e(canonical)}">
<meta property="og:locale" content="{OG_LOCALE[lang]}">
<meta name="twitter:card" content="summary">
<meta name="twitter:title" content="{title_escaped}">
<meta name="twitter:description" content="{description_escaped}">
<link rel="icon" href="/favicon-16x16.png" sizes="16x16" type="image/png">
<link rel="canonical" href="{e(canonical)}">
{alternates(relative_path)}
<style>{CSS}{LANGUAGE_SWITCHER_CSS}</style>
</head>'''


def header(lang: str, current_relative: str, ui: dict[str, str]) -> str:
    nav = NAV[lang]
    home_href = "/" if lang == "en" else f"/{lang}/"
    products_href = locale_path(lang, "products.html")
    tanker_href = locale_path(lang, "products/tankers.html")
    trailer_href = locale_path(lang, "products/trailers.html")
    contact_href = locale_path(lang, "contact.html")
    language_items = []
    for other in LANGS:
        href = locale_path(other, current_relative)
        current = ' aria-current="page"' if other == lang else ""
        language_items.append(
            f'<a href="{e(href)}" hreflang="{HREFLANG[other]}" lang="{HTML_LANG[other]}" title="{e(LANG_NAMES[other])}"{current}>'
            f'<img src="{e(FLAG_PATH[other])}" alt="" width="26" height="17"><span>{e(LANG_NAMES[other])}</span></a>'
        )
    return f'''<a class="skip-link" href="#main">{e(nav['skip'])}</a>
<header class="site-header">
  <div class="header-inner">
    <a class="brand" href="{e(home_href)}" aria-label="SCOR">
      <span class="brand-mark">SC<b>O</b>R</span><span class="brand-tagline">STAY AHEAD</span>
    </a>
    <nav class="main-nav" aria-label="{e(nav['products'])}">
      <a href="{e(home_href)}">{e(nav['home'])}</a>
      <a href="{e(products_href)}">{e(nav['products'])}</a>
      <a href="{e(tanker_href)}">{e(ui['category'])}</a>
      <a href="{e(trailer_href)}">{e(TRAILER_LABELS[lang])}</a>
      <a href="{e(contact_href)}">{e(nav['contact'])}</a>
    </nav>
    <details class="language-switcher" aria-label="{e(nav['language'])}">
      <summary><img src="{e(FLAG_PATH[lang])}" alt="" width="26" height="17"><span>{e(LANG_SHORT[lang])}</span><span class="language-chevron" aria-hidden="true">⌄</span></summary>
      <nav class="language-menu" aria-label="{e(nav['language'])}">{''.join(language_items)}</nav>
    </details>
  </div>
</header>'''


def breadcrumb(lang: str, ui: dict[str, str], detail_name: str | None = None) -> str:
    nav = NAV[lang]
    home_href = "/" if lang == "en" else f"/{lang}/"
    products_href = locale_path(lang, "products.html")
    category_href = locale_path(lang, "products/tankers.html")
    current = e(ui["category"] if detail_name is None else detail_name)
    parts = [
        f'<a href="{e(home_href)}">{e(nav["home"])}</a>',
        f'<span class="separator" aria-hidden="true">›</span>',
        f'<a href="{e(products_href)}">{e(nav["products"])}</a>',
    ]
    if detail_name is not None:
        parts.extend([
            '<span class="separator" aria-hidden="true">›</span>',
            f'<a href="{e(category_href)}">{e(ui["category"])}</a>',
        ])
    parts.extend(['<span class="separator" aria-hidden="true">›</span>', f'<span aria-current="page">{current}</span>'])
    return f'<nav class="breadcrumbs" aria-label="{e(nav["breadcrumb"])}">{"".join(parts)}</nav>'


def footer(lang: str, ui: dict[str, str]) -> str:
    nav = NAV[lang]
    category_href = locale_path(lang, "products/tankers.html")
    contact_href = locale_path(lang, "contact.html")
    return f'''<footer class="site-footer">
  <div class="footer-inner">
    <span class="footer-brand">SCOR · STAY AHEAD</span>
    <p class="footer-note">{e(ui['category'])}</p>
    <div class="footer-links"><a href="{e(category_href)}">{e(ui['back'])}</a><a href="{e(contact_href)}">{e(nav['contact'])}</a></div>
  </div>
</footer>'''


def render_category(lang: str, data: dict) -> str:
    ui = data["ui"]
    relative_path = "products/tankers.html"
    title = f"{ui['category']} | SCOR"
    cards = []
    for item in data["types"]:
        detail_relative = f"products/tankers/{item['slug']}.html"
        detail_href = locale_path(lang, detail_relative)
        card_photo = tanker_image_paths(item["slug"])[0]
        cards.append(f'''<article class="type-card">
  <img class="tanker-photo" src="{e(card_photo)}" alt="{e(item['name'])}" width="2392" height="1381" decoding="async" loading="lazy">
  <div class="type-card-content">
    <p class="type-capacity" dir="auto">{e(item['specs'][0])}</p>
    <h3><a href="{e(detail_href)}">{e(item['name'])}</a></h3>
    <p class="summary">{e(item['summary'])}</p>
    <a class="text-link" href="{e(detail_href)}">{e(ui['viewDetails'])}<span aria-hidden="true">›</span></a>
  </div>
</article>''')
    contact_href = locale_path(lang, "contact.html")
    return f'''{head(lang, relative_path, title, ui['mediaDescription'])}
<body>
{header(lang, relative_path, ui)}
<main id="main" class="container">
  {breadcrumb(lang, ui)}
  <section class="hero" aria-labelledby="page-title">
    <div class="hero-row">
      <div>
        <p class="eyebrow">{e(ui['allTypes'])}</p>
        <h1 id="page-title">{e(ui['category'])}</h1>
        <p class="hero-lead">{e(ui['description'])}</p>
      </div>
      <a class="button" href="{e(contact_href)}">{e(ui['requestQuote'])}</a>
    </div>
  </section>
  <section aria-labelledby="types-title">
    <div class="section-heading"><h2 id="types-title">{e(ui['allTypes'])}</h2><p>{len(data['types'])} {e(NAV[lang]['types'])}</p></div>
    <div class="type-grid">{''.join(cards)}</div>
  </section>
  <aside class="notice">{e(ui['note'])}</aside>
</main>
{footer(lang, ui)}
</body>
</html>
'''


def render_detail(lang: str, data: dict, item: dict) -> str:
    ui = data["ui"]
    relative_path = f"products/tankers/{item['slug']}.html"
    title = f"{item['name']} | {ui['category']} | SCOR"
    spec_items = "".join(f'<li dir="auto">{e(value)}</li>' for value in item["specs"])
    feature_items = "".join(f'<li dir="auto">{e(value)}</li>' for value in item["features"])
    category_href = locale_path(lang, "products/tankers.html")
    contact_href = locale_path(lang, "contact.html")
    image_paths = tanker_image_paths(item["slug"])
    detail_photo = image_paths[0]
    gallery_section = ""
    if len(image_paths) > 1:
        gallery_cards = []
        for view_number, image_path in enumerate(image_paths[1:], start=2):
            view_label = f"{ui['galleryView']} {view_number}"
            alt_text = f"{item['name']} — {view_label}"
            gallery_cards.append(
                f'''<figure><img class="tanker-gallery-photo" src="{e(image_path)}" alt="{e(alt_text)}" loading="lazy" decoding="async"><figcaption>{e(view_label)}</figcaption></figure>'''
            )
        gallery_section = f'''  <section class="image-gallery" aria-labelledby="gallery-title">
    <h2 id="gallery-title">{e(ui['gallery'])}</h2>
    <div class="tanker-gallery">{"".join(gallery_cards)}</div>
  </section>'''
    gallery_block = f"\n{gallery_section}" if gallery_section else ""
    return f'''{head(lang, relative_path, title, item['summary'], page_type="product")}
<body>
{header(lang, relative_path, ui)}
<main id="main" class="container">
  {breadcrumb(lang, ui, item['name'])}
  <section class="detail-hero" aria-labelledby="page-title">
    <div class="detail-copy">
      <p class="eyebrow">{e(ui['category'])}</p>
      <h1 id="page-title">{e(item['name'])}</h1>
      <p class="summary">{e(item['summary'])}</p>
      <div class="detail-actions">
        <a class="button" href="{e(contact_href)}">{e(ui['requestQuote'])}</a>
        <a class="button secondary light" href="{e(category_href)}">{e(ui['back'])}</a>
      </div>
    </div>
    <img class="tanker-photo" src="{e(detail_photo)}" alt="{e(item['name'])}" width="2392" height="1381" decoding="async" loading="eager">
  </section>{gallery_block}
  <div class="content-grid">
    <section class="content-panel spec-panel" aria-labelledby="specs-title">
      <h2 id="specs-title">{e(ui['specifications'])}</h2>
      <ul>{spec_items}</ul>
    </section>
    <section class="content-panel" aria-labelledby="features-title">
      <h2 id="features-title">{e(ui['features'])}</h2>
      <ul>{feature_items}</ul>
    </section>
  </div>
  <aside class="notice">{e(ui['note'])}</aside>
  <section class="detail-footer-cta" aria-label="{e(ui['requestQuote'])}">
    <p>{e(item['summary'])}</p>
    <a class="button" href="{e(contact_href)}">{e(ui['requestQuote'])}</a>
  </section>
</main>
{footer(lang, ui)}
</body>
</html>
'''


class ListClosingLocator(HTMLParser):
    """Locate the closing tag for the first list in a named page section."""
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

    def handle_startendtag(self, tag: str, attrs):
        return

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
        raise RuntimeError(f"Could not locate the target list for {target}")
    return parser.position


def card_style(style_id: str, scope: str) -> str:
    return f'''<style id="{style_id}">
{scope} .scor-tanker-photo{{display:block!important;width:100%!important;max-width:100%!important;object-fit:contain!important;background:#fff!important}}
</style>'''


def upsert_card(raw: str, marker: str, card: str, target: str) -> str:
    marker_pos = raw.find(marker)
    if marker_pos >= 0:
        start = raw.rfind("<li", 0, marker_pos)
        close = raw.find("</li>", marker_pos)
        if start < 0 or close < 0:
            raise RuntimeError(f"Could not update existing {target} card")
        close += len("</li>")
        return raw[:start] + card + raw[close:]
    point = insertion_point(raw, target)
    return raw[:point] + card + raw[point:]


def upsert_style(raw: str, style_id: str, scope: str) -> str:
    style = card_style(style_id, scope)
    pattern = re.compile(r'<style\b(?=[^>]*\bid="' + re.escape(style_id) + r'")[^>]*>.*?</style>', re.S)
    if pattern.search(raw):
        return pattern.sub(lambda _match: style, raw, count=1)
    if "</head>" not in raw:
        raise RuntimeError("Could not locate the document head for category-card CSS")
    return raw.replace("</head>", style + "\n</head>", 1)


def add_home_card(lang: str, data: dict) -> None:
    page = ROOT / ("index.html" if lang == "en" else f"{lang}/index.html")
    raw = page.read_text(encoding="utf-8")
    marker = 'data-scor-tanker-card="home"'
    ui = data["ui"]
    href = locale_path(lang, "products/tankers.html")
    card = f'''<li class="columns small-3 scor-tanker-category-card" {marker}><div class="transition"><div class="title"><a href="{e(href)}">{e(ui['category'])}</a></div><div class="sub">{e(ui['allTypes'])}</div><div class="image"><a href="{e(href)}" aria-label="{e(ui['category'])}"><img class="scor-tanker-photo" alt="{e(ui['category'])}" decoding="async" height="1381" loading="eager" src="{e(TANKER_IMAGE)}" width="2392"/></a></div></div></li>'''
    raw = upsert_card(raw, marker, card, "homepage")
    raw = upsert_style(raw, "scor-tanker-home-card-style", "#productGroups li.scor-tanker-category-card")
    page.write_text(raw, encoding="utf-8")


def add_products_card(lang: str, data: dict) -> None:
    page = ROOT / lang / "products.html"
    raw = page.read_text(encoding="utf-8")
    marker = 'data-scor-tanker-card="products"'
    ui = data["ui"]
    href = "products/tankers.html"
    card = f'''<li class="product scor-tanker-category-card" {marker}><div class="row"><div class="columns small-12 medium-4 large-3"><a href="{e(href)}" aria-label="{e(ui['category'])}"><img class="scor-tanker-photo" alt="{e(ui['category'])}" decoding="async" height="1381" loading="lazy" src="{e(TANKER_IMAGE)}" width="2392"/></a></div><div class="columns small-12 medium-8 large-9"><div class="row info"><div class="columns small-12 medium-12 large-6"><a class="name" href="{e(href)}">{e(ui['category'])}</a><div class="description">{e(ui['description'])}<br/><strong>{e(ui['allTypes'])}</strong></div><div class="buttons" style="margin-top:14px;"><a class="button" href="{e(href)}">{e(ui['viewDetails'])}</a></div></div><div class="columns small-12 medium-12 large-6"><ul class="specs row collapse align-middle"></ul></div></div></div></div></li>'''
    raw = upsert_card(raw, marker, card, "products")
    raw = upsert_style(raw, "scor-tanker-products-card-style", "#products li.scor-tanker-category-card")
    page.write_text(raw, encoding="utf-8")


def sitemap_entries() -> str:
    blocks = []
    logical_pages = ["products/tankers.html"] + [f"products/tankers/{item['slug']}.html" for item in load_data("en")["types"]]
    for relative_path in logical_pages:
        for lang in LANGS:
            loc = absolute_url(locale_path(lang, relative_path))
            lines = ["  <url>", f"    <loc>{e(loc)}</loc>"]
            for alt_lang in LANGS:
                alt = absolute_url(locale_path(alt_lang, relative_path))
                lines.append(f'    <xhtml:link rel="alternate" hreflang="{HREFLANG[alt_lang]}" href="{e(alt)}" />')
            default_url = absolute_url(locale_path("en", relative_path))
            lines.append(f'    <xhtml:link rel="alternate" hreflang="x-default" href="{e(default_url)}" />')
            lines.append("  </url>")
            blocks.append("\n".join(lines))
    return "\n".join(blocks)


def update_sitemap(path: Path) -> None:
    raw = path.read_text(encoding="utf-8")
    marker = "<!-- SCOR tanker category and type pages -->"
    if marker in raw:
        return
    closing = "</urlset>"
    if closing not in raw:
        raise RuntimeError(f"Missing urlset closing tag in {path}")
    additions = f"\n  {marker}\n{sitemap_entries()}\n"
    path.write_text(raw.replace(closing, additions + closing, 1), encoding="utf-8")


def load_data(lang: str) -> dict:
    path = DATA_DIR / f"{lang}.json"
    return json.loads(path.read_text(encoding="utf-8"))


def validate_data() -> dict[str, dict]:
    data = {lang: load_data(lang) for lang in LANGS}
    reference_slugs = [item["slug"] for item in data["en"]["types"]]
    if len(reference_slugs) != 9 or len(set(reference_slugs)) != 9:
        raise ValueError("English source must contain exactly nine unique tanker types")
    required_ui = {"category", "description", "allTypes", "specifications", "features", "gallery", "galleryView", "viewDetails", "requestQuote", "back", "photoPending", "note", "mediaDescription"}
    for lang, locale_data in data.items():
        missing_ui = required_ui - set(locale_data.get("ui", {}))
        if missing_ui:
            raise ValueError(f"{lang}: missing UI keys: {sorted(missing_ui)}")
        items = locale_data.get("types", [])
        if [item.get("slug") for item in items] != reference_slugs:
            raise ValueError(f"{lang}: type slugs/order differ from English source")
        for item in items:
            if not item.get("name") or not item.get("summary") or not item.get("specs") or not item.get("features"):
                raise ValueError(f"{lang}/{item.get('slug')}: incomplete content")
    return data


def main() -> int:
    data = validate_data()
    generated = 0
    for lang in LANGS:
        locale_data = data[lang]
        category_path = ROOT / lang / "products" / "tankers.html"
        category_path.parent.mkdir(parents=True, exist_ok=True)
        category_path.write_text(render_category(lang, locale_data), encoding="utf-8")
        generated += 1
        details_dir = category_path.parent / "tankers"
        details_dir.mkdir(parents=True, exist_ok=True)
        for item in locale_data["types"]:
            (details_dir / f"{item['slug']}.html").write_text(render_detail(lang, locale_data, item), encoding="utf-8")
            generated += 1
        add_home_card(lang, locale_data)
        add_products_card(lang, locale_data)
    update_sitemap(ROOT / "sitemap.xml")
    update_sitemap(ROOT / "sitemap-products.xml")
    sync_product_category_menus.sync_product_category_menus(ROOT)
    print(f"Generated {generated} localized tanker pages across {len(LANGS)} languages.")
    print("Updated localized homepage cards, product listings, and both XML sitemaps.")
    print("Local workspace only: this script does not commit, push, or publish changes.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise
