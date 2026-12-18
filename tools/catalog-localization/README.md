# SCOR catalog localization

This tool builds four localized copies of the root catalog from `SCOR_Catalog_EN.html`:

- `SCOR_Catalog_FR.html` — French
- `SCOR_Catalog_ES-419.html` — Latin American Spanish
- `SCOR_Catalog_PT-BR.html` — Brazilian Portuguese
- `SCOR_Catalog_AF.html` — Afrikaans

The translator uses only Python's standard library. Glossaries and reviewed phrase/specification translations are stored as UTF-8, five-column TSV files in `data/` (English source, then FR, ES-419, PT-BR, AF). Brand names, model identifiers, image references and numeric specifications are preserved; localizers are applied to the UI and catalog fields.

From the repository root, run the preflight and then the generator:

```sh
python tools/catalog-localization/qa_locales.py
python tools/catalog-localization/localize_catalog.py --dry-run
python tools/catalog-localization/localize_catalog.py
python tools/catalog-localization/qa_locales.py
```

The preflight checks the 11 category/142-card structure, image URI identity, SCOR model identifiers, and numeric values in specifications. The final QA also reads each generated HTML file and verifies its locale tag and embedded catalog data.
