# Tanker category localization data

This directory contains the source content and local page generator for the tanker semi-trailer category.

- `en.json`, `ar.json`, `de.json`, `tr.json`, `fr.json`, `es-419.json`, `pt-br.json`, and `af.json` hold the localized category labels and the nine tanker type descriptions, specifications, and features.
- `build_tankers.py` generates the category index and nine detail pages for every locale, adds a category card to each localized homepage and product listing, and appends the localized URLs to both XML sitemaps.
- `assets/img/scor-products/tankers/TANK-1.jpg` is the temporary tanker photo supplied by the user. It is shown on all nine tanker types for now; each card and detail image keeps its own localized type name/alt text so individual photos can be swapped in later.
- Do not replace tanker photos with concrete-pump photos or unrelated stock imagery.

From the repository root, regenerate the local files with:

```sh
python tools/catalog-localization/tankers/build_tankers.py
```

The generator only writes to this local workspace. It does not commit, push, upload, or publish anything.
