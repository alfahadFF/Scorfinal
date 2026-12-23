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

To keep every standalone catalog below WhatsApp's 10 MB sharing limit, each product retains only one main image (the designated hero image, or its first approved view); additional product-gallery images and captions are omitted. Category cover images remain. Product images are optimized as WebP where appropriate, and unused image payloads are pruned. Each image used by the catalog is stored once in the inline `CATALOG_IMAGE_BANK`, keeping every HTML file self-contained while reducing each catalog to a single product photo per item. Original site images remain unchanged; all text specifications and product details are retained.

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

QA verifies the complete HTML shell, all 14 category controls and category/product counts, the 10 MB per-file limit, no more than one main image per product, the localized main-photo mapping for all 9 tanker types and 7 semi-trailer types, existing product/model IDs and numeric specifications, all 8 skid-steer models, the RS Series attachment, and all 13 truck-mounted concrete-pump models. Truck-mounted concrete pumps remain a separate category. Arabic retains 149 existing cards plus the 16 new type cards (165 total); the other seven catalogs contain 166 cards each.
