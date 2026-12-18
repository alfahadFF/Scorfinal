#!/usr/bin/env python3
"""Sync the existing skid-steer category into the core catalog files.

EN is the source for the four generated locales. DE and TR are maintained as
separate localized files, while AR already contains the category. This script
adds/refreshes the category for EN/DE/TR, normalizes its eyebrow in AR, and
renders the first gallery image as a card thumbnail whenever a catalog item
has no explicit hero image.
"""
import json
from pathlib import Path
import re

from catalog_page_extractor import CATEGORY_LABELS, build_skid_category

ROOT = Path(__file__).resolve().parents[2]
CORE_LANGS = ("en", "de", "tr")
SUFFIX = {"en": "EN", "de": "DE", "tr": "TR", "ar": "AR"}


def parse_const(text, name):
    match = re.search(r"const\s+" + re.escape(name) + r"\s*=\s*", text)
    if not match:
        raise ValueError(f"Missing JavaScript constant {name}")
    value, end = json.JSONDecoder().raw_decode(text, match.end())
    return value, match.start(), match.end(), end


def set_const(text, name, value):
    _, _, start, end = parse_const(text, name)
    encoded = json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    return text[:start] + encoded + text[end:]


def category_button(label):
    return (
        '<button aria-pressed="false" class="category-btn" '
        'data-category="skid-steer-loaders" type="button">'
        + label
        + "</button>"
    )


def add_category_button(text, label):
    if 'data-category="skid-steer-loaders"' in text:
        return text
    pattern = re.compile(
        r'(<button\b[^>]*data-category="backhoe-loaders"[^>]*>.*?</button>)',
        re.S,
    )
    match = pattern.search(text)
    if not match:
        raise ValueError("Could not find the backhoe category button insertion point")
    return text[:match.end()] + category_button(label) + text[match.end():]


def use_gallery_cover(text):
    old_map = 'catalogEl.innerHTML=found.map(({d,i})=>{\n  const flat=d.groups.flatMap(g=>g[1]);'
    new_map = (
        'catalogEl.innerHTML=found.map(({d,i})=>{\n'
        "  const cover=d.hero||d.gallery?.[0]||'';\n"
        '  const flat=d.groups.flatMap(g=>g[1]);'
    )
    if old_map in text:
        text = text.replace(old_map, new_map, 1)
    elif new_map not in text:
        raise ValueError("Could not find the catalog card renderer")
    old_card = (
        '<button class="tile" data-i="${i}">${d.hero?`<img loading="eager" '
        'src="${d.hero}" alt="${escapeHtml(d.display)}">`:ef40Pending(d,true)}'
    )
    new_card = (
        '<button class="tile" data-i="${i}">${cover?`<img loading="eager" '
        'src="${cover}" alt="${escapeHtml(d.display)}">`:ef40Pending(d,true)}'
    )
    if old_card in text:
        text = text.replace(old_card, new_card, 1)
    else:
        old_ar = old_card.replace('ef40Pending(d,true)', 'modelPlaceholder(true)')
        new_ar = new_card.replace('ef40Pending(d,true)', 'modelPlaceholder(true)')
        if old_ar in text:
            text = text.replace(old_ar, new_ar, 1)
        elif new_card not in text and new_ar not in text:
            raise ValueError("Could not update the catalog card image fallback")
    return text


def insert_category(catalog, language):
    category = build_skid_category(language)
    for idx, current in enumerate(catalog):
        if current.get("slug") == "skid-steer-loaders":
            catalog[idx] = category
            return catalog
    insert_at = next(
        (idx + 1 for idx, current in enumerate(catalog) if current.get("slug") == "backhoe-loaders"),
        next((idx for idx, current in enumerate(catalog) if current.get("slug") == "crawler-excavators"), len(catalog)),
    )
    catalog.insert(insert_at, category)
    return catalog


def sync_core_catalog(language):
    path = ROOT / f"SCOR_Catalog_{SUFFIX[language]}.html"
    text = path.read_text(encoding="utf-8")
    catalog, *_ = parse_const(text, "CATALOG")
    catalog = insert_category(catalog, language)
    text = set_const(text, "CATALOG", catalog)
    text = add_category_button(text, CATEGORY_LABELS[language])
    text = use_gallery_cover(text)
    path.write_text(text, encoding="utf-8")
    print(f"Updated {path.name}: skid-steer category, 8 localized models")


def sync_arabic_eyebrow():
    path = ROOT / f"SCOR_Catalog_{SUFFIX['ar']}.html"
    text = path.read_text(encoding="utf-8")
    catalog, *_ = parse_const(text, "CATALOG")
    category = next((c for c in catalog if c.get("slug") == "skid-steer-loaders"), None)
    if category is None:
        raise ValueError("Arabic catalog is missing its existing skid-steer category")
    category["eyebrow"] = category["label"]
    text = set_const(text, "CATALOG", catalog)
    text = use_gallery_cover(text)
    path.write_text(text, encoding="utf-8")
    print(f"Updated {path.name}: localized skid-steer heading and gallery thumbnails")


def main():
    for language in CORE_LANGS:
        sync_core_catalog(language)
    sync_arabic_eyebrow()


if __name__ == "__main__":
    main()
