#!/usr/bin/env python3
"""Add localized tanker and semi-trailer types to all standalone SCOR catalogs.

Each catalog keeps only the main image per product, pruning additional gallery
views before embedding its compact image bank. Approved JPEG originals remain
untouched; retained catalog images use bounded, catalog-only WebP data URIs.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
from io import BytesIO
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[2]
TOOLS = ROOT / "tools" / "catalog-localization"
for directory in (TOOLS, TOOLS / "tankers", TOOLS / "trailers"):
    if str(directory) not in sys.path:
        sys.path.insert(0, str(directory))

import build_tankers  # noqa: E402
import build_trailers  # noqa: E402

LANGS = ("en", "ar", "de", "tr", "fr", "es-419", "pt-br", "af")
SUFFIX = {
    "en": "EN", "ar": "AR", "de": "DE", "tr": "TR", "fr": "FR",
    "es-419": "ES-419", "pt-br": "PT-BR", "af": "AF",
}
NEW_SLUGS = ("tankers", "trailers")
MAX_IMAGE_EDGE = 1400
WEBP_QUALITY = 78
WEBP_METHOD = 6
CATALOG_BUTTON = re.compile(r"<button\b[^>]*>.*?</button\s*>", re.IGNORECASE | re.DOTALL)

ROW_LABELS = {
    "en": {
        "overview": "Overview", "description": "Description", "specification": "Specification",
        "feature": "Feature", "note": "Note", "configuration": "Configuration note",
        "option": "Option",
    },
    "ar": {
        "overview": "نبذة عامة", "description": "الوصف", "specification": "المواصفة",
        "feature": "الميزة", "note": "ملاحظة", "configuration": "ملاحظة التهيئة",
        "option": "الخيار",
    },
    "de": {
        "overview": "Überblick", "description": "Beschreibung", "specification": "Spezifikation",
        "feature": "Merkmal", "note": "Hinweis", "configuration": "Konfigurationshinweis",
        "option": "Option",
    },
    "tr": {
        "overview": "Genel bakış", "description": "Açıklama", "specification": "Teknik özellik",
        "feature": "Özellik", "note": "Not", "configuration": "Yapılandırma notu",
        "option": "Seçenek",
    },
    "fr": {
        "overview": "Présentation", "description": "Description", "specification": "Spécification",
        "feature": "Caractéristique", "note": "Remarque", "configuration": "Note de configuration",
        "option": "Option",
    },
    "es-419": {
        "overview": "Descripción general", "description": "Descripción", "specification": "Especificación",
        "feature": "Característica", "note": "Nota", "configuration": "Nota de configuración",
        "option": "Opción",
    },
    "pt-br": {
        "overview": "Visão geral", "description": "Descrição", "specification": "Especificação",
        "feature": "Recurso", "note": "Observação", "configuration": "Nota de configuração",
        "option": "Opção",
    },
    "af": {
        "overview": "Oorsig", "description": "Beskrywing", "specification": "Spesifikasie",
        "feature": "Kenmerk", "note": "Nota", "configuration": "Konfigurasienota",
        "option": "Opsie",
    },
}


def _read_locale_data(root: Path, lang: str, category: str) -> dict:
    path = root / "tools" / "catalog-localization" / category / f"{lang}.json"
    return json.loads(path.read_text(encoding="utf-8"))


def _image_paths_for_type(kind: str, slug: str) -> list[str]:
    if kind == "tankers":
        names = build_tankers.TANKER_IMAGE_GROUPS.get(slug, ())
        if not names:
            return [build_tankers.TANKER_IMAGE]
        return [f"{build_tankers.TANKER_ASSET_PATH}/{name}" for name in names]
    names = build_trailers.TRAILER_IMAGE_GROUPS.get(slug, ())
    if not names:
        raise ValueError(f"Missing approved semi-trailer image mapping for {slug}")
    return [f"{build_trailers.TRAILER_ASSET_PATH}/{name}" for name in names]


def _all_asset_paths(root: Path) -> tuple[set[str], set[str]]:
    tanker_source = _read_locale_data(root, "en", "tankers")
    trailer_source = _read_locale_data(root, "en", "trailers")
    tanker_specific: set[str] = set()
    trailer_specific: set[str] = set()
    all_paths: set[str] = {
        build_tankers.TANKER_IMAGE,
        build_trailers.TRAILER_IMAGE,
    }
    for item in tanker_source["types"]:
        paths = _image_paths_for_type("tankers", item["slug"])
        if any(not path.startswith(build_tankers.TANKER_ASSET_PATH + "/") for path in paths):
            raise ValueError(f"Tanker image mapping escaped its approved asset directory: {item['slug']}")
        all_paths.update(paths)
        tanker_specific.update(path for path in paths if path != build_tankers.TANKER_IMAGE)
    for item in trailer_source["types"]:
        paths = _image_paths_for_type("trailers", item["slug"])
        if any(not path.startswith(build_trailers.TRAILER_ASSET_PATH + "/") for path in paths):
            raise ValueError(f"Semi-trailer image mapping escaped its approved asset directory: {item['slug']}")
        all_paths.update(paths)
        trailer_specific.update(paths)
    if len(tanker_source["types"]) != 9 or len(tanker_specific) != 20:
        raise ValueError("The approved tanker photo mapping must cover the five supplied type sets (20 photos)")
    if len(trailer_source["types"]) != 7 or len(trailer_specific) != 19:
        raise ValueError("The approved semi-trailer photo mapping must cover all seven type sets (19 photos)")
    return all_paths, tanker_specific | trailer_specific


def build_optimized_image_map(root: Path = ROOT) -> tuple[dict[str, str], dict[str, int]]:
    """Compress each unique approved photo once and return catalog data URIs."""
    try:
        from PIL import Image, ImageOps
    except ImportError as exc:  # pragma: no cover - environment-specific message
        raise RuntimeError(
            "Pillow is required to make the catalog-only compressed WebP copies. "
            "Install it with: python -m pip install -r "
            "tools/catalog-localization/requirements-images.txt"
        ) from exc

    root = Path(root).resolve()
    all_paths, type_specific = _all_asset_paths(root)
    image_map: dict[str, str] = {}
    original_bytes = 0
    webp_bytes = 0
    largest_webp = 0
    for web_path in sorted(all_paths):
        source = root / web_path.lstrip("/")
        if not source.is_file():
            raise FileNotFoundError(f"Missing approved catalog photo: {source}")
        original_bytes += source.stat().st_size
        with Image.open(source) as opened:
            image = ImageOps.exif_transpose(opened).convert("RGB")
            image.thumbnail((MAX_IMAGE_EDGE, MAX_IMAGE_EDGE), Image.Resampling.LANCZOS)
            optimized = BytesIO()
            image.save(
                optimized,
                format="WEBP",
                quality=WEBP_QUALITY,
                method=WEBP_METHOD,
            )
        payload = optimized.getvalue()
        if len(payload) >= source.stat().st_size:
            raise ValueError(f"Catalog WebP did not compress the approved photo: {web_path}")
        webp_bytes += len(payload)
        largest_webp = max(largest_webp, len(payload))
        image_map[web_path] = "data:image/webp;base64," + base64.b64encode(payload).decode("ascii")

    if webp_bytes > original_bytes * 0.2:
        raise ValueError(
            f"Catalog image compression was below the 80% target: "
            f"{original_bytes:,} -> {webp_bytes:,} bytes"
        )
    data_uri_bytes = sum(len(image_map[path].encode("ascii")) for path in all_paths)
    stats = {
        "unique_sources": len(all_paths),
        "type_specific_sources": len(type_specific),
        "original_bytes": original_bytes,
        "webp_bytes": webp_bytes,
        "data_uri_bytes": data_uri_bytes,
        "largest_webp_bytes": largest_webp,
    }
    return image_map, stats


EMBEDDED_IMAGE_URI = re.compile(
    r"data:image/(?P<mime>[a-zA-Z0-9.+-]+);base64,(?P<data>[A-Za-z0-9+/=]+)"
)
IMAGE_REF_PREFIX = "@img:"
IMAGE_BANK_CONST = "CATALOG_IMAGE_BANK"


def expand_catalog_image_refs(value, image_bank: dict[str, str]):
    """Expand compact catalog image references in nested JSON-like data."""
    if isinstance(value, str):
        if value.startswith(IMAGE_REF_PREFIX):
            key = value[len(IMAGE_REF_PREFIX):]
            if key not in image_bank:
                raise ValueError(f"Catalog image reference {value!r} has no bank entry")
            return image_bank[key]
        return value
    if isinstance(value, list):
        return [expand_catalog_image_refs(item, image_bank) for item in value]
    if isinstance(value, dict):
        return {key: expand_catalog_image_refs(item, image_bank) for key, item in value.items()}
    return value


def _compact_catalog_images(catalog: list[dict], additions: dict) -> tuple[list[dict], dict, dict[str, str], int]:
    image_bank: dict[str, str] = {}
    uri_to_ref: dict[str, str] = {}
    occurrences = 0

    def compact(value):
        nonlocal occurrences
        if isinstance(value, str) and value.startswith("data:image/"):
            occurrences += 1
            ref = uri_to_ref.get(value)
            if ref is None:
                key = f"i{len(image_bank)}"
                ref = IMAGE_REF_PREFIX + key
                uri_to_ref[value] = ref
                image_bank[key] = value
            return ref
        if isinstance(value, list):
            return [compact(item) for item in value]
        if isinstance(value, dict):
            return {key: compact(item) for key, item in value.items()}
        return value

    return compact(catalog), compact(additions), image_bank, occurrences


def _set_const_or_insert(text: str, name: str, value, *, before: str) -> str:
    if re.search(r"const\s+" + re.escape(name) + r"\s*=\s*", text):
        return _set_const(text, name, value)
    marker = re.search(r"const\s+" + re.escape(before) + r"\s*=\s*", text)
    if not marker:
        raise ValueError(f"Could not find {before} insertion point for {name}")
    encoded = json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    declaration = f"const {name}={encoded};\n"
    return text[:marker.start()] + declaration + text[marker.start():]


def _install_catalog_image_hydrator(text: str) -> str:
    marker = "for (const [slug, extra] of Object.entries(CATALOG_ADDITIONS)) {"
    if "resolveCatalogImages(CATALOG);" in text:
        return text
    if marker not in text:
        raise ValueError("Could not locate the catalog runtime image-hydration insertion point")
    hydrator = (
        'function resolveCatalogImages(value){'
        'if(Array.isArray(value)){for(let i=0;i<value.length;i++)value[i]=resolveCatalogImages(value[i]);return value;}'
        'if(value&&typeof value==="object"){for(const key of Object.keys(value))value[key]=resolveCatalogImages(value[key]);return value;}'
        f'if(typeof value==="string"&&value.startsWith({json.dumps(IMAGE_REF_PREFIX)})){{'
        'const key=value.slice(5);'
        "if(!Object.prototype.hasOwnProperty.call(CATALOG_IMAGE_BANK,key))throw new Error('Missing catalog image '+key);"
        'return CATALOG_IMAGE_BANK[key];}return value;}'
        'resolveCatalogImages(CATALOG);resolveCatalogImages(CATALOG_ADDITIONS);\n'
    )
    position = text.index(marker)
    return text[:position] + hydrator + text[position:]


def keep_main_image_only(items: list[dict]) -> int:
    """Keep only each product's designated main image and its caption."""
    removed_views = 0
    for item in items:
        gallery = item.get("gallery")
        if not isinstance(gallery, list):
            gallery = []
        hero = item.get("hero")
        main_image = hero or (gallery[0] if gallery else None)
        removed_views += max(0, len(gallery) - 1)
        if main_image:
            item["hero"] = main_image
            item["gallery"] = [main_image]
            if isinstance(item.get("galleryKinds"), list):
                item["galleryKinds"] = item["galleryKinds"][:1]
        else:
            item["gallery"] = []
            if isinstance(item.get("galleryKinds"), list):
                item["galleryKinds"] = []
    return removed_views


