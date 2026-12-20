#!/usr/bin/env python3
"""Create optimized WebP sidecars and improve static-page image loading.

Original raster image assets are preserved. Apache serves a .webp sidecar for
requests whose Accept header supports WebP; clients without WebP support keep
the original JPEG/PNG/GIF. Animated GIFs are converted frame-by-frame. Static
HTML gets native lazy loading, async decoding, and intrinsic width/height where
dimensions can be resolved locally.
"""
from __future__ import annotations

import argparse
from collections import Counter
from html import escape, unescape
from html.parser import HTMLParser
from io import BytesIO
from pathlib import Path
import re
import sys
from urllib.parse import unquote, urlsplit
import xml.etree.ElementTree as ET

from PIL import Image, ImageOps, ImageSequence

ROOT = Path(__file__).resolve().parents[2]
IMAGE_ROOT = ROOT / "assets" / "img"
EXTRA_IMAGE_FILES = (
    ROOT / "api" / "mpdf" / "data" / "no_image.jpg",
    # Raster assets used outside /assets/img (the tree widget and press-kit previews).
    ROOT / "ajax" / "libs" / "jstree" / "3.2.1" / "themes" / "default" / "throbber.gif",
    ROOT / "ajax" / "libs" / "jstree" / "3.2.1" / "themes" / "default" / "32px.png",
    ROOT / "ajax" / "libs" / "jstree" / "3.2.1" / "themes" / "default" / "40px.png",
    ROOT / "assets" / "files" / "uploads" / "Press_Kit" / "icon-jpg.png",
    ROOT / "assets" / "files" / "uploads" / "Press_Kit" / "icon-ai.png",
    ROOT / "assets" / "files" / "uploads" / "Press_Kit" / "icon-eps.png",
    ROOT / "assets" / "files" / "uploads" / "Press_Kit" / "icon-pdf.png",
)
INPUT_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".gif"}
MAX_IMAGE_EDGE = 1400
WEBP_QUALITY = 78
WEBP_METHOD = 6
ATTR_RE = re.compile(
    r"\s+(?P<name>[A-Za-z_:][A-Za-z0-9_.:-]*)"
    r"(?:\s*=\s*(?:\"(?P<double>[^\"]*)\"|'(?P<single>[^']*)'|(?P<bare>[^\s>]+)))?"
)
NUMBER_RE = re.compile(r"^\s*(\d+(?:\.\d+)?)")


def _has_alpha(image: Image.Image) -> bool:
    return (
        image.mode in {"RGBA", "LA"}
        or (image.mode == "P" and "transparency" in image.info)
    )


def _webp_bytes(source: Path) -> tuple[bytes | None, tuple[int, int], tuple[int, int]]:
    """Return a smaller max-1400 WebP candidate, or None if not beneficial."""
    with Image.open(source) as opened:
        original_size = opened.size
        suffix = source.suffix.lower()
        if suffix == ".webp" and max(opened.size) <= MAX_IMAGE_EDGE:
            return None, original_size, opened.size

        if suffix == ".gif":
            frame_count = getattr(opened, "n_frames", 1)
            loop = opened.info.get("loop", 0)
            source_frames = []
            durations = []
            alpha = False
            for frame_index in range(frame_count):
                opened.seek(frame_index)
                frame = opened.copy()
                alpha = alpha or _has_alpha(frame)
                source_frames.append(frame)
                durations.append(frame.info.get("duration", opened.info.get("duration", 100)))

            frames = []
            for frame in source_frames:
                frame = ImageOps.exif_transpose(frame).convert("RGBA" if alpha else "RGB")
                frame.thumbnail((MAX_IMAGE_EDGE, MAX_IMAGE_EDGE), Image.Resampling.LANCZOS)
                frames.append(frame)
            output_size = frames[0].size
            buffer = BytesIO()
            frames[0].save(
                buffer,
                format="WEBP",
                save_all=frame_count > 1,
                append_images=frames[1:],
                duration=durations if frame_count > 1 else durations[0],
                loop=loop,
                quality=WEBP_QUALITY,
                method=WEBP_METHOD,
                lossless=alpha,
                alpha_quality=100,
            )
            payload = buffer.getvalue()
            return (payload if len(payload) < source.stat().st_size else None), original_size, output_size

        image = ImageOps.exif_transpose(opened)
        alpha = _has_alpha(image)
        image = image.convert("RGBA" if alpha else "RGB")
        image.thumbnail((MAX_IMAGE_EDGE, MAX_IMAGE_EDGE), Image.Resampling.LANCZOS)
        output_size = image.size
        preserve_alpha_losslessly = alpha and suffix != ".webp"
        # Honor the requested quality exactly; otherwise keep the source as fallback.
        buffer = BytesIO()
        image.save(
            buffer,
            format="WEBP",
            quality=WEBP_QUALITY,
            method=WEBP_METHOD,
            lossless=preserve_alpha_losslessly,
            alpha_quality=100,
        )
        payload = buffer.getvalue()
        if len(payload) < source.stat().st_size:
            return payload, original_size, output_size
    return None, original_size, output_size


