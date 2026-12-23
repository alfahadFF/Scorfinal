from pathlib import Path
import re, json, html, sys, collections

import catalog_page_extractor as catalog_pages
import sync_tanker_trailer_catalogs as catalog_sync

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / 'SCOR_Catalog_EN.html'
LANGS = ('fr', 'es-419', 'pt-br', 'af')
HTML_LANG = {'fr':'fr', 'es-419':'es-419', 'pt-br':'pt-BR', 'af':'af'}
SUFFIX = {'fr':'FR', 'es-419':'ES-419', 'pt-br':'PT-BR', 'af':'AF'}
DATA = Path(__file__).resolve().parent / 'data'
TABLES = [
    (DATA / 'catalog_word_rows.tsv', True),
    (DATA / 'catalog_phrase_rows.tsv', False),
    (DATA / 'catalog_label_rows.tsv', False),
    (DATA / 'catalog_value_rows.tsv', False),
    (DATA / 'catalog_attachment_rows.tsv', False),
    (DATA / 'catalog_long_rows.tsv', False),
    (DATA / 'catalog_quality_overrides.tsv', False),
]
EXACT = {l:{} for l in LANGS}
SUBS = {l:{} for l in LANGS}
WORDS = {l:{} for l in LANGS}

def norm(s):
    return re.sub(r'\s+', ' ', html.unescape(str(s)).replace('\xa0',' ')).strip().casefold()

def add(src, translations, word=False):
    k = norm(src)
    for lang, val in zip(LANGS, translations):
        if word:
            WORDS[lang][k] = val
        else:
            EXACT[lang][k] = val
            if len(re.findall(r'[A-Za-zÀ-ÿ]+', src)) >= 2:
                SUBS[lang][k] = (src, val)

for path, is_word in TABLES:
    rows = Path(path).read_text(encoding='utf-8').splitlines()
    for rowno, line in enumerate(rows, 1):
        if not line.strip() or line.lstrip().startswith('#'):
            continue
        parts = line.split('\t')
        if len(parts) != 5:
            raise ValueError(f'{path}:{rowno}: expected 5 columns, got {len(parts)}')
        en, *targets = parts
        if en.startswith('a '):
            continue
        add(en, targets, is_word)

# Captions use "photo" as one token inside a model name.
add('photo', ('photo','foto','foto','foto'), word=True)
# Terms that occur as captions or in otherwise compositional spec values.
EXTRA_WORDS = {
 'batch':('gâchée','tanda','lote','mengsel'),
 'heating':('chauffage','calefacción','aquecimento','verwarming'),
 'articulated':('articulé','articulado','articulado','geartikuleer'),
 'telescopic':('télescopique','telescópico','telescópico','teleskopiese'),
 'colour':('couleur','color','cor','kleur'),
 'colors':('couleurs','colores','cores','kleure'),
 'red':('rouge','rojo','vermelho','rooi'),
 'yellow':('jaune','amarillo','amarelo','geel'),
 'turbocharged':('suralimenté','turboalimentado','turboalimentado','turbo-aangejaag'),
 'turbo':('turbo','turbo','turbo','turbo'),
 'hours':('heures','horas','horas','uur'),
 'circuit':('circuit','circuito','circuito','stroombaan'),
 'manual':('manuel','manual','manual','handmatige'),
 'forward':('vers l’avant','hacia delante','para a frente','vorentoe'),
 'reverse':('marche arrière','marcha atrás','marcha à ré','trurat'),
 'four-wheel':('à quatre roues','de cuatro ruedas','de quatro rodas','vierwiel-'),
 'motor':('moteur','motor','motor','motor'),
 'fore':('avant','delantero','dianteiro','voor'),
 'rear':('arrière','trasero','traseiro','agter'),
 'screw':('vis','tornillo','parafuso','skroef'),
 'small':('petit','pequeño','pequeno','klein'),
 'open':('ouvert','abierto','aberto','oop'),
 'closed':('fermé','cerrado','fechado','geslote'),
 'included':('inclus','incluido','incluído','ingesluit'),
 'wooden':('en bois','de madera','de madeira','hout-'),
 'three-phase':('triphasé','trifásico','trifásico','driefase'),
 'single-speed':('à une vitesse','de una velocidad','de uma velocidade','enkelspoed'),
 'high-low':('haut-bas','alto-bajo','alta-baixa','hoog-laag'),
 's-valve':('valve en S','válvula S','válvula S','S-klep'),
 'open-circuit':('circuit ouvert','circuito abierto','circuito aberto','oop stroombaan'),
 'class':('classe','clase','classe','klas'),
 'twin-turbine':('double turbine','doble turbina','turbina dupla','dubbelturbine'),
}
for en, vals in EXTRA_WORDS.items():
    add(en, vals, word=True)