def compact_catalog_image_data(text: str) -> tuple[str, dict[str, int]]:
    """Keep one main photo per product and compact the self-contained image bank."""
    catalog, *_ = _parse_const(text, "CATALOG")
    additions, *_ = _parse_const(text, "CATALOG_ADDITIONS")
    try:
        image_bank, *_ = _parse_const(text, IMAGE_BANK_CONST)
    except ValueError:
        image_bank = {}
    removed_views = sum(keep_main_image_only(category.get("items", [])) for category in catalog)
    removed_views += sum(keep_main_image_only(category.get("items", [])) for category in additions.values())
    catalog = expand_catalog_image_refs(catalog, image_bank)
    additions = expand_catalog_image_refs(additions, image_bank)
    catalog, additions, image_bank, occurrences = _compact_catalog_images(catalog, additions)
    text = _set_const(text, "CATALOG", catalog)
    text = _set_const(text, "CATALOG_ADDITIONS", additions)
    text = _set_const_or_insert(text, IMAGE_BANK_CONST, image_bank, before="CATALOG_ADDITIONS")
    text = _install_catalog_image_hydrator(text)
    return text, {
        "image_uri_occurrences": occurrences,
        "unique_images": len(image_bank),
        "duplicate_image_references": max(0, occurrences - len(image_bank)),
        "removed_gallery_views": removed_views,
    }


