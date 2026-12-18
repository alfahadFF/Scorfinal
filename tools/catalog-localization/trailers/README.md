# Semi-trailer category localization

This directory contains the approved localized content and local page generator for the SCOR semi-trailer category.

- `en.json`, `ar.json`, `de.json`, `tr.json`, `fr.json`, `es-419.json`, `pt-br.json`, and `af.json` hold the same seven approved types, use descriptions, specifications, features, common customization options, axle-weight note, and quote CTA in the site's eight languages.
- The seven types are flatbed, lowbed/lowboy, tipper/dump, skeletal container chassis, fence-side/high-side, box/refrigerated, and car carrier. Do not add other types or model names without supplied information.
- `build_trailers.py` generates the localized category pages, updates the homepage and product-list category cards, and refreshes both XML sitemaps.
- `/assets/img/scor-products/trailers/T1.jpg` is the user's temporary shared image for all seven types. It must not be reused for tankers; `TANK-1.jpg` remains tanker-only.
- This is a general semi-trailer category, separate from trailer concrete pumps.

From the repository root, regenerate the local files with:

```sh
python tools/catalog-localization/trailers/build_trailers.py
```

The generator only changes this local workspace. It does not commit, push, contact Supabase, or publish anything.