# Preserve brand/manufacturer spellings and product/model names embedded in spec values.
BRANDS = sorted(set([
    'China National Heavy Duty Truck','FAW Jiefang','BAIC Foton','Fuzhou Xinlianda','Shanghai Hongsheng',
    'SINOTRUK Mate','Jinzhongzun','Schneider/Delixi','Jiefang / Foton','Liberation/Auman',
    'Yuchai','YUCHAI','Xinchai','Chanchai','Laidong','Chaowei','Chilwee','Weichai','Yunnei','Kubota',
    'Yanmar','Koop','Hytek','HYTEK','Cummins','Schneider','Delixi','Parker','Rexroth','REXROTH','Eaton',
    'HAWE','Hydac','HYDAC','Stiebel','Siemens','PUSH','OMT','NEM','IFM','HBC','Auman','Foton','Chaoyang',
    'Isuzu','ISUZU','Xichai','Quanchai','Eaton','HC','YCF3075-T302','YC4DK65','YC4F75-T300',
]), key=len, reverse=True)
TOKEN_RE = re.compile(r"[A-Za-zÀ-ÿ][A-Za-zÀ-ÿ0-9]*(?:[-’'][A-Za-zÀ-ÿ0-9]+)*")

def cased(source, target):
    if source.isupper() and any(ch.isalpha() for ch in source):
        return target.upper()
    if source[:1].isupper() and target:
        return target[:1].upper() + target[1:]
    return target

# Compile the multi-word glossary once; index by each phrase's first token so lookups stay fast.
SUBS_BY_FIRST = {l:collections.defaultdict(list) for l in LANGS}
for lang in LANGS:
    for en, target in SUBS[lang].values():
        first = TOKEN_RE.findall(en.casefold())
        if not first:
            continue
        pattern = re.compile(r'(?<![A-Za-z0-9])' + re.escape(en) + r'(?![A-Za-z0-9])', re.I)
        SUBS_BY_FIRST[lang][first[0]].append((en, target, pattern))
    for first in SUBS_BY_FIRST[lang]:
        SUBS_BY_FIRST[lang][first].sort(key=lambda x:len(x[0]), reverse=True)