def optimize_embedded_catalog_images(text: str) -> tuple[str, dict[str, int]]:
    """Resize/convert legacy catalog image data URIs without touching originals.

    Existing small WebP galleries are preserved to avoid needless re-encoding;
    JPEG and PNG photos are converted once, and any over-size WebP is bounded to
    the same 1,400 px maximum. Transparent PNGs use lossless WebP when it saves
    bytes, while opaque photography uses quality 78.
    """
    try:
        from PIL import Image, ImageOps
    except ImportError as exc:  # pragma: no cover - environment-specific message
        raise RuntimeError(
            "Pillow is required to optimize embedded catalog images. Install it with: "
            "python -m pip install -r tools/catalog-localization/requirements-images.txt"
        ) from exc

    cache: dict[tuple[str, bytes], str] = {}
    before_unique: dict[bytes, int] = {}
    after_unique: dict[bytes, int] = {}
    converted_unique: set[bytes] = set()

    def optimize(match: re.Match[str]) -> str:
        mime = match.group("mime").lower()
        encoded = match.group("data")
        original = base64.b64decode(encoded, validate=True)
        digest = hashlib.sha256(original).digest()
        cache_key = (mime, digest)
        before_unique[digest] = len(original)
        if cache_key in cache:
            result = cache[cache_key]
            after_unique[digest] = len(base64.b64decode(result.split(",", 1)[1])) if result.startswith("data:image/") else len(original)
            return result

        optimized_uri = f"data:image/{mime};base64,{encoded}"
        supported = mime in {"jpg", "jpeg", "png", "webp"}
        should_process = mime in {"jpg", "jpeg", "png"}
        if supported:
            with Image.open(BytesIO(original)) as opened:
                image = ImageOps.exif_transpose(opened)
                width, height = image.size
                has_alpha = (
                    image.mode in {"RGBA", "LA"}
                    or (image.mode == "P" and "transparency" in image.info)
                )
                too_large = max(width, height) > MAX_IMAGE_EDGE
                # Small WebP galleries already use the chosen web format/size.
                should_process = should_process or (mime == "webp" and too_large)
                if should_process:
                    image = image.convert("RGBA" if has_alpha else "RGB")
                    image.thumbnail((MAX_IMAGE_EDGE, MAX_IMAGE_EDGE), Image.Resampling.LANCZOS)
                    candidates = []
                    preserve_alpha_losslessly = has_alpha and mime != "webp"
                    # Match the requested quality exactly; retain the source if it is not smaller.
                    for quality in (WEBP_QUALITY,):
                        buffer = BytesIO()
                        image.save(
                            buffer,
                            format="WEBP",
                            quality=quality,
                            method=WEBP_METHOD,
                            lossless=preserve_alpha_losslessly,
                            alpha_quality=100,
                        )
                        payload = buffer.getvalue()
                        candidates.append(payload)
                        if len(payload) < len(original):
                            break
                    smaller = [payload for payload in candidates if len(payload) < len(original)]
                    if smaller:
                        payload = min(smaller, key=len)
                        optimized_uri = "data:image/webp;base64," + base64.b64encode(payload).decode("ascii")
                        converted_unique.add(digest)
                        after_unique[digest] = len(payload)
                    else:
                        after_unique[digest] = len(original)
                else:
                    after_unique[digest] = len(original)
        else:
            after_unique[digest] = len(original)

        cache[cache_key] = optimized_uri
        return optimized_uri

    updated = EMBEDDED_IMAGE_URI.sub(optimize, text)
    return updated, {
        "image_uri_occurrences": len(EMBEDDED_IMAGE_URI.findall(text)),
        "unique_image_payloads": len(before_unique),
        "converted_unique_payloads": len(converted_unique),
        "before_unique_bytes": sum(before_unique.values()),
        "after_unique_bytes": sum(after_unique.values()),
    }


