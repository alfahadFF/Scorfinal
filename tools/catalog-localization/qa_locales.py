#!/usr/bin/env python3
"""Structural and data-integrity checks for generated localized catalogs."""
from collections import Counter
from copy import deepcopy
from pathlib import Path
import json
import re
import sys

import localize_catalog as loc

EXPECTED = {
    'wheel': 11,
    'pumps': 10,
    'mixers': 17,
    'wheel-loaders': 6,
    'backhoe-loaders': 2,
    'crawler-excavators': 11,
    'electric-forklifts': 9,
    'diesel-forklifts': 8,
    'attachments': 49,
    'mortar-spraying-machines': 6,
    'truck-mounted-pumps': 13,
}
NUM_RE = re.compile(r'\d+(?:[ ,.\u00a0\u202f]\d{3})*(?:[.,]\d+)?')
MODEL_RE = re.compile(r'\bSCOR\s+[A-Z]{1,5}\s*\d+[A-Z0-9]*(?:-[A-Z0-9]+)*', re.I)


def numeric_value(token):
    token = token.replace('\u00a0', ' ').replace('\u202f', ' ').replace(' ', '')
    separators = token.count('.') + token.count(',')
    if separators == 1:
        sep = '.' if '.' in token else ','
        left, right = token.split(sep)
        # A three-digit suffix is a grouping mark except for values such as 0.500.
        if len(right) == 3 and left != '0':
            return left + right
        return left + '.' + right
    if ',' in token and '.' in token:
        decimal = '.' if token.rfind('.') > token.rfind(',') else ','
        left, right = token.rsplit(decimal, 1)
        return re.sub(r'[,.]', '', left) + '.' + right
    return re.sub(r'[,.]', '', token)


def image_snapshot(catalog, additions):
    items = [it for category in catalog for it in category.get('items', [])]
    items += [it for category in additions.values() for it in category.get('items', [])]
    return [(it.get('hero'), list(it.get('gallery', []))) for it in items]


def model_snapshot(catalog, additions):
    items = [it for category in catalog for it in category.get('items', [])]
    items += [it for category in additions.values() for it in category.get('items', [])]
    return Counter(model for it in items for model in MODEL_RE.findall(str(it.get('display', ''))))


def all_category_counts(catalog, additions):
    counts = {category['slug']: len(category.get('items', [])) for category in catalog}
    for slug, extra in additions.items():
        counts[slug] = counts.get(slug, 0) + len(extra.get('items', []))
    return counts


def translate_data(lang, catalog, additions, ui):
    catalog = deepcopy(catalog)
    additions = deepcopy(additions)
    ui = deepcopy(ui)
    for category in catalog:
        category['label'] = loc.translate_text(category.get('label', ''), lang)
        category['eyebrow'] = loc.translate_text(category.get('eyebrow', ''), lang)
        for item in category.get('items', []):
            loc.translate_item(item, lang)
    for extra in additions.values():
        if extra.get('label'):
            extra['label'] = loc.translate_text(extra['label'], lang)
        if extra.get('eyebrow'):
            extra['eyebrow'] = loc.translate_text(extra['eyebrow'], lang)
        for item in extra.get('items', []):
            loc.translate_item(item, lang)
    ui = {key: loc.translate_text(value, lang) for key, value in ui.items()}
    return catalog, additions, ui


