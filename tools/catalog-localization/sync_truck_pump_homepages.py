#!/usr/bin/env python3
"""Add the truck-mounted-pump card and mobile menu link to all homepages."""
from html import escape
from html.parser import HTMLParser
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
HOMEPAGES = {
    "en": (ROOT / "index.html", "Truck-Mounted Concrete Pumps"),
    "ar": (ROOT / "ar/index.html", "مضخات الخرسانة المثبتة على الشاحنات"),
    "de": (ROOT / "de/index.html", "Lkw-Betonpumpen"),
    "tr": (ROOT / "tr/index.html", "Kamyon Üstü Beton Pompaları"),
    "fr": (ROOT / "fr/index.html", "Pompes à béton montées sur camion"),
    "es-419": (ROOT / "es-419/index.html", "Bombas de hormigón montadas en camión"),
    "pt-br": (ROOT / "pt-br/index.html", "Bombas de concreto montadas em caminhão"),
    "af": (ROOT / "af/index.html", "Vragmotor-gemonteerde betonpompe"),
}
TRUCK_HREF = "truck-mounted-concrete-pumps.html"
TRAILER_HREF = "trailer-concrete-pumps.html"
IMAGE_REL = "assets/img/scor-products/de36-5pm/01-truck-front-side.webp"
CARD_CSS = """
                        #productGroups ul li.scor-truck-pump-card .title {height:auto;min-height:36px;display:flex;align-items:center;justify-content:center;}
                        #productGroups ul li.scor-truck-pump-card .title a {width:100%;line-height:1.2;overflow-wrap:anywhere;}
                        @media only screen and (max-width: 40.063em) {
                            #productGroups ul li.scor-truck-pump-card .title {min-height:44px;}
                            #productGroups ul li.scor-truck-pump-card .title a {font-size:11px;line-height:1.2;}
                        }
                        @media only screen and (max-width: 360px) {
                            #productGroups ul li.scor-truck-pump-card .title a {font-size:10px;}
                        }
"""


class _MobileMenuLinks(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.in_menu = False
        self.div_depth = 0
        self.hrefs = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "div":
            if not self.in_menu and attrs.get("id") == "mobileMenu":
                self.in_menu = True
                self.div_depth = 1
            elif self.in_menu:
                self.div_depth += 1
        if self.in_menu and tag == "a" and attrs.get("href"):
            self.hrefs.append(attrs["href"])

    def handle_endtag(self, tag):
        if self.in_menu and tag == "div":
            self.div_depth -= 1
            if self.div_depth == 0:
                self.in_menu = False


def _homepage_card(text, lang, label):
    match = re.search(
        r'<section\b[^>]*\bid="productGroups"[^>]*>.*?</section>', text, re.S
    )
    if not match:
        raise ValueError(f"{lang}: missing homepage productGroups section")
    section = match.group(0)
    if TRUCK_HREF in section:
        return text, False

    trailer = re.search(r'href="([^"\']*' + re.escape(TRAILER_HREF) + r')"', section)
    if not trailer:
        raise ValueError(f"{lang}: missing trailer-pump homepage card")
    card_start = section.rfind("<li", 0, trailer.start())
    card_end = section.find("</li>", trailer.end())
    if card_start < 0 or card_end < 0:
        raise ValueError(f"{lang}: could not isolate trailer-pump card")
    card_end += len("</li>")
    trailer_card = section[card_start:card_end]
    if "trailer-concrete-pumps.html" not in trailer_card or "<img" not in trailer_card:
        raise ValueError(f"{lang}: trailer-pump card markup was not recognized")

    href = trailer.group(1).replace(TRAILER_HREF, TRUCK_HREF)
    source_match = re.search(r'src="([^"\']*trailer-concrete-pumps\.jpg)"', trailer_card)
    if not source_match:
        raise ValueError(f"{lang}: missing trailer-pump thumbnail path")
    image = ("/" if source_match.group(1).startswith("/") else "") + IMAGE_REL
    display = label if lang == "ar" else label.upper()
    safe = escape(display, quote=True)
    card = (
        '<li class="columns small-3 scor-truck-pump-card"><div class="transition">'
        f'<div class="title"><a href="{href}">{safe}</a></div>'
        '<div class="sub"></div><div class="image">'
        f'<a href="{href}"><img alt="{safe}" decoding="async" height="719" '
        f'loading="eager" src="{image}" width="1080" '
        'style="width:100%;height:202px;object-fit:cover;"/></a>'
        '</div></div></li>'
    )
    section = section[:card_end] + card + section[card_end:]
    if CARD_CSS.strip() not in section:
        css_end = section.find("</style>")
        if css_end < 0:
            raise ValueError(f"{lang}: missing homepage product-grid stylesheet")
        section = section[:css_end].rstrip() + "\n" + CARD_CSS.strip("\n") + "\n" + section[css_end:]
    return text[:match.start()] + section + text[match.end():], True


def _mobile_menu_link(text, lang, label):
    parser = _MobileMenuLinks()
    parser.feed(text)
    if any(TRUCK_HREF in href for href in parser.hrefs):
        return text, False
    trailer_href = next((href for href in parser.hrefs if TRAILER_HREF in href), None)
    if not trailer_href:
        raise ValueError(f"{lang}: missing trailer-pump link in mobile menu")

    mobile_start = text.find('id="mobileMenu"')
    href_pos = text.find(f'href="{trailer_href}"', mobile_start)
    if mobile_start < 0 or href_pos < 0:
        raise ValueError(f"{lang}: could not locate trailer-pump mobile-menu link")
    li_start = text.rfind("<li", mobile_start, href_pos)
    li_end = text.find("</li>", href_pos)
    if li_start < 0 or li_end < 0:
        raise ValueError(f"{lang}: could not isolate mobile-menu category item")
    li_end += len("</li>")
    truck_href = trailer_href.replace(TRAILER_HREF, TRUCK_HREF)
    display = label if lang == "ar" else label.upper()
    link = f'<li><a class="transition" href="{truck_href}">{escape(display)}</a></li>'
    return text[:li_end] + link + text[li_end:], True


def main():
    for lang, (path, label) in HOMEPAGES.items():
        text = path.read_text(encoding="utf-8")
        text, card_added = _homepage_card(text, lang, label)
        text, mobile_added = _mobile_menu_link(text, lang, label)
        path.write_text(text, encoding="utf-8")
        print(
            f"{path.relative_to(ROOT)}: "
            f"homepage card {'added' if card_added else 'already present'}; "
            f"mobile menu {'updated' if mobile_added else 'already present'}"
        )


if __name__ == "__main__":
    main()
