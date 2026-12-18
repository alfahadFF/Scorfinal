# SCOR catalog localization

This tool builds the four generated localized copies of the root catalog from `SCOR_Catalog_EN.html`:

- `SCOR_Catalog_FR.html` — French
- `SCOR_Catalog_ES-419.html` — Latin American Spanish
- `SCOR_Catalog_PT-BR.html` — Brazilian Portuguese
- `SCOR_Catalog_AF.html` — Afrikaans

The existing skid-steer category is sourced from the corresponding localized product pages in each language. Embedded image galleries are reused from the established Arabic catalog so every catalog remains self-contained and uses the same model imagery. The translator uses Python's standard library; reviewed phrase/specification translations are stored as UTF-8, five-column TSV files in `data/`.

From the repository root, sync the core catalogs, preview the generated locales, write them, then run QA:

```sh
python tools/catalog-localization/sync_skid_steer.py
python tools/catalog-localization/sync_arabic_truck_pumps.py
python tools/catalog-localization/localize_catalog.py --dry-run
python tools/catalog-localization/localize_catalog.py
python tools/catalog-localization/qa_locales.py
```

The skid-steer sync updates the English, German, and Turkish catalog entries from their own product pages; Arabic already has that category. The Arabic truck-pump sync refreshes the 13 cards' specification groups directly from their localized Arabic product pages while preserving the embedded galleries and model metadata. The localization generator creates the French, Latin American Spanish, Brazilian Portuguese, and Afrikaans versions from the English catalog while using each locale's own skid-steer product data.

QA checks that all eight standalone catalogs expose the same 12 category buttons, include all 8 skid-steer models and 13 truck-mounted concrete-pump models, retain the RS Series rock-saw attachment, and contain no language selector. It also checks model IDs, image references, translated skid-steer data, and numerical specifications. For the Arabic truck-pump category, it verifies that each model's catalog specs exactly match the corresponding Arabic product page. Existing Arabic category/product counts are preserved; the other seven catalogs are expected to have 150 catalog cards each.
