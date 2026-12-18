#!/usr/bin/env python3
"""Sync Arabic truck-mounted-pump catalog specs from Arabic product pages."""
import json
from pathlib import Path
import re

from catalog_page_extractor import build_truck_pump_spec_groups

ROOT = Path(__file__).resolve().parents[2]
CATALOG_PATH = ROOT / "SCOR_Catalog_AR.html"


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


def main():
    text = CATALOG_PATH.read_text(encoding="utf-8")
    additions, *_ = parse_const(text, "CATALOG_ADDITIONS")
    category = additions.get("truck-mounted-pumps")
    if not category:
        raise ValueError("Arabic catalog is missing the truck-mounted-pumps category")

    localized_groups = build_truck_pump_spec_groups("ar")
    items = category.get("items", [])
    displays = [item.get("display") for item in items]
    if len(items) != len(localized_groups) or set(displays) != set(localized_groups):
        raise ValueError("Arabic catalog pump models do not match the Arabic product pages")

    for item in items:
        item["groups"] = localized_groups[item["display"]]

    text = set_const(text, "CATALOG_ADDITIONS", additions)
    CATALOG_PATH.write_text(text, encoding="utf-8")
    print(f"Synced {len(items)} Arabic truck-pump cards from product pages in {CATALOG_PATH.name}")


if __name__ == "__main__":
    main()