def _spec_rows(specs: list[str], lang: str) -> list[list[str]]:
    rows = []
    generic = ROW_LABELS[lang]["specification"]
    for spec in specs:
        if ":" in spec:
            label, value = spec.split(":", 1)
            label = label.strip()
            value = value.strip()
            if label and value:
                rows.append([label, value])
                continue
        rows.append([generic, spec])
    return rows


def _type_images(kind: str, slug: str, image_map: dict[str, str]) -> list[str]:
    paths = _image_paths_for_type(kind, slug)
    return [image_map[path] for path in paths]


def build_categories_for_language(
    lang: str,
    image_map: dict[str, str],
    root: Path = ROOT,
) -> list[dict]:
    """Build the two catalog categories from their reviewed localized JSON."""
    if lang not in LANGS:
        raise ValueError(f"Unsupported catalog locale: {lang}")
    root = Path(root).resolve()
    labels = ROW_LABELS[lang]
    tanker_data = _read_locale_data(root, lang, "tankers")
    trailer_data = _read_locale_data(root, lang, "trailers")
    tanker_ui = tanker_data["ui"]
    trailer_ui = trailer_data["ui"]

    tanker_items = []
    for item in tanker_data["types"]:
        images = _type_images("tankers", item["slug"], image_map)
        gallery_label = tanker_ui["galleryView"]
        groups = [
            [labels["overview"], [[labels["description"], item["summary"]]]],
            [tanker_ui["specifications"], _spec_rows(item["specs"], lang)],
            [tanker_ui["features"], [[labels["feature"], value] for value in item["features"]]],
            [labels["configuration"], [[labels["note"], tanker_ui["note"]]]],
        ]
        tanker_items.append({
            "display": item["name"],
            "sub": item["summary"],
            "hero": None,
            "gallery": images,
            "groups": groups,
            "galleryKinds": [f"{gallery_label} {index}" for index in range(1, len(images) + 1)],
        })

    trailer_items = []
    for item in trailer_data["types"]:
        images = _type_images("trailers", item["slug"], image_map)
        gallery_label = trailer_ui["photoView"]
        common_rows = [[labels["option"], value] for value in trailer_ui["commonOptions"]]
        common_rows.append([trailer_ui["axleWeightTitle"], trailer_ui["axleWeightNote"]])
        groups = [
            [labels["overview"], [[trailer_ui["use"], item["use"]]]],
            [trailer_ui["specifications"], _spec_rows(item["specs"], lang)],
            [trailer_ui["features"], [[labels["feature"], value] for value in item["features"]]],
            [trailer_ui["commonOptionsTitle"], common_rows],
        ]
        trailer_items.append({
            "display": item["name"],
            "sub": item["use"],
            "hero": None,
            "gallery": images,
            "groups": groups,
            "galleryKinds": [f"{gallery_label} {index}" for index in range(1, len(images) + 1)],
        })

    categories = [
        {
            "slug": "tankers",
            "label": tanker_ui["category"],
            "eyebrow": tanker_ui["category"] if lang == "ar" else tanker_ui["category"].upper(),
            "description": tanker_ui["description"],
            "note": tanker_ui["note"],
            "cover": image_map[build_tankers.TANKER_IMAGE],
            "items": tanker_items,
        },
        {
            "slug": "trailers",
            "label": trailer_ui["category"],
            "eyebrow": trailer_ui["category"] if lang == "ar" else trailer_ui["category"].upper(),
            "description": trailer_ui["description"],
            "commonOptionsTitle": trailer_ui["commonOptionsTitle"],
            "commonOptions": trailer_ui["commonOptions"],
            "axleWeightTitle": trailer_ui["axleWeightTitle"],
            "axleWeightNote": trailer_ui["axleWeightNote"],
            "photoNote": trailer_ui["photoNote"],
            "cover": image_map[build_trailers.TRAILER_IMAGE],
            "items": trailer_items,
        },
    ]
    if [len(category["items"]) for category in categories] != [9, 7]:
        raise ValueError(f"{lang}: expected nine tanker and seven semi-trailer type entries")
    return categories


