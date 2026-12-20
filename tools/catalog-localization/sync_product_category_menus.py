#!/usr/bin/env python3
"""Keep tanker and semi-trailer links in every legacy localized product menu."""
from __future__ import annotations

from html import escape, unescape
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
LANGS = ("en", "ar", "de", "tr", "fr", "es-419", "pt-br", "af")
DATA_ROOT = ROOT / "tools" / "catalog-localization"
PRODUCT_GROUPS_OPEN = re.compile(
    r'<ul\b[^>]*\bclass\s*=\s*(["\'])(?P<classes>[^"\']*)\1[^>]*>',
    re.IGNORECASE,
)
MOBILE_MENU_OPEN = re.compile(
    r'<div\b[^>]*\bid\s*=\s*(["\'])mobileMenu\1[^>]*>', re.IGNORECASE
)
SUBLINKS_OPEN = re.compile(
    r'<div\b[^>]*\bclass\s*=\s*(["\'])(?P<classes>[^"\']*)\1[^>]*>',
    re.IGNORECASE,
)
UL_OPEN = re.compile(r'<ul\b[^>]*>', re.IGNORECASE)
ANCHOR = re.compile(r'<a\b[^>]*>.*?</a\s*>', re.IGNORECASE | re.DOTALL)
TAG = re.compile(r'<[^>]+>')


def _category_labels(root: Path) -> dict[str, dict[str, str]]:
    labels: dict[str, dict[str, str]] = {}
    for lang in LANGS:
        tanker_path = root / "tools" / "catalog-localization" / "tankers" / f"{lang}.json"
        trailer_path = root / "tools" / "catalog-localization" / "trailers" / f"{lang}.json"
        tanker_data = json.loads(tanker_path.read_text(encoding="utf-8"))
        trailer_data = json.loads(trailer_path.read_text(encoding="utf-8"))
        tanker = str(tanker_data.get("ui", {}).get("category", "")).strip()
        trailer = str(trailer_data.get("ui", {}).get("category", "")).strip()
        if not tanker or not trailer:
            raise ValueError(f"{lang}: missing localized tanker or trailer category label")
        labels[lang] = {"tankers": tanker, "trailers": trailer}
    return labels


def _pages(root: Path) -> list[Path]:
    pages = [root / "index.html"]
    for lang in LANGS:
        locale_dir = root / lang
        if not locale_dir.is_dir():
            raise FileNotFoundError(f"Missing locale directory: {locale_dir}")
        pages.extend(locale_dir.rglob("*.html"))
    return list(dict.fromkeys(path for path in pages if path.is_file()))


def _classed_open_tag(pattern: re.Pattern[str], text: str, class_name: str, start: int = 0):
    for match in pattern.finditer(text, start):
        classes = set(match.group("classes").split())
        if class_name in classes:
            return match
    return None


def _list_body(text: str, start: int, context: str) -> tuple[int, int, str]:
    close_start = text.find("</ul", start)
    if close_start < 0:
        raise ValueError(f"{context}: missing closing </ul>")
    close_end = text.find(">", close_start)
    if close_end < 0:
        raise ValueError(f"{context}: malformed closing </ul>")
    body = text[start:close_start]
    if re.search(r"<ul\b", body, re.IGNORECASE):
        raise ValueError(f"{context}: expected a flat product category list")
    return close_start, close_end + 1, body


def _anchors_for_href(fragment: str, href: str) -> list[tuple[re.Match[str], int, int, str]]:
    matches: list[tuple[re.Match[str], int, int, str]] = []
    for match in ANCHOR.finditer(fragment):
        opening_end = match.group(0).find(">")
        if opening_end < 0:
            continue
        opening = match.group(0)[:opening_end + 1]
        href_match = re.search(r"\bhref\s*=\s*([\"'])(.*?)\1", opening, re.IGNORECASE | re.DOTALL)
        if not href_match or unescape(href_match.group(2)) != href:
            continue
        inner_start = match.start() + opening_end + 1
        closing_start = match.end() - len(re.search(r"</a\s*>$", match.group(0), re.IGNORECASE).group(0))
        inner = fragment[inner_start:closing_start]
        matches.append((match, inner_start, closing_start, inner))
    return matches


