# SCOR catalog localization

This tool set maintains the eight independent, localized HTML catalogs:

- `SCOR_Catalog_EN.html` — English
- `SCOR_Catalog_AR.html` — Arabic
- `SCOR_Catalog_DE.html` — German
- `SCOR_Catalog_TR.html` — Turkish
- `SCOR_Catalog_FR.html` — French
- `SCOR_Catalog_ES-419.html` — Latin American Spanish
- `SCOR_Catalog_PT-BR.html` — Brazilian Portuguese
- `SCOR_Catalog_AF.html` — Afrikaans

The French, Latin American Spanish, Brazilian Portuguese, and Afrikaans catalogs are generated from English. Their skid-steer entries use each locale's product pages; reviewed tanker and semi-trailer content is overlaid from the corresponding per-language JSON in `tankers/` and `trailers/`. German and Turkish remain separately localized, and Arabic retains its existing category-count differences.

The catalog-only image pipeline embeds all **20 approved tanker type photos and 19 semi-trailer type photos** in every locale as WebP data URIs (maximum edge 1,400 px, quality 78), plus the two approved category-cover/fallback images. It also converts legacy embedded JPEG/PNG gallery payloads across all eight standalone catalogs (including Arabic) to smaller WebP where beneficial, resizes any over-size embedded images, and leaves already-efficient WebP and transparent artwork intact where recompression would increase bytes. Original site JPEGs remain unchanged. Each unique image used by catalog data is stored once in the inline `CATALOG_IMAGE_BANK`; compact references are expanded before the catalog renders, so the HTML remains self-contained without repeating large data URIs. Catalog cards and galleries use lazy image loading and asynchronous decoding; all captions and specifications remain available in the self-contained HTML files.

Image conversion requires Pillow:

```sh
python -m pip install -r tools/catalog-localization/requirements-images.txt
```

From the repository root, synchronize the shared product categories and generate/verify the standalone catalogs with:

```sh
python tools/catalog-localization/sync_skid_steer.py
python tools/catalog-localization/sync_arabic_truck_pumps.py
python tools/catalog-localization/sync_tanker_trailer_catalogs.py
python tools/catalog-localization/localize_catalog.py --dry-run
python tools/catalog-localization/localize_catalog.py
python tools/catalog-localization/qa_locales.py
python tools/catalog-localization/sync_tanker_trailer_catalogs.py --check
```

`localize_catalog.py` synchronizes the reviewed tanker/trailer data before and after generating the four translated copies. The standalone sync tool is also available when only those catalog entries need refreshing. The tanker and trailer page generators remain separate: they update the localized product pages, homepage/listing cards, menus, and sitemaps.

QA verifies the complete HTML shell, all 14 category controls and category/product counts, all 9 tanker types and 7 semi-trailer types in each locale, exact localized JSON content, all 39 approved type-photo references as compressed WebP, existing product/model IDs and numeric specifications, all 8 skid-steer models, the RS Series attachment, and all 13 truck-mounted concrete-pump models. Truck-mounted concrete pumps remain a separate category. Arabic retains 149 existing cards plus the 16 new type cards (165 total); the other seven catalogs contain 166 cards each.