def _parse_const(text: str, name: str):
    match = re.search(r"const\s+" + re.escape(name) + r"\s*=\s*", text)
    if not match:
        raise ValueError(f"Missing JavaScript constant {name}")
    value, end = json.JSONDecoder().raw_decode(text, match.end())
    return value, match.start(), match.end(), end


def _set_const(text: str, name: str, value) -> str:
    _, _, start, end = _parse_const(text, name)
    encoded = json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    return text[:start] + encoded + text[end:]


def _catalog_with_categories(catalog: list[dict], categories: list[dict]) -> list[dict]:
    new_slugs = {category["slug"] for category in categories}
    seen = set()
    for category in catalog:
        slug = category.get("slug")
        if slug in new_slugs:
            if slug in seen:
                raise ValueError(f"Duplicate existing catalog category: {slug}")
            seen.add(slug)
    remaining = [category for category in catalog if category.get("slug") not in new_slugs]
    pump_index = next((i for i, category in enumerate(remaining) if category.get("slug") == "pumps"), None)
    if pump_index is None:
        raise ValueError("Could not locate the Trailer Concrete Pumps insertion point")
    insert_at = pump_index + 1
    return remaining[:insert_at] + categories + remaining[insert_at:]


def _button_slug(match: re.Match[str]) -> str | None:
    opening_end = match.group(0).find(">")
    if opening_end < 0:
        return None
    opening = match.group(0)[:opening_end + 1]
    found = re.search(r"\bdata-category\s*=\s*([\"'])(.*?)\1", opening, re.IGNORECASE | re.DOTALL)
    return found.group(2) if found else None


