#!/usr/bin/env python3
"""Build self-contained, localized print headers/footers for the four SCOR catalogs.

The SVG source footers remain editable in assets/img/brochure. This script embeds
those footers and the supplied raster header into each standalone HTML catalog.
"""
from __future__ import annotations

import base64
import html
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASSET_DIR = ROOT / "assets" / "img" / "brochure"
HEADER = ASSET_DIR / "catalog-print-header.png"

LANGUAGES = {
    "AR": {
        "germany": "ألمانيا • المقر الرئيسي",
        "syria": "سوريا • الفروع",
        "china": "الصين",
        "ceo": "المدير التنفيذي",
        "coo": "مدير العمليات",
        "daraa": "درعا",
        "homs": "حمص",
        "hama": "حماة",
        "tagline": "للمعدات الثقيلة والشحن الدولي",
        "rtl": True,
    },
    "EN": {
        "germany": "GERMANY • HEAD OFFICE",
        "syria": "SYRIA • OFFICES",
        "china": "CHINA",
        "ceo": "CEO",
        "coo": "COO",
        "daraa": "Daraa",
        "homs": "Homs",
        "hama": "Hama",
        "tagline": "Heavy Machinery & International Shipping",
        "rtl": False,
    },
    "DE": {
        "germany": "DEUTSCHLAND • HAUPTSITZ",
        "syria": "SYRIEN • STANDORTE",
        "china": "CHINA",
        "ceo": "Geschäftsführer",
        "coo": "Betriebsleiter",
        "daraa": "Daraa",
        "homs": "Homs",
        "hama": "Hama",
        "tagline": "Schwermaschinen & internationaler Versand",
        "rtl": False,
    },
    "TR": {
        "germany": "ALMANYA • MERKEZ OFİS",
        "syria": "SURİYE • OFİSLER",
        "china": "ÇİN",
        "ceo": "Genel Müdür",
        "coo": "Operasyon Direktörü",
        "daraa": "Dera",
        "homs": "Humus",
        "hama": "Hama",
        "tagline": "Ağır Makineler ve Uluslararası Nakliye",
        "rtl": False,
    },
}

# These values preserve the digits shown in the supplied contact images.
# In particular, the Hama entry is +905392344825 (country code +90).
PHONE = {
    "ceo": "+49 176 3438 9434",
    "coo": "+49 151 1831 6638",
    "daraa": "+963 941 435541",
    "homs": "+963 939 062887",
    "hama": "+90 539 234 4825",
    "china": "+86 198 2194 8118",
}

GOLD = "#f2b91c"
WHITE = "#f5f5f3"
MUTED = "#c4c8cb"
FONT = "Arial, Noto Sans Arabic, DejaVu Sans, sans-serif"


def svg_text(x: int, y: int, value: str, size: int, *, fill: str = WHITE,
             weight: int = 500, anchor: str = "start", direction: str = "ltr",
             extra: str = "") -> str:
    attrs = (
        f'x="{x}" y="{y}" font-family="{FONT}" font-size="{size}" '
        f'font-weight="{weight}" fill="{fill}" text-anchor="{anchor}" '
        f'direction="{direction}" unicode-bidi="plaintext"'
    )
    if extra:
        attrs += " " + extra
    return f"<text {attrs}>{html.escape(value)}</text>"