def _image_sources() -> list[Path]:
    sources = [
        path for path in IMAGE_ROOT.rglob("*")
        if path.is_file()
        and path.suffix.lower() in INPUT_EXTENSIONS
        and not path.name.lower().endswith((".jpg.webp", ".jpeg.webp", ".png.webp", ".webp.webp", ".gif.webp"))
    ]
    sources.extend(path for path in EXTRA_IMAGE_FILES if path.is_file())
    return sorted(set(sources))


def optimize_image_assets(
    *,
    dry_run: bool = False,
    check_only: bool = False,
    force: bool = False,
) -> dict[str, int]:
    sources = _image_sources()
    stats = Counter()
    failures = []
    for source in sources:
        stats["source_files"] += 1
        stats["source_bytes"] += source.stat().st_size
        target = Path(str(source) + ".webp")
        if (
            target.is_file()
            and not force
            and target.stat().st_mtime_ns >= source.stat().st_mtime_ns
        ):
            stats["eligible_files"] += 1
            stats["eligible_source_bytes"] += source.stat().st_size
            stats["optimized_bytes"] += target.stat().st_size
            stats["sidecars_current"] += 1
            try:
                with Image.open(source) as opened:
                    if max(ImageOps.exif_transpose(opened).size) > MAX_IMAGE_EDGE:
                        stats["downscaled"] += 1
            except Exception:
                pass
            continue
        try:
            payload, original_size, output_size = _webp_bytes(source)
        except Exception as exc:
            failures.append(f"{source.relative_to(ROOT)}: {exc}")
            continue
        if payload is None:
            if source.suffix.lower() == ".webp" and max(output_size) <= MAX_IMAGE_EDGE:
                stats["already_webp"] += 1
            else:
                stats["not_smaller"] += 1
            if target.is_file():
                if check_only:
                    failures.append(f"Stale sidecar is no longer smaller at quality {WEBP_QUALITY}: {target.relative_to(ROOT)}")
                elif dry_run:
                    stats["sidecars_would_remove"] += 1
                else:
                    target.unlink()
                    stats["sidecars_removed"] += 1
            continue

        stats["eligible_files"] += 1
        stats["eligible_source_bytes"] += source.stat().st_size
        stats["optimized_bytes"] += len(payload)
        stats["downscaled"] += int(output_size != original_size)
        target = Path(str(source) + ".webp")
        if target.is_file() and target.read_bytes() == payload:
            stats["sidecars_current"] += 1
            continue
        if check_only:
            failures.append(f"Missing or outdated optimized sidecar: {target.relative_to(ROOT)}")
        elif not dry_run:
            target.write_bytes(payload)
            stats["sidecars_written"] += 1
        else:
            stats["sidecars_would_write"] += 1

    if failures:
        raise RuntimeError("Image asset checks failed:\n" + "\n".join(failures[:30]))
    return dict(stats)


