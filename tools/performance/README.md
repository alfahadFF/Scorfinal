# Site media performance

`optimize_site_media.py` creates sidecar WebP files for raster site images and adds native image-loading hints to static HTML. Originals stay in place; `.htaccess` negotiates the WebP sidecar only when the request advertises WebP, and otherwise serves the source file.

```sh
python tools/performance/optimize_site_media.py
python tools/performance/optimize_site_media.py --check
```

The image pass covers raster assets under `assets/img/`, the PDF fallback image, the jsTree sprites/loading image, and the press-kit preview icons. JPEG/PNG/WebP/GIF sources are capped at 1,400 px on the longest edge when a sidecar is generated. Lossy WebP encoding uses quality 78 only; if it is not smaller, the original is retained. Transparency is encoded losslessly where appropriate. Animated GIF frames, delays, and looping are carried into an animated WebP sidecar when that variant is smaller. Existing small WebP sources are not re-encoded, avoiding unnecessary generational loss.

Native SVG artwork and the root favicon/Android manifest PNGs remain in their required vector/platform formats. SVG receives gzip compression and long-lived caching from `.htaccess`; the review-only image folder is not treated as website media. The HTML pass sets lazy loading and asynchronous decoding, keeps logos/primary images eager, marks the primary image high priority, and fills in intrinsic dimensions when a local source is available.
