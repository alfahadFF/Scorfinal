"""Extract localized product-page specifications for the standalone catalogs.

Uses only the Python standard library. Skid-steer entries are built from each
locale's product pages; truck-pump spec groups can also be synced from a locale's
product pages. Product imagery is reused from the existing Arabic catalog's
embedded galleries so generated catalog files remain self-contained and use
the same source images in every locale.
"""
from html.parser import HTMLParser
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]

# Keep the same model names and ordering used by the existing Arabic catalog.
MODELS = (
    ("sy150", "SCOR SY150"),
    ("sy110", "SCOR SY110"),
    ("sy145", "SCOR SY 145"),
    ("sy18", "SCOR SY 18"),
    ("sy40", "SCOR SY 40"),
    ("sy50", "SCOR SY 50"),
    ("sy65-crawler", "SCOR SY 65 Crawler"),
    ("sy65-wheel", "SCOR SY 65 Wheel"),
)
TRUCK_PUMP_MODELS = (
    ("de17pm", "SCOR DE17PM"),
    ("de20pm", "SCOR DE20PM"),
    ("de25pm", "SCOR DE25PM"),
    ("de30pm", "SCOR DE30PM"),
    ("de36-5pm", "SCOR DE36-5PM"),
    ("de38pm", "SCOR DE38PM"),
    ("de48pm", "SCOR DE48PM"),
    ("de52pm", "SCOR DE52PM"),
    ("de56pm", "SCOR DE56PM"),
    ("de58pm", "SCOR DE58PM"),
    ("de62pm", "SCOR DE62PM"),
    ("de70pm", "SCOR DE70PM"),
    ("de80pm", "SCOR DE80PM"),
)
CATEGORY_LABELS = {
    "en": "Skid Steer Loaders",
    "ar": "لوادر انزلاقية",
    "de": "Kompaktlader",
    "tr": "Mini Yükleyiciler",
    "fr": "Chargeuses compactes",
    "es-419": "Cargadoras compactas",
    "pt-br": "Minicarregadeiras",
    "af": "Skuinstuurlaaiers",
}