def _parse_attrs(tag: str) -> dict[str, str | None]:
    attrs: dict[str, str | None] = {}
    for match in ATTR_RE.finditer(tag, 4, len(tag) - 1):
        name = match.group("name").lower()
        value = match.group("double")
        if value is None:
            value = match.group("single")
        if value is None:
            value = match.group("bare")
        attrs[name] = unescape(value) if value is not None else None
    return attrs


def _set_attr(tag: str, name: str, value: str) -> str:
    pattern = re.compile(
        rf"(?P<prefix>\s+{re.escape(name)}\s*=\s*)(?P<quote>[\"'])(?P<value>.*?)(?P=quote)",
        re.IGNORECASE | re.DOTALL,
    )
    match = pattern.search(tag)
    escaped = escape(value, quote=True)
    if match:
        return tag[:match.start("value")] + escaped + tag[match.end("value"):]
    insertion = tag.rfind("/>") if tag.rstrip().endswith("/>") else tag.rfind(">")
    if insertion < 0:
        return tag
    return tag[:insertion] + f' {name}="{escaped}"' + tag[insertion:]


def _numeric_dimension(value: str | None) -> float | None:
    if value is None:
        return None
    match = NUMBER_RE.match(value)
    if not match:
        return None
    return float(match.group(1))


def _resolve_image_path(html_path: Path, src: str | None) -> Path | None:
    if not src:
        return None
    src = unescape(src.strip())
    if not src or src.startswith(("data:", "blob:", "//")):
        return None
    parsed = urlsplit(src)
    if parsed.scheme or parsed.netloc:
        return None
    url_path = unquote(parsed.path)
    if not url_path:
        return None
    candidates = []
    if url_path.startswith("/"):
        candidates.append(ROOT / url_path.lstrip("/"))
    else:
        candidates.append(html_path.parent / url_path)
        candidates.append(ROOT / url_path)
    for candidate in candidates:
        try:
            resolved = candidate.resolve()
            resolved.relative_to(ROOT)
        except (OSError, ValueError):
            continue
        if resolved.is_file():
            return resolved
    return None


def _read_image_dimensions(path: Path) -> tuple[int, int] | None:
    try:
        if path.suffix.lower() == ".svg":
            root = ET.parse(path).getroot()
            view_box = root.attrib.get("viewBox") or root.attrib.get("viewbox")
            width = _numeric_dimension(root.attrib.get("width"))
            height = _numeric_dimension(root.attrib.get("height"))
            if (not width or not height) and view_box:
                values = re.split(r"[\s,]+", view_box.strip())
                if len(values) == 4:
                    width = width or float(values[2])
                    height = height or float(values[3])
            if width and height:
                return max(1, round(width)), max(1, round(height))
            return None
        with Image.open(path) as image:
            return image.size
    except Exception:
        return None


def _image_dimensions(html_path: Path, src: str | None, cache: dict[Path, tuple[int, int] | None]):
    path = _resolve_image_path(html_path, src)
    if path is None:
        return None
    if path not in cache:
        cache[path] = _read_image_dimensions(path)
    return cache[path]


def _is_chrome_image(attrs: dict[str, str | None]) -> bool:
    src = (attrs.get("src") or attrs.get("data-src") or "").lower()
    classes = set((attrs.get("class") or "").lower().split())
    alt = (attrs.get("alt") or "").strip().lower()
    return (
        "logo" in classes
        or "social" in classes
        or "scor-flag" in classes
        or "scor-logo" in src
        or "/flags/" in src
        or "/icons/" in src
        or "/favicon" in src
        or "socialmedia" in src
        or alt in {"scor", "scor logo"}
    )


def _is_priority_image(attrs: dict[str, str | None]) -> bool:
    classes = set((attrs.get("class") or "").lower().split())
    src = (attrs.get("src") or attrs.get("data-src") or "").lower()
    return (
        (attrs.get("fetchpriority") or "").lower() == "high"
        or "hero" in classes
        or ("slide" in classes and "active" in classes)
        or "main-image" in classes
        or "custom/index/slides/1.jpg" in src
    )


def _eligible_primary(attrs: dict[str, str | None]) -> bool:
    src = attrs.get("src") or attrs.get("data-src") or attrs.get("data-lazy-src")
    return bool(src) and not _is_chrome_image(attrs)


