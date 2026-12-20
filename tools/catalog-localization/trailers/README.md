# Semi-trailer category localization

This directory contains the approved localized content and local page generator for the SCOR semi-trailer category.

- `en.json`, `ar.json`, `de.json`, `tr.json`, `fr.json`, `es-419.json`, `pt-br.json`, and `af.json` hold the same seven approved types, use descriptions, specifications, features, common customization options, axle-weight note, and quote CTA in the site's eight languages.
- The seven types are flatbed, lowbed/lowboy, tipper/dump, skeletal container chassis, fence-side/high-side, box/refrigerated, and car carrier. Do not add other types or model names without supplied information.
- `build_trailers.py` generates the localized category pages, updates the homepage and product-list category cards, synchronizes the localized tanker and semi-trailer links in the desktop and mobile product menus, and refreshes both XML sitemaps. The shared menu sync is implemented in `tools/catalog-localization/sync_product_category_menus.py` and reads its labels from the localized category JSON files.
- User-supplied type photos are stored in `assets/img/scor-products/trailers/` with stable slug-and-number filenames. Each supplied set uses its first photo as the card hero and the remaining views as small thumbnails in that type's card; the JPEGs are copied without recompression.
- Type-specific sets now cover all seven types: flatbed (3), lowbed (3), tipper/dump (3), skeletal container chassis (3), fence-side/high-side (2), box/refrigerated (3), and car carrier (2).
- `/assets/img/scor-products/trailers/T1.jpg` remains only the general trailer-category image on homepage/product-list cards. All seven type cards use their mapped photos. It must not be reused for tankers; `TANK-1.jpg` remains tanker-only.
- The standalone catalog sync embeds all 19 approved semi-trailer type photos in every locale as catalog-only optimized WebP data URIs, while preserving the source JPEGs unchanged.
- This is a general semi-trailer category, separate from trailer concrete pumps.

From the repository root, regenerate the local files with:

```sh
python tools/catalog-localization/trailers/build_trailers.py
```

The generator only changes this local workspace. It does not commit, push, contact Supabase, or publish anything.