def _upsert_category_buttons(text: str, categories: list[dict]) -> str:
    slugs = {category["slug"] for category in categories}
    preserved = []
    for match in CATALOG_BUTTON.finditer(text):
        if _button_slug(match) not in slugs:
            continue
        preserved.append((match.start(), match.end()))
    if preserved:
        pieces = []
        cursor = 0
        for start, end in preserved:
            pieces.append(text[cursor:start])
            cursor = end
        pieces.append(text[cursor:])
        text = "".join(pieces)

    pump_buttons = [match for match in CATALOG_BUTTON.finditer(text) if _button_slug(match) == "truck-mounted-pumps"]
    if len(pump_buttons) != 1:
        raise ValueError("Could not locate exactly one truck-mounted-pumps catalog button")
    pump = pump_buttons[0]
    additions = "".join(
        '<button aria-pressed="false" class="category-btn" '
        f'data-category="{category["slug"]}" type="button">{category["label"]}</button>'
        for category in categories
    )
    return text[:pump.end()] + additions + text[pump.end():]


def _sync_catalog_text(text: str, lang: str, image_map: dict[str, str]) -> tuple[str, dict[str, int]]:
    categories = build_categories_for_language(lang, image_map)
    catalog, *_ = _parse_const(text, "CATALOG")
    catalog = _catalog_with_categories(catalog, categories)
    text = _set_const(text, "CATALOG", catalog)
    text = _upsert_category_buttons(text, categories)
    text, compact_stats = compact_catalog_image_data(text)
    text, embedded_stats = optimize_embedded_catalog_images(text)
    text, final_compact_stats = compact_catalog_image_data(text)
    embedded_stats["duplicate_image_references"] = final_compact_stats["duplicate_image_references"]
    embedded_stats["unique_images_in_bank"] = final_compact_stats["unique_images"]
    embedded_stats["removed_gallery_views"] = compact_stats["removed_gallery_views"]
    eager_count = text.count('loading="eager"')
    lazy_count = text.count('loading="lazy" decoding="async"')
    if eager_count:
        if eager_count < 2:
            raise ValueError(f"{SUFFIX[lang]} catalog: incomplete eager image-markup pattern")
        text = text.replace('loading="eager"', 'loading="lazy" decoding="async"')
    elif lazy_count < 2:
        raise ValueError(f"{SUFFIX[lang]} catalog: expected lazy-loadable card and gallery image markup")
    for marker in ("</script>", "</body>", "</html>", "function switchCategory"):
        if marker not in text:
            raise ValueError(f"{SUFFIX[lang]} catalog is structurally incomplete: missing {marker}")
    return text, embedded_stats