class _ImageTagParser(HTMLParser):
    def __init__(self, text: str):
        super().__init__(convert_charrefs=False)
        self.text = text
        self.tags: list[tuple[int, int, str, dict[str, str | None]]] = []
        self.line_offsets = [0]
        for match in re.finditer("\n", text):
            self.line_offsets.append(match.end())

    def _capture(self, tag: str, attrs):
        if tag.lower() != "img":
            return
        line, column = self.getpos()
        start = self.line_offsets[min(line - 1, len(self.line_offsets) - 1)] + column
        raw = self.get_starttag_text()
        if raw:
            self.tags.append((start, start + len(raw), raw, dict(attrs)))

    def handle_starttag(self, tag: str, attrs):
        self._capture(tag, attrs)

    def handle_startendtag(self, tag: str, attrs):
        self._capture(tag, attrs)


def optimize_html_text(text: str, html_path: Path, dim_cache: dict[Path, tuple[int, int] | None]):
    parser = _ImageTagParser(text)
    parser.feed(text)
    tags = parser.tags
    if not tags:
        return text, Counter()

    priority_candidates = [
        i for i, (_, _, _, attrs) in enumerate(tags)
        if _is_priority_image(attrs) and _eligible_primary(attrs)
    ]
    primary_index = priority_candidates[0] if priority_candidates else next(
        (i for i, (_, _, _, attrs) in enumerate(tags) if _eligible_primary(attrs)),
        None,
    )
    changes = Counter()
    edits = []
    for index, (start, end, raw, original_attrs) in enumerate(tags):
        attrs = {key.lower(): value for key, value in original_attrs.items()}
        is_primary = index == primary_index
        updated = raw

        # Decode off the main rendering path for all HTML image elements.
        if (attrs.get("decoding") or "").lower() != "async":
            updated = _set_attr(updated, "decoding", "async")
            changes["decoding_async"] += 1

        is_brand_logo = (
            "logo" in set((attrs.get("class") or "").lower().split())
            or "scor-logo" in (attrs.get("src") or "").lower()
        )
        desired_loading = "eager" if is_primary or is_brand_logo else "lazy"
        if (attrs.get("loading") or "").lower() != desired_loading:
            updated = _set_attr(updated, "loading", desired_loading)
            changes[f"loading_{desired_loading}"] += 1
        if is_primary and attrs.get("fetchpriority", "").lower() != "high":
            updated = _set_attr(updated, "fetchpriority", "high")
            changes["fetchpriority_high"] += 1

        src = attrs.get("src") or attrs.get("data-src") or attrs.get("data-lazy-src")
        dimensions = _image_dimensions(html_path, src, dim_cache)
        if dimensions:
            natural_width, natural_height = dimensions
            width = _numeric_dimension(attrs.get("width"))
            height = _numeric_dimension(attrs.get("height"))
            if width is None and height is None:
                updated = _set_attr(updated, "width", str(natural_width))
                updated = _set_attr(updated, "height", str(natural_height))
                changes["dimension_pairs_added"] += 1
            elif width is not None and height is None:
                updated = _set_attr(updated, "height", str(max(1, round(width * natural_height / natural_width))))
                changes["single_dimension_completed"] += 1
            elif height is not None and width is None:
                updated = _set_attr(updated, "width", str(max(1, round(height * natural_width / natural_height))))
                changes["single_dimension_completed"] += 1

        if updated != raw:
            edits.append((start, end, updated))
            changes["tags_changed"] += 1

    for start, end, updated in reversed(edits):
        text = text[:start] + updated + text[end:]
    changes["img_tags_seen"] = len(tags)
    return text, changes