# A few older DE/TR skid-steer pages still carry English labels and phrases.
# Localize those strings for the catalog while leaving model/brand names,
# standardized units, and values already translated on the pages untouched.
TEXT_OVERRIDES = {
    "de": {
        "ENGINE": "Motor",
        "PERFORMANCE": "Leistung",
        "DIMENSIONS": "Abmessungen",
        "NOTES": "Hinweise",
        "Aspiration": "Ansaugung",
        "Attachments (as shown)": "Anbaugeräte (wie abgebildet)",
        "Comfortable height-adjustable operator seat": "Komfortabler, höhenverstellbarer Fahrersitz",
        "Economical high-efficiency fuel tank": "Wirtschaftlicher, hocheffizienter Kraftstofftank",
        "Fuel tank, 47 L": "Kraftstofftank, 47 L",
        "Fuel tank, 50 L": "Kraftstofftank, 50 L",
        "Fuel tank, 70 L": "Kraftstofftank, 70 L",
        "Fuel tank, 75 L": "Kraftstofftank, 75 L",
        "Fuel tank, 90 L": "Kraftstofftank, 90 L",
        "High-efficiency side cooling system": "Hocheffizientes seitliches Kühlsystem",
        "Maximum Load Capacity": "Maximale Tragfähigkeit",
        "Number of Cylinders": "Zylinderzahl",
        "Operator protection canopy": "Fahrerschutzdach",
        "Precision front hydraulic control levers": "Präzise vordere Hydrauliksteuerhebel",
        "Protected front hydraulic couplers": "Geschützte vordere Hydraulikkupplungen",
        "Standard front loading bucket": "Standard-Frontladeschaufel",
        "Wide NHS 18x8.50-8 tires": "Breite NHS 18x8.50-8-Reifen",
        "Work Cycle Time": "Arbeitszykluszeit",
        "Compact high-efficiency hydraulic system": "Kompaktes, hocheffizientes Hydrauliksystem",
        "Diesel, 2-cylinder, naturally aspirated": "Diesel, 2-Zylinder, Saugmotor",
        "Diesel, Viertakt, 4 Zylinder": "Diesel, 4-Takt, 4 Zylinder",
        "Flexible 360° swing": "Flexibler 360°-Schwenkbereich",
        "Front bucket, rear ripper": "Frontschaufel, Heckaufreißer",
        "Hydraulic three-wheel drive": "Hydraulischer Dreiradantrieb",
        "Naturally aspirated": "Saugmotor",
        "Up to 120 L/min": "Bis zu 120 L/min",
        "Up to 130 L/min": "Bis zu 130 L/min",
        "Up to 45 L/min": "Bis zu 45 L/min",
    },
    "tr": {
        "ENGINE": "MOTOR",
        "PERFORMANCE": "PERFORMANS",
        "DIMENSIONS": "BOYUTLAR",
        "NOTES": "NOTLAR",
        "Aspiration": "Emiş tipi",
        "Attachments (as shown)": "Görseldeki ataşmanlar",
        "Comfortable height-adjustable operator seat": "Konforlu, yüksekliği ayarlanabilir operatör koltuğu",
        "Economical high-efficiency fuel tank": "Ekonomik, yüksek verimli yakıt deposu",
        "Fuel tank, 47 L": "Yakıt deposu, 47 L",
        "Fuel tank, 50 L": "Yakıt deposu, 50 L",
        "Fuel tank, 70 L": "Yakıt deposu, 70 L",
        "Fuel tank, 75 L": "Yakıt deposu, 75 L",
        "Fuel tank, 90 L": "Yakıt deposu, 90 L",
        "High-efficiency side cooling system": "Yüksek verimli yan soğutma sistemi",
        "Maximum Load Capacity": "Maksimum yük kapasitesi",
        "Number of Cylinders": "Silindir sayısı",
        "Operator protection canopy": "Operatör koruma tentesi",
        "Precision front hydraulic control levers": "Hassas ön hidrolik kumanda kolları",
        "Protected front hydraulic couplers": "Korumalı ön hidrolik bağlantılar",
        "Standard front loading bucket": "Standart ön yükleme kovası",
        "Wide NHS 18x8.50-8 tires": "Geniş NHS 18x8.50-8 lastikler",
        "Work Cycle Time": "Çalışma çevrimi süresi",
        "Compact high-efficiency hydraulic system": "Kompakt, yüksek verimli hidrolik sistem",
        "Diesel, 2-cylinder, naturally aspirated": "Dizel, 2 silindirli, doğal emişli",
        "Flexible 360° swing": "Esnek 360° dönüş",
        "Front bucket, rear ripper": "Ön kova, arka riper",
        "Hydraulic three-wheel drive": "Hidrolik üç tekerlekten çekiş",
        "Naturally aspirated": "Doğal emişli",
        "Up to 120 L/min": "Dakikada 120 L'ye kadar",
        "Up to 130 L/min": "Dakikada 130 L'ye kadar",
        "Up to 45 L/min": "Dakikada 45 L'ye kadar",
    },
    "fr": {
        "Skid steer": "chargeuse compacte",
    },
    "af": {
        "Skid steer": "skuinstuurlaaier",
    },
}


def _norm_model(value):
    value = re.sub(r"^SCOR\s+", "", str(value), flags=re.I)
    return re.sub(r"[^a-z0-9]", "", value.casefold())


def _expand_catalog_image_refs(value, image_bank):
    if isinstance(value, str) and value.startswith("@img:"):
        key = value[5:]
        if key not in image_bank:
            raise ValueError(f"Catalog image reference {value!r} has no bank entry")
        return image_bank[key]
    if isinstance(value, list):
        return [_expand_catalog_image_refs(item, image_bank) for item in value]
    if isinstance(value, dict):
        return {key: _expand_catalog_image_refs(item, image_bank) for key, item in value.items()}
    return value


def _read_constant(path, name):
    text = Path(path).read_text(encoding="utf-8")
    match = re.search(r"const\s+" + re.escape(name) + r"\s*=\s*", text)
    if not match:
        raise ValueError(f"{path}: missing {name}")
    value, _ = json.JSONDecoder().raw_decode(text, match.end())
    if name in {"CATALOG", "CATALOG_ADDITIONS"}:
        bank_match = re.search(r"const\s+CATALOG_IMAGE_BANK\s*=\s*", text)
        image_bank = json.JSONDecoder().raw_decode(text, bank_match.end())[0] if bank_match else {}
        value = _expand_catalog_image_refs(value, image_bank)
    return value


def _gallery_templates():
    catalog = _read_constant(ROOT / "SCOR_Catalog_AR.html", "CATALOG")
    category = next((c for c in catalog if c.get("slug") == "skid-steer-loaders"), None)
    if category is None:
        raise ValueError("Arabic catalog has no existing skid-steer category to reuse imagery from")
    galleries = {
        _norm_model(item.get("display", "")): list(item.get("gallery", []))
        for item in category.get("items", [])
    }
    for slug, display in MODELS:
        gallery = galleries.get(_norm_model(display), [])
        if not gallery or not all(str(img).startswith("data:image/") for img in gallery):
            raise ValueError(f"Missing embedded image gallery for {display} in the Arabic catalog")
    return galleries


