#!/usr/bin/env python3
"""Structural and data-integrity checks for generated localized catalogs."""
from collections import Counter
from copy import deepcopy
from html.parser import HTMLParser
from pathlib import Path
import json
import re
import sys

import localize_catalog as loc
import catalog_page_extractor as catalog_pages

EXPECTED = {
    'wheel': 11,
    'pumps': 10,
    'mixers': 17,
    'wheel-loaders': 6,
    'backhoe-loaders': 2,
    'skid-steer-loaders': 8,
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
    assert len(counts) == 12 and sum(counts.values()) == 150, f'{lang}: expected 12 categories and 150 items'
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


def parse_html_constants(path, names=('UI', 'CATALOG', 'CATALOG_ADDITIONS')):
    text = Path(path).read_text(encoding='utf-8')
    data = {}
    for name in names:
        m = re.search(r'const\s+' + re.escape(name) + r'\s*=\s*', text)
        assert m, f'{path}: missing {name}'
        data[name], _ = json.JSONDecoder().raw_decode(text, m.end())
    return text, data


class ControlParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.category_buttons = []
        self.category_labels = {}
        self.current_category = None
        self.current_label_parts = []
        self.has_select = False
        self.has_language_switch = False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        classes = set((attrs.get('class') or '').split())
        if tag == 'select':
            self.has_select = True
        if 'hreflang' in attrs or 'data-lang' in attrs or 'data-language' in attrs:
            self.has_language_switch = True
        if classes.intersection({'language-switch', 'lang-switch', 'locale-switch'}):
            self.has_language_switch = True
        if tag == 'button' and attrs.get('data-category'):
            self.current_category = attrs['data-category']
            self.current_label_parts = []
            self.category_buttons.append(self.current_category)

    def handle_data(self, data):
        if self.current_category is not None:
            self.current_label_parts.append(data)

    def handle_endtag(self, tag):
        if tag == 'button' and self.current_category is not None:
            self.category_labels[self.current_category] = ''.join(self.current_label_parts).strip()
            self.current_category = None
            self.current_label_parts = []


def assert_catalog_controls(text, catalog, additions, path):
    parser = ControlParser()
    parser.feed(text)
    slugs = {category.get('slug') for category in catalog}
    slugs.update(additions)
    assert set(parser.category_buttons) == slugs, (
        f'{path}: category buttons do not match catalog categories: '
        f'{parser.category_buttons} vs {sorted(slugs)}'
    )
    assert len(parser.category_buttons) == len(slugs), f'{path}: duplicate category button'
    assert not parser.has_select and not parser.has_language_switch, (
        f'{path}: catalog contains a language switch or selector'
    )
    return parser


def assert_all_catalogs(source):
    suffix = {
        'en':'EN', 'ar':'AR', 'de':'DE', 'tr':'TR', 'fr':'FR',
        'es-419':'ES-419', 'pt-br':'PT-BR', 'af':'AF',
    }
    html_lang = {
        'en':'en', 'ar':'ar', 'de':'de', 'tr':'tr', 'fr':'fr',
        'es-419':'es-419', 'pt-br':'pt-BR', 'af':'af',
    }
    expected_slugs = set(EXPECTED)
    expected_ar = dict(EXPECTED)
    expected_ar.update({
        'mixers':11,
        'wheel-loaders':8,
        'backhoe-loaders':5,
    })
    expected_ar_total = 149
    source_category = next(c for c in source['CATALOG'] if c.get('slug') == 'skid-steer-loaders')
    assert source_category == catalog_pages.build_skid_category('en'), (
        'English source skid-steer category differs from its localized product pages'
    )

    for language, file_suffix in suffix.items():
        path = loc.ROOT / f'SCOR_Catalog_{file_suffix}.html'
        text, data = parse_html_constants(path, names=('CATALOG', 'CATALOG_ADDITIONS'))
        catalog, additions = data['CATALOG'], data['CATALOG_ADDITIONS']
        counts = all_category_counts(catalog, additions)
        assert set(counts) == expected_slugs, f'{path.name}: category set incomplete: {sorted(counts)}'
        expected_counts = expected_ar if language == 'ar' else EXPECTED
        assert counts == expected_counts, f'{path.name}: category/product counts differ: {counts}'
        assert sum(counts.values()) == (expected_ar_total if language == 'ar' else 150), (
            f'{path.name}: unexpected total product count'
        )
        assert f'<html dir="{"rtl" if language == "ar" else "ltr"}" lang="{html_lang[language]}">' in text[:500], (
            f'{path.name}: incorrect language/direction metadata'
        )
        assert counts['skid-steer-loaders'] == 8 and counts['truck-mounted-pumps'] == 13, (
            f'{path.name}: missing a skid-steer model or truck-mounted pump'
        )
        assert len(additions.get('attachments', {}).get('items', [])) == 1, (
            f'{path.name}: expected one RS Series attachment addition'
        )
        controls = assert_catalog_controls(text, catalog, additions, path.name)

        skid = next(c for c in catalog if c.get('slug') == 'skid-steer-loaders')
        skid_button = controls.category_labels['skid-steer-loaders']
        if language == 'ar':
            assert skid_button == 'اللوادر الانزلاقية', f'{path.name}: Arabic category button not localized'
        else:
            assert skid_button == skid.get('label'), f'{path.name}: translated skid-steer button/heading mismatch'
        expected_models = [display for _, display in catalog_pages.MODELS]
        actual_models = [item.get('display') for item in skid.get('items', [])]
        assert Counter(actual_models) == Counter(expected_models), (
            f'{path.name}: skid-steer model list changed'
        )
        if language == 'ar':
            assert skid.get('eyebrow') == skid.get('label'), (
                f'{path.name}: skid-steer eyebrow is not localized'
            )
            truck_items = additions.get('truck-mounted-pumps', {}).get('items', [])
            expected_truck_models = [display for _, display in catalog_pages.TRUCK_PUMP_MODELS]
            actual_truck_models = [item.get('display') for item in truck_items]
            assert actual_truck_models == expected_truck_models, (
                f'{path.name}: Arabic truck-pump model order/list differs from product pages'
            )
            expected_truck_groups = catalog_pages.build_truck_pump_spec_groups('ar')
            for item in truck_items:
                assert item.get('groups') == expected_truck_groups[item['display']], (
                    f'{path.name}: {item["display"]} specs differ from its Arabic product page'
                )
        else:
            expected_skid = catalog_pages.build_skid_category(language)
            assert skid == expected_skid, (
                f'{path.name}: skid-steer specs differ from the localized product pages'
            )
            assert_numeric_values_preserved([source_category], {}, [skid], {})

    print('PASS all 8 catalogs: 12 categories each; skid-steer (8), truck pumps (13), RS attachment; no language selector')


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
            print(f'PASS {target_path.name}: {target_path.stat().st_size:,} bytes; 12 categories, 150 items; images, IDs, and numeric specs intact')
        else:
            print(f'PREFLIGHT {loc.SUFFIX[lang]}: 12 categories, 150 items; images, IDs, and numeric specs intact')
    assert_all_catalogs(source)


if __name__ == '__main__':
    main()