def _visible_text(markup: str) -> str:
    return re.sub(r"\s+", " ", unescape(TAG.sub("", markup))).strip()


def _upsert_links(
    body: str,
    entries: list[tuple[str, str]],
    *,
    lang: str,
    menu: str,
) -> tuple[str, int]:
    missing: list[tuple[str, str]] = []
    changed = 0
    for href, label in entries:
        display = label if menu == "desktop" or lang == "ar" else label.upper()
        matches = _anchors_for_href(body, href)
        if len(matches) > 1:
            raise ValueError(f"{lang}/{menu}: duplicate menu links for {href}")
        if not matches:
            missing.append((href, display))
            continue
        _, inner_start, inner_end, inner = matches[0]
        if _visible_text(inner) != display:
            body = body[:inner_start] + escape(display, quote=False) + body[inner_end:]
            changed += 1

    if not missing:
        return body, changed

    if menu == "desktop":
        all_products = _anchors_for_href(body, f"/{lang}/products.html")
        if len(all_products) != 1:
            raise ValueError(f"{lang}/desktop: expected one local All Products link")
        anchor_match = all_products[0][0]
        item_start = body.rfind("<li", 0, anchor_match.start())
        item_end = body.find("</li>", anchor_match.end())
        if item_start < 0 or item_end < 0:
            raise ValueError(f"{lang}/desktop: could not locate the All Products menu item")
        insert_at = item_end + len("</li>")
        additions = [
            f'<li class="columns small-3"><div class="transition"><div class="title">'
            f'<a href="{escape(href, quote=True)}">{escape(display, quote=False)}</a>'
            f"</div></div></li>"
            for href, display in missing
        ]
        body = body[:insert_at] + "\n" + "\n".join(additions) + body[insert_at:]
    else:
        first_item = re.search(r"<li\b", body, re.IGNORECASE)
        if not first_item:
            raise ValueError(f"{lang}/mobile: product category list has no <li> items")
        additions = [
            f'<li><a class="transition" href="{escape(href, quote=True)}">'
            f"{escape(display, quote=False)}</a></li>"
            for href, display in missing
        ]
        body = body[:first_item.start()] + "\n".join(additions) + "\n" + body[first_item.start():]
    return body, changed + len(missing)


def _sync_desktop(text: str, lang: str, entries: list[tuple[str, str]]) -> tuple[str, int]:
    menu = _classed_open_tag(PRODUCT_GROUPS_OPEN, text, "productGroups")
    if not menu:
        raise ValueError(f"{lang}: could not locate the desktop productGroups menu")
    close_start, _close_end, body = _list_body(text, menu.end(), f"{lang}/desktop")
    new_body, changed = _upsert_links(body, entries, lang=lang, menu="desktop")
    return text[:menu.end()] + new_body + text[close_start:], changed


def _sync_mobile(text: str, lang: str, entries: list[tuple[str, str]]) -> tuple[str, int]:
    mobile = MOBILE_MENU_OPEN.search(text)
    if not mobile:
        raise ValueError(f"{lang}: could not locate the mobile menu")
    sublinks = _classed_open_tag(SUBLINKS_OPEN, text, "subLinks", mobile.end())
    if not sublinks:
        raise ValueError(f"{lang}: could not locate the mobile product submenu")
    list_open = UL_OPEN.search(text, sublinks.end())
    if not list_open:
        raise ValueError(f"{lang}: mobile product submenu has no <ul>")
    close_start, _close_end, body = _list_body(text, list_open.end(), f"{lang}/mobile")
    new_body, changed = _upsert_links(body, entries, lang=lang, menu="mobile")
    return text[:list_open.end()] + new_body + text[close_start:], changed


