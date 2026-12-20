# Tanker category localization data

This directory contains the source content and local page generator for the tanker semi-trailer category.

- `en.json`, `ar.json`, `de.json`, `tr.json`, `fr.json`, `es-419.json`, `pt-br.json`, and `af.json` hold the localized category labels and the nine tanker type descriptions, specifications, and features.
- `build_tankers.py` generates the category index and nine detail pages for every locale, adds a category card to each localized homepage and product listing, synchronizes the localized tanker and semi-trailer links in the desktop and mobile product menus, and appends the localized URLs to both XML sitemaps. The shared menu sync is implemented in `tools/catalog-localization/sync_product_category_menus.py` and reads its labels from the localized category JSON files.
- User-supplied type-specific photos are stored in `assets/img/scor-products/tankers/` using stable slug-and-number filenames. The generator uses the first photo for that type's category card and detail hero, then shows the remaining supplied views in the detail-page gallery.
- Type-specific sets currently exist for asphalt/bitumen (4 photos), dry-bulk cement (5), chemical (5), crude oil (5), and food-grade (1). These source JPEGs are copied without recompression.
- `TANK-1.jpg` remains the generic image on the Tankers category cards and is the existing fallback for the four types with no matching uploaded photo (fuel, LPG, water, and vacuum/sewage). The unapproved concept images in `review/tanker-images/` are not used by the site generator.
- The standalone catalog sync embeds all 20 approved tanker type photos in every locale as catalog-only optimized WebP data URIs. The source JPEG files are preserved unchanged; the four types without specific uploaded photos use the existing `TANK-1.jpg` fallback.
- Do not replace tanker photos with concrete-pump photos or unrelated stock imagery.

From the repository root, regenerate the local files with:

```sh
python tools/catalog-localization/tankers/build_tankers.py
```

The generator only writes to this local workspace. It does not commit, push, upload, or publish anything.