def optimize_html_files(*, dry_run: bool = False, check_only: bool = False) -> dict[str, int]:
    paths = sorted(
        path for path in ROOT.rglob("*.html")
        if ".git" not in path.parts
        and "review" not in path.parts
        and not path.name.startswith("SCOR_Catalog_")
    )
    totals = Counter()
    failures = []
    dim_cache: dict[Path, tuple[int, int] | None] = {}
    changed_pages = 0
    for path in paths:
        original_bytes = path.read_bytes()
        text = original_bytes.decode("utf-8", errors="surrogateescape")
        updated, stats = optimize_html_text(text, path, dim_cache)
        totals.update(stats)
        if updated == text:
            continue
        changed_pages += 1
        if check_only:
            failures.append(f"HTML image markup needs optimization: {path.relative_to(ROOT)}")
        elif not dry_run:
            path.write_bytes(updated.encode("utf-8", errors="surrogateescape"))
    if failures:
        raise RuntimeError("HTML image checks failed:\n" + "\n".join(failures[:30]))
    totals["html_files_scanned"] = len(paths)
    totals["html_files_changed"] = changed_pages if not check_only else 0
    totals["html_files_would_change"] = changed_pages if dry_run else 0
    return dict(totals)


def _print_image_stats(stats: dict[str, int], *, check_only: bool, dry_run: bool):
    action = "Verified" if check_only else ("Would create/update" if dry_run else "Created/updated")
    before = stats.get("eligible_source_bytes", 0)
    after = stats.get("optimized_bytes", 0)
    saving_pct = (100 * (before - after) / before) if before else 0.0
    written = stats.get("sidecars_would_write", 0) if dry_run else stats.get("sidecars_written", 0)
    removed = stats.get("sidecars_would_remove", 0) if dry_run else stats.get("sidecars_removed", 0)
    write_label = "would be written" if dry_run else "written"
    remove_label = "would be removed" if dry_run else "removed"
    print(
        f"{action} {stats.get('eligible_files', 0)} quality-{WEBP_QUALITY} WebP sidecars from "
        f"{stats.get('source_files', 0)} local source images; "
        f"{stats.get('downscaled', 0)} source images over 1,400 px are resized. "
        f"Eligible image bytes {before:,} -> {after:,} ({saving_pct:.1f}% smaller); "
        f"{written} {write_label}, {removed} stale sidecars {remove_label}, "
        f"{stats.get('sidecars_current', 0)} already current, "
        f"{stats.get('already_webp', 0)} small WebP sources left untouched, "
        f"{stats.get('not_smaller', 0)} originals retained because quality-{WEBP_QUALITY} WebP was not smaller."
    )


def _print_html_stats(stats: dict[str, int], *, check_only: bool, dry_run: bool):
    action = "Verified" if check_only else ("Would optimize" if dry_run else "Optimized")
    print(
        f"{action} image markup in {stats.get('html_files_scanned', 0)} HTML pages; "
        f"{stats.get('img_tags_seen', 0)} image tags scanned, "
        f"{stats.get('loading_lazy', 0)} set to lazy, {stats.get('loading_eager', 0)} kept/promoted as eager, "
        f"{stats.get('fetchpriority_high', 0)} marked high priority, "
        f"{stats.get('dimension_pairs_added', 0) + stats.get('single_dimension_completed', 0)} dimension pair(s) fixed; "
        f"{stats.get('html_files_changed', 0)} page(s) changed."
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true", help="report changes without writing")
    parser.add_argument("--check", action="store_true", help="fail if optimized variants/markup are missing")
    parser.add_argument("--force", action="store_true", help="rebuild sidecars even when newer than their source")
    parser.add_argument("--assets-only", action="store_true", help="only create/check WebP sidecars")
    parser.add_argument("--html-only", action="store_true", help="only add image-loading hints/dimensions")
    args = parser.parse_args()
    if args.assets_only and args.html_only:
        parser.error("--assets-only and --html-only cannot be used together")
    if args.check and args.dry_run:
        parser.error("--check and --dry-run cannot be used together")

    if not args.html_only:
        _print_image_stats(
            optimize_image_assets(dry_run=args.dry_run, check_only=args.check, force=args.force),
            check_only=args.check,
            dry_run=args.dry_run,
        )
    if not args.assets_only:
        _print_html_stats(
            optimize_html_files(dry_run=args.dry_run, check_only=args.check),
            check_only=args.check,
            dry_run=args.dry_run,
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