def footer_svg(lang: str, t: dict[str, object]) -> str:
    rtl = bool(t["rtl"])
    # Keep the same Germany | Syria | China order as the supplied banner;
    # reverse text alignment inside labels for the Arabic edition.
    if rtl:
        # Center RTL labels in the right half of each column. SVG's logical
        # start/end anchoring can otherwise push RTL text across a divider.
        role_x, role_anchor, phone_x, phone_anchor = 680, "middle", 92, "start"
        city_x, city_anchor, city_phone_x, city_phone_anchor = 1525, "middle", 902, "start"
        direction = "rtl"
    else:
        role_x, role_anchor, phone_x, phone_anchor = 92, "start", 815, "end"
        city_x, city_anchor, city_phone_x, city_phone_anchor = 902, "start", 1657, "end"
        direction = "ltr"

    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="186mm" height="29.094mm" viewBox="0 0 2538 397" role="img" aria-label="SCOR contact information">',
        '<defs>',
        '<linearGradient id="bg" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#171a1d"/><stop offset="0.5" stop-color="#101214"/><stop offset="1" stop-color="#181a1c"/></linearGradient>',
        '<linearGradient id="gold" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#ffd84a"/><stop offset="0.5" stop-color="#e5a90b"/><stop offset="1" stop-color="#ffd13b"/></linearGradient>',
        '</defs>',
        '<g transform="translate(0 27)">',
        '<rect width="2538" height="370" fill="url(#bg)"/>',
        '<path d="M0 0H2538V7H0Z" fill="url(#gold)"/>',
        '<path d="M0 363H2538V370H0Z" fill="url(#gold)"/>',
        '<path d="M0 286H2538" stroke="#5b5d5e" stroke-width="2" opacity=".72"/>',
        '<path d="M850 28V272M1688 28V272" stroke="#d4a313" stroke-width="3" opacity=".9"/>',
        '<path d="M392 76H508M1210 76H1326M2053 76H2169" stroke="url(#gold)" stroke-width="4" stroke-linecap="round"/>',
    ]

    # Three translated, centered regional headings.
    for x, key in ((450, "germany"), (1269, "syria"), (2118, "china")):
        parts.append(svg_text(x, 59, str(t[key]), 37, fill=GOLD, weight=800, anchor="middle", direction=direction))

    # Germany: the same CEO/COO phone digits are present in both source images.
    parts.append(svg_text(role_x, 144, str(t["ceo"]), 31, fill=GOLD, weight=700, anchor=role_anchor, direction=direction))
    parts.append(svg_text(phone_x, 144, PHONE["ceo"], 32, fill=WHITE, weight=600, anchor=phone_anchor))
    parts.append(svg_text(role_x, 216, str(t["coo"]), 31, fill=GOLD, weight=700, anchor=role_anchor, direction=direction))
    parts.append(svg_text(phone_x, 216, PHONE["coo"], 32, fill=WHITE, weight=600, anchor=phone_anchor))

    # Syria offices: Daraa and Homs appear in both supplied images; Hama is
    # retained exactly from image-2, including its +90 country code.
    for y, city, phone in (
        (124, "daraa", "daraa"),
        (178, "homs", "homs"),
        (232, "hama", "hama"),
    ):
        parts.append(svg_text(city_x, y, str(t[city]), 31, fill=GOLD, weight=700, anchor=city_anchor, direction=direction))
        parts.append(svg_text(city_phone_x, y, PHONE[phone], 31, fill=WHITE, weight=600, anchor=city_phone_anchor))

    # China and the WeChat mark shown in the source contact image.
    parts.append(svg_text(2118, 145, PHONE["china"], 34, fill=WHITE, weight=600, anchor="middle"))
    parts.extend([
        '<g transform="translate(1934 181)">',
        '<path d="M23 2C10 2 0 10 0 21c0 7 4 13 11 17l-3 10 12-6c1 0 2 1 3 1 13 0 23-8 23-20S36 2 23 2Z" fill="#20b65b" stroke="#effff4" stroke-width="3"/>',
        '<circle cx="16" cy="21" r="2.7" fill="#fff"/><circle cx="29" cy="21" r="2.7" fill="#fff"/>',
        '<path d="M48 15c12 0 21 7 21 17 0 6-4 11-10 14l3 8-10-5c-1 0-2 1-4 1-11 0-20-7-20-16" fill="#118b48" stroke="#effff4" stroke-width="3"/>',
        '<circle cx="45" cy="31" r="2.4" fill="#fff"/><circle cx="57" cy="31" r="2.4" fill="#fff"/>',
        '</g>',
    ])
    parts.append(svg_text(2010, 224, "WeChat", 34, fill=WHITE, weight=700, anchor="start"))

    # The company name/tagline and online contacts from footer.PNG.
    parts.append(svg_text(68, 338, "SCOR", 41, fill=WHITE, weight=900, anchor="start", extra='font-style="italic" letter-spacing="1"'))
    tagline_x = 820 if rtl else 250
    tagline_anchor = "middle" if rtl else "start"
    parts.append(svg_text(tagline_x, 337, str(t["tagline"]), 27, fill=MUTED, weight=500, anchor=tagline_anchor, direction=direction))
    # Simple gold globe and envelope outlines echo the supplied footer artwork.
    parts.extend([
        '<g fill="none" stroke="#f2b91c" stroke-width="3">',
        '<circle cx="1456" cy="328" r="16"/><path d="M1440 328h32M1456 312c-7 8-7 24 0 32M1456 312c7 8 7 24 0 32"/>',
        '<rect x="1935" y="314" width="37" height="27" rx="3"/><path d="m1937 317 16.5 13 16.5-13"/>',
        '</g>',
    ])
    parts.append(svg_text(1490, 338, "www.scor-sy.de", 29, fill=GOLD, weight=700, anchor="start"))
    parts.append(svg_text(1990, 338, "info@scor-sy.de", 29, fill=WHITE, weight=600, anchor="start"))
    parts.append("</g>")
    parts.append("</svg>")
    return "\n".join(parts)