class _SpecPageParser(HTMLParser):
    """Extract group titles and key/value rows from .specGroup markup."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.groups = []
        self.group = None
        self.group_div_depth = 0
        self.row = None
        self.capture = None
        self.capture_div_depth = 0
        self.capture_parts = []

    def handle_starttag(self, tag, attrs):
        classes = set(dict(attrs).get("class", "").split())
        if tag == "div":
            if self.group is None and "specGroup" in classes:
                self.group = {"title": "", "rows": []}
                self.group_div_depth = 1
                return
            if self.group is not None:
                self.group_div_depth += 1

        if self.group is None:
            return
        if tag == "li" and "spec" in classes:
            self.row = {"is_title": False, "key": "", "value": ""}
        if self.row is not None and tag == "div" and "key" in classes:
            self.capture = "title" if "category" in classes else "key"
            self.row["is_title"] = "category" in classes
            self.capture_div_depth = 1
            self.capture_parts = []
        elif self.row is not None and tag == "div" and "value" in classes:
            self.capture = "value"
            self.capture_div_depth = 1
            self.capture_parts = []
        elif self.capture is not None and tag == "div":
            self.capture_div_depth += 1

    def handle_data(self, data):
        if self.capture is not None:
            self.capture_parts.append(data)

    def handle_endtag(self, tag):
        if tag == "div":
            if self.capture is not None:
                self.capture_div_depth -= 1
                if self.capture_div_depth == 0:
                    value = " ".join("".join(self.capture_parts).split())
                    if self.row is not None:
                        self.row[self.capture] = value
                    self.capture = None
                    self.capture_parts = []
            if self.group is not None:
                self.group_div_depth -= 1
                if self.group_div_depth == 0:
                    if self.group["title"] or self.group["rows"]:
                        self.groups.append(self.group)
                    self.group = None

        if tag == "li" and self.row is not None:
            if self.row["is_title"]:
                self.group["title"] = self.row.get("title", "")
            elif self.row["key"]:
                self.group["rows"].append([self.row["key"], self.row.get("value", "")])
            self.row = None


def build_truck_pump_spec_groups(language):
    """Return truck-pump spec groups keyed by model, read from localized pages."""
    if language not in CATEGORY_LABELS:
        raise ValueError(f"Unsupported catalog language: {language}")
    groups_by_model = {}
    for page_slug, display in TRUCK_PUMP_MODELS:
        path = ROOT / language / "products" / "truck-mounted-concrete-pumps" / f"{page_slug}.html"
        parser = _SpecPageParser()
        parser.feed(path.read_text(encoding="utf-8"))
        groups = [
            [group["title"], [list(row) for row in group["rows"]]]
            for group in parser.groups
        ]
        if not groups or not any(rows for _, rows in groups):
            raise ValueError(f"No specification groups were parsed from {path}")
        groups_by_model[display] = groups
    return groups_by_model


def build_skid_category(language, galleries=None):
    """Return a localized 8-model category built from that locale's product pages."""
    if language not in CATEGORY_LABELS:
        raise ValueError(f"Unsupported catalog language: {language}")
    galleries = galleries or _gallery_templates()
    overrides = TEXT_OVERRIDES.get(language, {})
    items = []
    for page_slug, display in MODELS:
        path = ROOT / language / "products" / "skid-steer-loaders" / f"{page_slug}.html"
        parser = _SpecPageParser()
        parser.feed(path.read_text(encoding="utf-8"))
        groups = parser.groups
        if not groups or not any(group["rows"] for group in groups):
            raise ValueError(f"No specification groups were parsed from {path}")
        catalog_groups = []
        for group in groups:
            title = overrides.get(group["title"], group["title"])
            rows = []
            for row in group["rows"]:
                rows.append([
                    overrides.get(row[0], row[0]),
                    overrides.get(row[1], row[1]),
                ])
            catalog_groups.append([title, rows])
        gallery = galleries.get(_norm_model(display))
        if not gallery:
            raise ValueError(f"Missing gallery template for {display}")
        items.append({
            "display": display,
            "hero": None,
            "gallery": list(gallery),
            "groups": catalog_groups,
        })
    label = CATEGORY_LABELS[language]
    return {
        "slug": "skid-steer-loaders",
        "label": label,
        "eyebrow": label.upper(),
        "items": items,
    }
