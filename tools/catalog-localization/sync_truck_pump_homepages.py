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
IMAGE_REL = "assets/img/scor-products/de36-5pm/DE36.jpeg"
CARD_CSS = """
                        #productGroups ul li.scor-truck-pump-card .title {height:auto;min-height:36px;display:flex;align-items:center;justify-content:center;}
                        #productGroups ul li.scor-truck-pump-card .title a {width:100%;line-height:1.2;overflow-wrap:anywhere;}
                        #productGroups ul li.scor-truck-pump-card .image {height:202px;min-height:202px;display:flex;align-items:center;justify-content:center;}
                        #productGroups ul li.scor-truck-pump-card .image img {width:100%!important;height:202px!important;object-fit:contain!important;padding:8px!important;background:#fff!important;}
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
        f'<a href="{href}"><img alt="{safe}" decoding="async" height="1728" '
        f'loading="eager" src="{image}" width="2266" '
        'style="width:100%;height:202px;object-fit:contain;"/></a>'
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


def _sync_pump_image_tags(text):
    def fix_tag(match):
        tag = match.group(0)
        if "01-truck-front-side.webp" not in tag:
            return tag
        tag = re.sub(
            r'src=(["\'])[^"\']*01-truck-front-side\.webp\1',
            'src="/assets/img/scor-products/de36-5pm/DE36.jpeg"',
            tag,
            count=1,
        )
        for attribute, value in (("width", "2266"), ("height", "1728")):
            pattern = re.compile(r'\b' + attribute + r'=("|\')[^"\']*\1')
            if pattern.search(tag):
                tag = pattern.sub(attribute + '="' + value + '"', tag, count=1)
            else:
                tag = tag.replace(" src=", f' {attribute}="{value}" src=', 1)
        style_match = re.search(r'style=(["\'])(.*?)\1', tag)
        if style_match:
            style = re.sub(r'object-fit\s*:\s*cover', 'object-fit:contain', style_match.group(2), flags=re.I)
            tag = tag[:style_match.start(2)] + style + tag[style_match.end(2):]
        return tag

    return re.sub(r'<img\b[^>]*>', fix_tag, text)


def _mark_product_pump_category(text):
    products_start = text.find('id="products"')
    if products_start < 0:
        raise ValueError("Missing #products list while marking the truck-pump category")
    href_pos = text.find('href="products/truck-mounted-concrete-pumps.html"', products_start)
    if href_pos < 0:
        raise ValueError("Missing truck-mounted-pump category card in the product list")
    item_start = text.rfind('<li class="product', products_start, href_pos)
    item_end = text.find(">", item_start, href_pos)
    if item_start < 0 or item_end < 0:
        raise ValueError("Could not locate the truck-mounted-pump category card")
    opening = text[item_start:item_end + 1]
    if "scor-truck-pump-category-card" in opening:
        return text
    opening = opening.replace('class="product"', 'class="product scor-truck-pump-category-card"', 1)
    return text[:item_start] + opening + text[item_end + 1:]


def main():
    for lang, (path, label) in HOMEPAGES.items():
        text = path.read_text(encoding="utf-8")
        text, card_added = _homepage_card(text, lang, label)
        text, mobile_added = _mobile_menu_link(text, lang, label)
        text = _sync_pump_image_tags(text)
        path.write_text(text, encoding="utf-8")

        products_page = ROOT / lang / "products.html"
        products_text = products_page.read_text(encoding="utf-8")
        products_text = _sync_pump_image_tags(products_text)
        products_text = _mark_product_pump_category(products_text)
        products_page.write_text(products_text, encoding="utf-8")
        print(
            f"{path.relative_to(ROOT)}: "
            f"homepage card {'added' if card_added else 'already present'}; "
            f"mobile menu {'updated' if mobile_added else 'already present'}; "
            f"pump image/category card normalized in {products_page.relative_to(ROOT)}"
        )


if __name__ == "__main__":
    main()