def data_uri_bytes(payload: bytes, mime: str) -> str:
    encoded = base64.b64encode(payload).decode("ascii")
    return f"data:{mime};base64,{encoded}"


def data_uri(path: Path, mime: str) -> str:
    return data_uri_bytes(path.read_bytes(), mime)


def replace_page_rule(document: str, replacement: str) -> str:
    start = document.find("@page{")
    if start < 0:
        raise ValueError("Could not find the existing @page{ rule")
    opening = document.find("{", start)
    depth = 0
    quote: str | None = None
    escaped = False
    for pos in range(opening, len(document)):
        char = document[pos]
        if quote:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == quote:
                quote = None
            continue
        if char in "'\"":
            quote = char
        elif char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                return document[:start] + replacement + document[pos + 1:]
    raise ValueError("Unbalanced braces in the existing @page rule")


def main() -> None:
    if not HEADER.is_file():
        raise SystemExit(f"Missing supplied header image: {HEADER}")
    header_png_uri = data_uri(HEADER, "image/png")
    header_svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" width="186mm" height="28mm" viewBox="0 0 2538 382">'
        f'<image x="0" y="0" width="2538" height="355" href="{header_png_uri}" preserveAspectRatio="xMidYMin meet"/>'
        '</svg>'
    ).encode("utf-8")
    header_uri = data_uri_bytes(header_svg, "image/svg+xml")
    for lang, translations in LANGUAGES.items():
        footer_path = ASSET_DIR / f"catalog-print-footer-{lang}.svg"
        footer_path.write_text(footer_svg(lang, translations), encoding="utf-8")
        footer_uri = data_uri(footer_path, "image/svg+xml")
        page_rule = f'''@page{{
 size:A4 portrait;
 margin:34mm 12mm 34mm;
 @top-center{{content:url("{header_uri}");vertical-align:bottom;margin:0}}
 @bottom-center{{content:url("{footer_uri}");vertical-align:top;margin:0}}
}}'''
        catalog = ROOT / f"SCOR_Catalog_{lang}.html"
        content = catalog.read_text(encoding="utf-8")
        content = replace_page_rule(content, page_rule)
        catalog.write_text(content, encoding="utf-8")
        print(f"Updated {catalog.name} with self-contained {lang} print artwork")


if __name__ == "__main__":
    main()