def assert_numeric_values_preserved(source_catalog, source_additions, target_catalog, target_additions):
    source_items = [it for category in source_catalog for it in category.get('items', [])]
    source_items += [it for category in source_additions.values() for it in category.get('items', [])]
    target_items = [it for category in target_catalog for it in category.get('items', [])]
    target_items += [it for category in target_additions.values() for it in category.get('items', [])]
    assert len(source_items) == len(target_items), 'Item count changed'
    for idx, (source, target) in enumerate(zip(source_items, target_items)):
        src_groups = source.get('groups', [])
        dst_groups = target.get('groups', [])
        assert len(src_groups) == len(dst_groups), f'Group count changed for item {idx}'
        for group_idx, (src_group, dst_group) in enumerate(zip(src_groups, dst_groups)):
            src_rows, dst_rows = src_group[1], dst_group[1]
            assert len(src_rows) == len(dst_rows), f'Row count changed for item {idx}, group {group_idx}'
            for row_idx, (src_row, dst_row) in enumerate(zip(src_rows, dst_rows)):
                if len(src_row) > 1 and len(dst_row) > 1:
                    src_numbers = [numeric_value(n) for n in NUM_RE.findall(str(src_row[1]))]
                    dst_numbers = [numeric_value(n) for n in NUM_RE.findall(str(dst_row[1]))]
                    assert src_numbers == dst_numbers, (
                        f'Numeric spec changed in item {idx}, group {group_idx}, row {row_idx}: '
                        f'{src_row[1]!r} -> {dst_row[1]!r}'
                    )


def assert_catalog_data(source_catalog, source_additions, target_catalog, target_additions, lang):
    counts = all_category_counts(target_catalog, target_additions)
    assert counts == EXPECTED, f'{lang}: category/item counts differ: {counts}'
    assert len(counts) == 11 and sum(counts.values()) == 142, f'{lang}: expected 11 categories and 142 items'
    assert image_snapshot(source_catalog, source_additions) == image_snapshot(target_catalog, target_additions), (
        f'{lang}: hero/gallery image references changed'
    )
    assert model_snapshot(source_catalog, source_additions) == model_snapshot(target_catalog, target_additions), (
        f'{lang}: product/model identifiers changed'
    )
    assert_numeric_values_preserved(source_catalog, source_additions, target_catalog, target_additions)
    assert all(target_catalog[i].get('label') for i in range(len(target_catalog))), f'{lang}: empty category label'
    assert all(value for value in loc.translate_text('Specifications may change without notice.', lang).split()), (
        f'{lang}: empty translated warning'
    )


def parse_html_constants(path):
    text = Path(path).read_text(encoding='utf-8')
    data = {}
    for name in ('UI', 'CATALOG', 'CATALOG_ADDITIONS'):
        m = re.search(r'const\s+' + re.escape(name) + r'\s*=\s*', text)
        assert m, f'{path}: missing {name}'
        data[name], _ = json.JSONDecoder().raw_decode(text, m.end())
    return text, data


def main():
    source_text, source = parse_html_constants(loc.SOURCE)
    for lang in loc.LANGS:
        target_catalog, target_additions, target_ui = translate_data(
            lang, source['CATALOG'], source['CATALOG_ADDITIONS'], source['UI']
        )
        assert_catalog_data(
            source['CATALOG'], source['CATALOG_ADDITIONS'],
            target_catalog, target_additions, lang,
        )
        assert target_ui['no_results'] != source['UI']['no_results'], f'{lang}: UI text not translated'
        assert target_ui['detail_suffix'] != source['UI']['detail_suffix'], f'{lang}: UI text not translated'

        target_path = loc.ROOT / f'SCOR_Catalog_{loc.SUFFIX[lang]}.html'
        if target_path.exists():
            target_text, out = parse_html_constants(target_path)
            assert f'<html dir="ltr" lang="{loc.HTML_LANG[lang]}">' in target_text, (
                f'{target_path.name}: wrong html lang attribute'
            )
            assert_catalog_data(
                source['CATALOG'], source['CATALOG_ADDITIONS'],
                out['CATALOG'], out['CATALOG_ADDITIONS'], lang,
            )
            assert out['UI']['no_results'] == target_ui['no_results'], f'{lang}: generated UI differs from preflight'
            assert 'lang="en"' not in target_text[:500], f'{target_path.name}: English html lang remains'
            print(f'PASS {target_path.name}: {target_path.stat().st_size:,} bytes; 11 categories, 142 items; images, IDs, and numeric specs intact')
        else:
            print(f'PREFLIGHT {loc.SUFFIX[lang]}: 11 categories, 142 items; images, IDs, and numeric specs intact')


if __name__ == '__main__':
    main()