def _validate_menu_links(text: str, lang: str, entries: list[tuple[str, str]]) -> None:
    desktop = _classed_open_tag(PRODUCT_GROUPS_OPEN, text, "productGroups")
    mobile = MOBILE_MENU_OPEN.search(text)
    if not desktop or not mobile:
        raise ValueError(f"{lang}: missing one of the legacy desktop/mobile product menus")
    desktop_end, _, desktop_body = _list_body(text, desktop.end(), f"{lang}/desktop QA")
    sublinks = _classed_open_tag(SUBLINKS_OPEN, text, "subLinks", mobile.end())
    if not sublinks:
        raise ValueError(f"{lang}: missing mobile product submenu during QA")
    mobile_ul = UL_OPEN.search(text, sublinks.end())
    if not mobile_ul:
        raise ValueError(f"{lang}: missing mobile <ul> during QA")
    _, _, mobile_body = _list_body(text, mobile_ul.end(), f"{lang}/mobile QA")
    for menu_name, body in (("desktop", desktop_body), ("mobile", mobile_body)):
        for href, label in entries:
            display = label if menu_name == "desktop" or lang == "ar" else label.upper()
            matches = _anchors_for_href(body, href)
            if len(matches) != 1 or _visible_text(matches[0][3]) != display:
                raise ValueError(f"{lang}/{menu_name}: missing, duplicate, or incorrectly labeled link {href}")


def sync_product_category_menus(root: Path = ROOT, *, check_only: bool = False) -> dict[str, int]:
    """Upsert the two localized links in every legacy desktop and mobile menu."""
    root = Path(root).resolve()
    labels = _category_labels(root)
    pages = _pages(root)
    stats = {"pages": 0, "changed_pages": 0, "desktop_links": 0, "mobile_links": 0}

    for path in pages:
        text = path.read_text(encoding="utf-8")
        has_desktop = _classed_open_tag(PRODUCT_GROUPS_OPEN, text, "productGroups") is not None
        has_mobile = MOBILE_MENU_OPEN.search(text) is not None
        if not has_desktop and not has_mobile:
            continue
        if has_desktop != has_mobile:
            raise ValueError(f"{path.relative_to(root)}: only one legacy product menu was found")

        # The localized desktop and mobile menus are present on each legacy page.
        lang = "en" if path == root / "index.html" else path.relative_to(root).parts[0]
        if lang not in LANGS:
            raise ValueError(f"Could not determine locale for {path.relative_to(root)}")
        entries = [
            (f"/{lang}/products/tankers.html", labels[lang]["tankers"]),
            (f"/{lang}/products/trailers.html", labels[lang]["trailers"]),
        ]
        for href, _label in entries:
            if not (root / href.lstrip("/")).is_file():
                raise FileNotFoundError(f"{path.relative_to(root)}: category page does not exist: {href}")

        updated, desktop_count = _sync_desktop(text, lang, entries)
        updated, mobile_count = _sync_mobile(updated, lang, entries)
        _validate_menu_links(updated, lang, entries)
        stats["pages"] += 1
        stats["desktop_links"] += desktop_count
        stats["mobile_links"] += mobile_count
        if updated != text:
            if check_only:
                raise RuntimeError(f"{path.relative_to(root)}: product menus need synchronization")
            path.write_text(updated, encoding="utf-8")
            stats["changed_pages"] += 1

    if stats["pages"] == 0:
        raise RuntimeError(f"No localized product menus found under {root}")
    if check_only:
        print(f"Verified localized desktop/mobile product menus on {stats['pages']} pages.")
    else:
        print(
            f"Synchronized localized desktop/mobile product menus on {stats['pages']} pages "
            f"({stats['changed_pages']} changed; {stats['desktop_links']} desktop and "
            f"{stats['mobile_links']} mobile link updates)."
        )
    return stats


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="validate menus without writing files")
    args = parser.parse_args()
    sync_product_category_menus(check_only=args.check)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