def translate_text(value, lang):
    if not isinstance(value, str) or not value:
        return value
    source = html.unescape(value).replace('\xa0',' ')
    source = re.sub(r'\s+', ' ', source).strip()
    key = norm(source)
    if key in EXACT[lang]:
        return cased(source, EXACT[lang][key])

    # The source catalog has two concrete-mixer versions. Translate the shared
    # specification label and localize the version suffix without changing its value.
    m = re.fullmatch(r'(.+?)\s+—\s*(7800|8050)\s*kg\s+version', source, re.I)
    if m:
        weight = int(m.group(2))
        if lang in ('fr','af'):
            localized_weight = f'{weight // 1000} {weight % 1000:03d}'
        else:
            localized_weight = f'{weight // 1000}.{weight % 1000:03d}'
        base = translate_text(m.group(1), lang)
        suffix = {
            'fr': f'version {localized_weight} kg',
            'es-419': f'versión de {localized_weight} kg',
            'pt-br': f'versão de {localized_weight} kg',
            'af': f'{localized_weight} kg-weergawe',
        }[lang]
        return f'{base} — {suffix}'

    m = re.fullmatch(r'Standard equipment\s+(\d+)', source, re.I)
    if m:
        label = {'fr':'Équipement standard','es-419':'Equipo estándar',
                 'pt-br':'Equipamento padrão','af':'Standaardtoerusting'}[lang]
        return f'{label} {m.group(1)}'

    # Accessible gallery captions retain the exact SCOR model identifier.
    m = re.fullmatch(r'(SCOR\s+[A-Z0-9-]+)\s+product\s+photo\s+(\d+)', source, re.I)
    if m:
        model, number = m.groups()
        return {
            'fr': f'Photo {number} du produit {model}',
            'es-419': f'Foto {number} del producto {model}',
            'pt-br': f'Foto {number} do produto {model}',
            'af': f'Produkfoto {number} van {model}',
        }[lang]

    # Keep the measurement and unit intact while translating the range cue.
    m = re.fullmatch(r'Up to\s+(.+)', source, re.I)
    if m:
        lead = {'fr':'Jusqu’à','es-419':'Hasta','pt-br':'Até','af':'Tot'}[lang]
        return f'{lead} {m.group(1)}'
    m = re.fullmatch(r'Over\s+(.+?)(?:\s*\(fine aggregate\))?', source, re.I)
    if m:
        amount = m.group(1)
        if 'fine aggregate' in source.casefold():
            fine = {'fr':'granulats fins','es-419':'agregado fino',
                    'pt-br':'agregado miúdo','af':'fyn aggregaat'}[lang]
            return {
                'fr':f'Plus de {amount} (granulats fins)',
                'es-419':f'Más de {amount} (agregado fino)',
                'pt-br':f'Mais de {amount} (agregado miúdo)',
                'af':f'Meer as {amount} (fyn aggregaat)',
            }[lang]
        lead = {'fr':'Plus de','es-419':'Más de','pt-br':'Mais de','af':'Meer as'}[lang]
        return f'{lead} {amount}'

    protected = []
    def hold(m):
        i=len(protected); protected.append(m.group(0)); return f'\ue000{i}\ue001'
    # Preserve measurement abbreviations as supplied; token-wise substitution of
    # the letters in units such as r/min can otherwise introduce stray punctuation.
    for unit in ('r/min','rpm','L/min','l/min','m/min','mm/min','m³/h','m3/h','N·m'):
        p = re.compile(r'(?<![A-Za-z0-9])' + re.escape(unit) + r'(?![A-Za-z0-9])', re.I)
        source = p.sub(hold, source)
    for brand in BRANDS:
        p = re.compile(r'(?<![A-Za-z0-9])' + re.escape(brand) + r'(?![A-Za-z0-9])', re.I)
        source = p.sub(hold, source)
    words_in_source = {w.casefold() for w in TOKEN_RE.findall(source)}
    candidates = {}
    for first in words_in_source:
        for en, target, pattern in SUBS_BY_FIRST[lang].get(first, ()):
            candidates[norm(en)] = (en,target,pattern)
    for en, target, pattern in sorted(candidates.values(), key=lambda x:len(x[0]), reverse=True):
        source = pattern.sub(lambda m,t=target:cased(m.group(0),t), source)
    def replace_word(m):
        token=m.group(0); out=WORDS[lang].get(token.casefold())
        return token if out is None else cased(token,out)
    source = TOKEN_RE.sub(replace_word, source)
    for i, original in enumerate(protected):
        source=source.replace(f'\ue000{i}\ue001',original)
    return source

def parse_const(text, name):
    m=re.search(r'const\s+'+re.escape(name)+r'\s*=\s*',text)
    if not m: raise ValueError('Missing JS constant '+name)
    obj,end=json.JSONDecoder().raw_decode(text,m.end())
    return obj,m.start(),m.end(),end

def set_const(text,name,value):
    _,_,start,end=parse_const(text,name)
    return text[:start]+json.dumps(value,ensure_ascii=False,separators=(',',':'))+text[end:]

def image_snapshot(catalog, additions, image_bank):
    catalog, additions = catalog_sync.expand_catalog_image_refs([catalog, additions], image_bank)
    images = [(it.get('hero'), list(it.get('gallery', []))) for c in catalog for it in c.get('items', [])]
    images += [(it.get('hero'), list(it.get('gallery', []))) for extra in additions.values() for it in extra.get('items', [])]
    return images