def sync_catalogs(
    root: Path = ROOT,
    *,
    check_only: bool = False,
    image_map: dict[str, str] | None = None,
    image_stats: dict[str, int] | None = None,
) -> dict[str, int]:
    """Upsert all new categories into all eight standalone localized catalogs.

    A precomputed image map/stat pair may be supplied by the locale generator so
    all approved photos are compressed only once per full generation run.
    """
    root = Path(root).resolve()
    if (image_map is None) != (image_stats is None):
        raise ValueError("Pass both image_map and image_stats, or neither")
    if image_map is None:
        image_map, image_stats = build_optimized_image_map(root)
    changed = 0
    embedded_before = 0
    embedded_after = 0
    embedded_converted = 0
    duplicate_refs = 0
    unique_bank_images = 0
    removed_gallery_views = 0
    for lang in LANGS:
        path = root / f"SCOR_Catalog_{SUFFIX[lang]}.html"
        if not path.is_file():
            raise FileNotFoundError(f"Missing localized standalone catalog: {path}")
        original = path.read_text(encoding="utf-8")
        updated, embedded_stats = _sync_catalog_text(original, lang, image_map)
        embedded_before += embedded_stats["before_unique_bytes"]
        embedded_after += embedded_stats["after_unique_bytes"]
        embedded_converted += embedded_stats["converted_unique_payloads"]
        duplicate_refs += embedded_stats["duplicate_image_references"]
        unique_bank_images += embedded_stats["unique_images_in_bank"]
        removed_gallery_views += embedded_stats["removed_gallery_views"]
        if updated != original:
            if check_only:
                raise RuntimeError(f"{path.name}: catalog data or embedded images need synchronization")
            path.write_text(updated, encoding="utf-8")
            changed += 1

    print(
        f"{'Verified' if check_only else 'Updated'} all {len(LANGS)} standalone catalogs "
        f"({changed} file(s) {'would change' if check_only else 'changed'})."
    )
    print(
        f"Approved source set: {image_stats['type_specific_sources']} type photos plus 2 category covers; "
        f"source bytes {image_stats['original_bytes']:,} -> WebP {image_stats['webp_bytes']:,} "
        f"({100 * (1 - image_stats['webp_bytes'] / image_stats['original_bytes']):.1f}% smaller). "
        f"One main image per product is retained; source JPEGs are unchanged."
    )
    average_before = embedded_before / len(LANGS)
    average_after = embedded_after / len(LANGS)
    print(
        f"Retained catalog images: average unique payload {average_before / 1024 / 1024:.2f} -> "
        f"{average_after / 1024 / 1024:.2f} MiB per catalog; "
        f"{removed_gallery_views:,} additional gallery views omitted across locales; "
        f"{embedded_converted} retained image payload(s) converted/resized."
    )
    print(
        f"Self-contained image deduplication: {duplicate_refs:,} repeated references now point to "
        f"{unique_bank_images:,} inline bank entries across eight locales."
    )
    return {
        "changed_catalogs": changed,
        "embedded_unique_bytes_before": embedded_before,
        "embedded_unique_bytes_after": embedded_after,
        "embedded_converted_payloads": embedded_converted,
        "deduplicated_image_references": duplicate_refs,
        "bank_image_entries": unique_bank_images,
        "omitted_gallery_views": removed_gallery_views,
        **image_stats,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="validate without writing catalogs")
    args = parser.parse_args()
    sync_catalogs(check_only=args.check)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