def translate_item(item,lang):
    display=item.get('display','')
    # Preserve bare model names, but translate model-prefixed descriptive titles
    # when an exact localized entry is present (for example, the six MS sprayers).
    if not display.startswith('SCOR ') or norm(display) in EXACT[lang]:
        item['display']=translate_text(display,lang)
    if 'sub' in item: item['sub']=translate_text(item['sub'],lang)
    if 'galleryKinds' in item: item['galleryKinds']=[translate_text(x,lang) for x in item['galleryKinds']]
    for group in item.get('groups',[]):
        group[0]=translate_text(group[0],lang)
        for pair in group[1]:
            if pair: pair[0]=translate_text(str(pair[0]),lang)
            if len(pair)>1: pair[1]=translate_text(str(pair[1]),lang)

def translate_catalog(lang,dry=False):
    source=SOURCE.read_text(encoding='utf-8')
    ui,*_=parse_const(source,'UI')
    catalog,*_=parse_const(source,'CATALOG')
    additions,*_=parse_const(source,'CATALOG_ADDITIONS')
    try:
        image_bank,*_=parse_const(source,'CATALOG_IMAGE_BANK')
    except ValueError:
        image_bank={}
    images_before=image_snapshot(catalog,additions,image_bank)
    for cat in catalog:
        cat['label']=translate_text(cat['label'],lang)
        cat['eyebrow']=translate_text(cat['eyebrow'],lang)
        for item in cat['items']: translate_item(item,lang)
    # Build the established skid-steer category from each locale's own product
    # pages so all technical labels/specifications stay correctly translated.
    skid_category=catalog_pages.build_skid_category(lang)
    skid_index=next((i for i,cat in enumerate(catalog) if cat.get('slug')=='skid-steer-loaders'),None)
    if skid_index is None: raise ValueError('Missing skid-steer category in the English source catalog')
    catalog[skid_index]=skid_category
    for ex in additions.values():
        if ex.get('label'): ex['label']=translate_text(ex['label'],lang)
        for item in ex.get('items',[]): translate_item(item,lang)
    # Keep catalogs lightweight and synchronize the tile image with the single
    # main photo shown in each localized product detail.
    for category in catalog:
        catalog_sync.keep_main_image_only(category.get('items', []))
    for ex in additions.values():
        catalog_sync.keep_main_image_only(ex.get('items', []))
    ui={k:translate_text(v,lang) for k,v in ui.items()}

    statics={
        '<html dir="ltr" lang="en">':f'<html dir="ltr" lang="{HTML_LANG[lang]}">',
        '<title>SCOR | Equipment Catalog</title>':f'<title>SCOR | {translate_text("Equipment Catalog",lang)}</title>',
        '>Products</button>':f'>{translate_text("Products",lang)}</button>',
        '>Back to catalog</button>':f'>{translate_text("Back to catalog",lang)}</button>',
        'title="Print the displayed catalog content">Print</button>':f'title="{translate_text("Print the displayed catalog content",lang)}">{translate_text("Print",lang)}</button>',
        '<span style="font-size:12px;color:#ccc">Equipment Catalog</span>':f'<span style="font-size:12px;color:#ccc">{translate_text("Equipment Catalog",lang)}</span>',
        '<h1>SCOR Equipment Catalog</h1>':f'<h1>{translate_text("SCOR Equipment Catalog",lang)}</h1>',
        'aria-label="Equipment categories"':f'aria-label="{translate_text("Equipment categories",lang)}"',
        'placeholder="Search by model name or specification..."':f'placeholder="{translate_text("Search by model name or specification...",lang)}"',
        '<b>SCOR Heavy Equipment & International Shipping</b>':f'<b>{translate_text("SCOR Heavy Equipment & International Shipping",lang)}</b>',
        '<span>STAY AHEAD</span>':f'<span>{translate_text("STAY AHEAD",lang)}</span>',
    }
    for old,new in statics.items():
        if old not in source: raise ValueError(f'Missing expected static string: {old[:70]}')
        source=source.replace(old,new)
    category_static={
        'wheel':'Wheel Excavators','pumps':'Trailer Concrete Pumps','truck-mounted-pumps':'Truck-Mounted Concrete Pumps',
        'mortar-spraying-machines':'Mortar Spraying Machines','mixers':'Self-Loading Mixers','wheel-loaders':'Wheel Loaders',
        'backhoe-loaders':'Backhoe Loaders','skid-steer-loaders':'Skid Steer Loaders',
        'crawler-excavators':'Crawler Excavators','electric-forklifts':'Electric Forklifts',
        'diesel-forklifts':'Diesel Forklifts','attachments':'Attachments',
    }
    for slug,label in category_static.items():
        old=f'data-category="{slug}" type="button">{label}</button>'
        new=f'data-category="{slug}" type="button">{translate_text(label,lang)}</button>'
        if old not in source: raise ValueError('Missing category button '+slug)
        source=source.replace(old,new)
    for emoji,en in [('📍 ','Head Office (Germany)'),('📍 ','Homs Office'),('📍 ','Daraa Office'),('📍 ','Hama Office'),('🌐 ','Website & Email')]:
        source=source.replace(f'>{emoji}{en}</h4>',f'>{emoji}{translate_text(en,lang)}</h4>')

    # Localize the JS snippet which inserts the translated trailer-pump category at runtime.
    marker='const CATALOG_ADDITIONS'; cut=source.index(marker); before,after=source[:cut],source[cut:]
    pattern=re.compile(r'\(\(\)=>\{const i=CATALOG\.findIndex\(c=>c\.slug==="pumps"\);.*?\}\)\(\);',re.S)
    m=pattern.search(before)
    if not m: raise ValueError('Could not locate trailer-pump insertion snippet')
    pump_label=translate_text('Trailer Concrete Pumps',lang)
    truck_label=translate_text('Truck-Mounted Concrete Pumps',lang)
    inserted={'slug':'truck-mounted-pumps','label':truck_label,'eyebrow':truck_label.upper(),'items':[]}
    snippet=('(()=>{const i=CATALOG.findIndex(c=>c.slug==="pumps");if(i<0)throw new Error("Missing trailer-pump category");'
       f'CATALOG[i].label={json.dumps(pump_label,ensure_ascii=False)};'
       f'CATALOG[i].eyebrow={json.dumps(pump_label.upper(),ensure_ascii=False)};'
       f'CATALOG.splice(i+1,0,{json.dumps(inserted,ensure_ascii=False,separators=(",",":"))});'+'})();')
    source=before[:m.start()]+snippet+before[m.end():]+after
    source=set_const(source,'UI',ui)
    source=set_const(source,'CATALOG',catalog)
    source=set_const(source,'CATALOG_ADDITIONS',additions)
    after_images=image_snapshot(catalog,additions,image_bank)
    if images_before != after_images: raise AssertionError('Image URI values changed')
    final_counts={c['slug']:len(c['items']) for c in catalog}
    final_counts['attachments']=len(next(c for c in catalog if c['slug']=='attachments')['items'])+len(additions.get('attachments',{}).get('items',[]))
    final_counts['truck-mounted-pumps']=len(additions['truck-mounted-pumps']['items'])
    if dry:
        print(lang,'would write',f'SCOR_Catalog_{SUFFIX[lang]}.html','bytes',len(source.encode('utf-8')))
        print(' UI:',ui)
        print(' categories:',len(catalog)+1,'items including additions:',sum(len(c['items']) for c in catalog)+sum(len(x.get('items',[])) for x in additions.values()),'counts:',final_counts)
        print(' labels:',[c['label'] for c in catalog]+[translate_text('Truck-Mounted Concrete Pumps',lang)])
        print(' sample warning:',translate_text('Specifications may change without notice. Please confirm the final equipment and specifications before ordering.',lang))
        print(' image URIs unchanged:',images_before==after_images)
        return
    target=ROOT/f'SCOR_Catalog_{SUFFIX[lang]}.html'
    target.write_text(source,encoding='utf-8')
    print(f'Wrote {target.name}: {target.stat().st_size:,} bytes')

def main():
    dry='--dry-run' in sys.argv
    sync=None
    image_map=None
    image_stats=None
    if not dry:
        import sync_tanker_trailer_catalogs as sync
        image_map,image_stats=sync.build_optimized_image_map(ROOT)
        # Ensure the English source contains the reviewed local JSON before the
        # four generated locales are translated from it.
        sync.sync_catalogs(ROOT,image_map=image_map,image_stats=image_stats)
    for language in LANGS:
        translate_catalog(language,dry=dry)
    if not dry:
        # Translation can alter these entries; restore each locale's reviewed
        # data, complete image galleries, and lazy-loading markup afterwards.
        sync.sync_catalogs(ROOT,image_map=image_map,image_stats=image_stats)


if __name__=='__main__':
    main()
