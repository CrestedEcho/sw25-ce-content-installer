#!/usr/bin/env python3
"""Build optional, GM-controlled SW2.0 -> 2.5 conversions in the isolated testing package.
No raw book extracts, no world migration and no edits to canonical packs.
"""
from pathlib import Path
from collections import Counter
import csv, hashlib, html, json, re, sys, unicodedata, xml.etree.ElementTree as ET

HERE=Path(__file__).resolve().parent
PACK='sw-legacy-equipment'
LABEL='2.0 Legacy Equipment — 2.5 Conversions'
# Reuse the existing original loot artwork primitives and palette; new semantic
# item composition per name/category, not a generic token or text thumbnail.
sys.path.insert(0,str(HERE.parent/'loot-art'))
from generate import svg, classifier, L

def norm(s):
    return re.sub(r'[^a-z0-9]','',unicodedata.normalize('NFKD',s.lower()).replace('+','plus'))
def slug(s):
    return re.sub(r'[^a-z0-9-]+','-',unicodedata.normalize('NFKD',s.lower()).replace('+','-plus')).strip('-') or 'legacy'
def ident(key):
    return hashlib.sha256(('sw20-legacy-gear:'+key).encode()).hexdigest()[:16]
def write(p,obj):
    p.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def read(p):
    return json.loads(p.read_text(encoding='utf-8'))
def e(v):
    return html.escape(str(v))
def source_text(r):
    return f"Sword World 2.0 — {r['book']}, extracted PDF page {r['page']}"
def section(r):
    if r['kind']=='reference':return 'Reference only — review before play'
    if r['restricted']:return 'Restricted / not for sale — GM only'
    if r['campaign']:return 'Campaign-specific — GM approval'
    if r['kind']=='weapon':return 'Weapons'
    if r['kind']=='armor':return 'Armor & Shields'
    if r['kind']=='accessory':return 'Accessories'
    if r['kind']=='consumable':return 'Consumables & Ammunition'
    return 'Tools, Implements & Other Gear'
SECTIONS=['Weapons','Armor & Shields','Accessories','Consumables & Ammunition','Tools, Implements & Other Gear','Campaign-specific — GM approval','Restricted / not for sale — GM only','Reference only — review before play']
WM={'sword':'sword','spear':'spear','axe':'axe','mace':'hammer','staff':'staff','flail':'chain','warhammer':'hammer','grapple':'fist','throw':'dagger','bow':'bow','crossbow':'bow','gun':'gun','tangling':'net'}
DMG={'sword':'blade','spear':'blade','axe':'blade','mace':'blow','staff':'blow','flail':'blow','warhammer':'both','grapple':'blow','throw':'blade','bow':'blade','crossbow':'blade'}
SLOTMOTIF={'head':'helm','face':'mask','ear':'earring','neck':'jewellery','back':'cloak','rhand':'glove','lhand':'glove','waist':'cloth','leg':'boot','other':'jewellery','':'jewellery'}
# Semantic exceptions: opaque proper names whose physical form can be identified
# from source or whose category needs a readable icon at thumbnail size.
EXACT={
 'artemarans':'spear','dawnbringer':'chain','gnosis':'staff','lunaticmoon':'dagger','navagraha':'dagger',
 'nineheadserpent':'whip','silverrose':'whip','mana bracer':'glove','smartlegs':'boot','lesierra':'bow',
 'terbutje':'dagger','zantetsuken':'sword','magus':'book','manaspirator':'dagger','kaburaya':'arrow',
 'kusarifundo':'chain','kusarigama':'scythe','urum i':'whip','goldenmattock':'hammer','clearchakram':'ring',
 'manadolin':'harp','manadora':'harp','manodolin':'harp','fistarossum':'harp','talismanoflife':'medal',
 'mirroroftruth':'mirror','equilibrium':'balance','liecomposer':'book','bloodpact':'scroll','igniswedge':'gem',
 'retaliator':'sword','ravager':'staff','bravegentle':'sword','white lily':'glove','crimsonrose':'glove',
 'verdot':'sword','verhaze':'sword','lazarzadia':'robe','amplandia':'sword','windmace':'hammer',
 'raginghydra':'sword','illumination':'sword','darkline':'whip','ghastsmagicstone':'crystal',
 'skunkbomb':'bomb','steedguard':'armor','celestialsphere':'orb','medical spheresmall':'orb',
 'magicfearinggrimoire':'book','grimoireofspeculation':'book','regeneration':'potion',
 'apparatus':'components','versatiles':'camera','tertiusmanus':'arm','catcher':'glove',
 'sadd onblowgun':'gun','zaindrideflap':'boot','zaindridesharpflap':'boot',
 'gale wings':'wing','lonelywings':'wing','stronghold':'shield',
}
RULES=[
 (r'\b(bowgun|crossbow)\b|neck crossbow','equipment','bow'),
 (r'\b(grimoire|book|guidebook|notebook|recipes|guide|tome|manual|apocrypha)\b','magic','book'),
 (r'\b(coin|money)\b','treasure','coin'),(r'\b(compass|map)\b','equipment','map'),
 (r'\b(camera|recorder|recording|holo)\b','magitech','camera'),(r'\b(sphere|magisphere)\b','magitech','orb'),
 (r'\b(pill|powder|ash|ashes|dye|chalk|gel|treatment)\b','misc','powder'),
 (r'\b(cheese|bread|bun|ration|food|meat)\b','provisions','bread'),(r'\b(wine|sake|mead|cider|beer|stout|kumis|alcohol|perfume|potion|antidote|juice|lotion|oil)\b','liquid','potion'),
 (r'\b(bell|flute|music|instrument|lute|horn|whistle)\b','equipment','harp'),
 (r'\b(collar|choker|amulet|necklace|talisman|brooch|medallion)\b','treasure','jewellery'),
 (r'\b(reins|chain|shackles)\b','equipment','chain'),(r'\b(boots|shoes|heels|feet|horseshoes)\b','equipment','boot'),
 (r'\b(gun|rifle|cannon|barrel|bowgun)\b','magitech','gun'),
 (r'\b(mace|hammer|maul|mattock)\b','equipment','hammer'),
 (r'\b(arrow|quarrel|dart|bullet|cartridge)\b','equipment','arrow'),
 (r'\b(sword|blade|knife|dagger|cutlass|rapier)\b','equipment','sword'),
 (r'\b(lance|spear|harpoon)\b','equipment','spear'),
 (r'\b(armor|shield|guard)\b','equipment','armor'),(r'\b(cape|mantle|cloak|coat|surcoat|dress|robe)\b','equipment','cloak'),
 (r'\b(scroll|decree|paper|ticket|tag|document|insignia|mark)\b','magic','scroll'),
 (r'\b(stone|crystal|gem|pearl)\b','gem','crystal'),(r'\b(boat|canoe|ship)\b','magitech','ship'),
 (r'\b(flower|rose|lotus|herb|root|grass|vine)\b','botanical','flower'),
 (r'\b(helmet|headguard|hat|hood|wig)\b','equipment','helm'),
 (r'\b(glove|gauntlet|grip)\b','equipment','glove'),(r'\b(mirror|glass|loupe)\b','equipment','mirror'),
 (r'\b(key|lock)\b','magic','key'),(r'\b(doll|statue)\b','magic','doll'),
 (r'\b(anchor|ram|trap|launcher|kit|tool|apparatus|device|engine|discharger)\b','magitech','components'),
]
def icon_direction(r):
    c=classifier(r['name'])
    n=r['name'].lower()
    if r['kind']=='weapon':
        c['group']='equipment';c['motif']=WM[r['stats']['category']]
    elif r['kind']=='armor':
        c['group']='equipment';c['motif']='shield' if r['stats']['category']=='shield' else 'robe' if r['stats']['category']=='nonmetalarmor' else 'armor'
    elif r['kind']=='accessory':
        if c['method']=='review' or c['group'] in ('material','trophy','gem'):
            c['group']='treasure';c['motif']=SLOTMOTIF[r['slot']]
    elif r['kind']=='consumable':
        if c['method']=='review':
            c['group']='liquid' if r.get('consumableType')=='potion' else 'botanical' if r.get('consumableType')=='herb' else 'equipment'
            c['motif']='potion' if r.get('consumableType')=='potion' else 'leaf' if r.get('consumableType')=='herb' else 'vial'
    for pattern,group,motif in RULES:
        if re.search(pattern,n,re.I):
            # Preserve exact equipment silhouettes for actual native gear.
            if r['kind'] not in ('weapon','armor') or motif in ('bow','sword','hammer','spear','glove','cloak'):
                c['group']='material' if group=='misc' else group;c['motif']=motif
            break
    if (motif:=EXACT.get(norm(r['name'])) or EXACT.get(n)) and motif in L:
        c['motif']=motif
        if r['kind'] in ('weapon','armor') or motif in ('glove','boot','sword','hammer','staff','shield','robe','bow','dagger','chain','spear','whip'):c['group']='equipment'
    if c['method']=='review' and c['motif']=='ore':
        # Unclear name: physical form is not guessed; render an open reference
        # folio rather than misrepresenting it as a gemstone or weapon.
        c['group']='magic';c['motif']='book';c['tags']=['question'] if r['kind']=='reference' else ['rune']
    # Rank and restricted campaign accent are visible without using text.
    c['base']=r['name'];c['card']=r.get('stats',{}).get('rank','')
    if r['restricted']:c['tags']=['lock']+[t for t in c['tags'] if t!='lock'][:1]
    elif r['campaign']:c['tags']=['flag']+[t for t in c['tags'] if t!='flag'][:1]
    c['method']='legacy-semantic'
    assert c['motif'] in L,c
    return c

def make_document(r,module,system,folder,img,sort):
    key=ident(str(r['lead'])+':'+norm(r['name']))
    typ=r['kind'] if r['kind']!='reference' else 'item'
    source=source_text(r)
    stats=r.get('stats')
    manual='Special effects, durations, restrictions, resource spending and old-edition actions are manual. Do not apply bonuses twice.'
    if r['kind']=='reference':
        manual='Not an equippable/rollable conversion yet. The original item is identified, but complete or compatible native stats are unavailable. Review the cited source with the GM; do not invent a roll from this record.'
    elif stats:manual='Native base combat stats carry over from the identified old table; normal 2.5 class/equipment rules and community power-table lookup apply. Special rules remain manual. Check any magic-weapon treatment or alternate stance before use.'
    elif r['kind']=='accessory':manual='Only the standard equip slot is native. No automatic modifier is applied; GM adjudicates the described effect.'
    elif r['kind']=='consumable':manual='Native quantity/uses allow inventory tracking only. Post/use description and resolve effects by hand; no automatic healing/damage is configured.'
    restricted='Not available for ordinary purchase or sale.' if r['restricted'] else 'Optional GM-approved legacy gear, not universally available in 2.5 markets.'
    if r['campaign']:restricted+=' Original campaign-specific supply and story restrictions remain.'
    desc=f'<p><strong>OPTIONAL HOMEBREW CONVERSION • SW 2.0 → 2.5</strong></p><p><strong>Legacy role:</strong> {e(r["effect"])}</p><p><strong>Historical price:</strong> {e(r["sourcePrice"] or "Unspecified")}<br><strong>Availability:</strong> {e(restricted)}<br><strong>Classification:</strong> {e(r["category"])}</p>'
    if stats:
        desc+='<p><strong>Converted native base:</strong> '+f'Rank {e(stats["rank"])}, minimum STR {stats["strength"]}; '
        if typ=='weapon':desc+=f'{e(stats["stance"])}; Accuracy {stats["accuracy"]:+d}, Power {stats["power"]}, Critical {stats["critical"]}, extra damage {stats["damage"]:+d}'
        else:desc+=f'Evasion {stats["evasion"]:+d}, Defense {stats["defense"]}'
        if stats.get('range'):desc+=f'; range {stats["range"]}m'
        desc+='.</p>'
    desc+=f'<p><strong>GM adjudication:</strong> {e(manual)}</p><p><small>Original source: {e(source)}'
    if stats:desc+=f'; equipment table extracted PDF page {stats["page"]}'
    desc+='.</small></p>'
    sysd={'description':desc,'overview':r['effect'],'quantity':1,'price':r['price'] if r['price'] is not None else '',
          'type':'','clickitem':'all','rules':[],'equip':False,'dedicated':False,'isMagicitem':False,
          'info':{'category':r['category'],'popularity':'','shape':'','create':'Legacy 2.0 (optional)'},
          'usepower':False,'usedice':False,'formula':'2d6','powertable':[]}
    if typ=='weapon':
        usage=stats['stance'];cat=stats['category']
        if cat in ('sword','spear') and usage=='1HT':usage='1H' # verified melee base, separate throw mode manual
        if cat=='grapple' and r['lead'] in (12,14,527,601,603,606,607):usage='1HN'
        if cat=='crossbow' and usage=='1H':usage='1H'
        damage=DMG[cat]
        if r['lead'] in (458,601,606):damage='blade'
        if r['lead'] in (602,603):damage='both'
        sysd.update(type=damage,category=cat,rank=stats['rank'],reqstr=stats['strength'],usage=usage,hit=stats['accuracy'],power=stats['power'],cvalue=stats['critical'],dmod=stats['damage'],range=f'1({stats["range"]}m)' if stats.get('range') and stats['range']<=10 else f'2({stats["range"]}m)' if stats.get('range') else '',usepower=True)
        # No copied old power row. Current CE lookup supplies 2.5 community row.
    elif typ=='armor':
        sysd.update(category=stats['category'],rank=stats['rank'],reqstr=stats['strength'],usage='1H' if stats['category']=='shield' else '',dodge=stats['evasion'],pp=stats['defense'],mpp=0)
    elif typ=='accessory':
        sysd.update(accpart=r['slot'],deffect='')
    elif typ=='consumable':
        sysd.update(type=r.get('consumableType',''),limitedUses=True,uses={'value':r.get('uses',1),'max':r.get('uses',1)},isMako=False,makoPoints={'value':0,'max':0},makoDaily=False)
    flags={system:{'slug':slug(r['name'])+'-legacy20','key':key,'bundle':'femme-legacy20-conversions',
        'legacyConversion':{'sourceEdition':'2.0','targetEdition':'2.5','homebrew':True,'nativeBase':bool(stats),
            'referenceOnly':r['kind']=='reference','restricted':r['restricted'],'campaignSpecific':r['campaign'],
            'shopEligible':False if r['restricted'] or r['campaign'] or r['price'] is None else True,
            'sourcePrice':r['sourcePrice'],'lead':r['lead'],'manualEffects':True},
        'data':{'name':r['name'],'type':typ,'source':source,'sourcePrice':r['sourcePrice'],'category':r['category'],'summary':r['effect'],
                'edition':'2.0','optionalConversion':'2.5 homebrew','nativeStats':stats,'additionalSources':r.get('additionalSources',[])}}}
    return {'_id':key,'name':r['name'],'type':typ,'img':img,'system':sysd,'effects':[],'flags':flags,'folder':folder,'sort':sort,
            'ownership':{'default':0},'_stats':{'coreVersion':'14.360','systemId':system},'_key':f'!items!{key}'}

def validate_catalog(records,ledger,canonical):
    assert len(ledger)==772 and {int(r['lead']) for r in ledger}==set(range(1,773))
    leads={r['lead'] for r in records}
    for r in ledger:
        d=r['disposition'];i=int(r['lead'])
        assert d in ('converted','reference','duplicate','excluded','unresolved')
        if d in ('converted','reference'):assert i in leads
        if d in ('excluded','unresolved'):assert i not in leads
        if d=='duplicate':assert int(r['target']) in leads
    seen=set()
    for r in records:
        k=norm(r['name'])
        assert k and k not in seen,(r['name'],k)
        assert k not in canonical,(r['name'],canonical.get(k))
        seen.add(k)
        assert r['name'] and r['book'] and r['page']>0 and r['effect'] and r['sourcePrice']
        assert r['kind'] in ('weapon','armor','accessory','item','consumable','reference')
        assert r['price'] is None or isinstance(r['price'],int) and r['price']>=0
        assert not r['restricted'] or r['price'] is None
        if r['kind'] in ('weapon','armor'):
            st=r['stats'];assert st['rank'] in ('B','A','S','SS') and 0<=st['strength']<=100 and st['page']>0
            if r['kind']=='weapon':assert st['category'] in DMG and 0<=st['power']<=100 and 8<=st['critical']<=12
            else:assert st['category'] in ('shield','nonmetalarmor','metalarmor') and st['defense']>=0
        else:assert not r.get('stats'),r
    return Counter(r['kind'] for r in records)

def generate(root):
    root=root.resolve(); manifest=read(root/'module.json')
    module=manifest['id'];system=manifest['relationships']['systems'][0]['id']
    assert root.name==module and ((module.endswith('-test') and system.endswith('-test')) or (module=='sw25-compendium' and system=='sw25-ce' and (root/'.ce-stable-build').is_file())), 'Release stage only'
    original_manifest=json.dumps(manifest,sort_keys=True)
    canonical={}
    for pack in ('sw-items','sw-resources','sw-monster-loot'):
        for f in (root/'_source'/pack).glob('*.json'):
            x=read(f)
            if x.get('type') in ('weapon','armor','accessory','item','consumable'):
                name=re.sub(r',\s*\d[\d,]*G\b.*$','',x['name'],flags=re.I)
                canonical[norm(name)]=name
    records=read(HERE/'catalog.json')
    ledger=list(csv.DictReader(open(HERE/'review-ledger.csv',encoding='utf-8')))
    counts=validate_catalog(records,ledger,canonical)
    packdir=root/'_source'/PACK; art=root/'assets/legacy-equipment'
    packdir.mkdir(parents=True,exist_ok=True); art.mkdir(parents=True,exist_ok=True)
    ids={}
    for i,name in enumerate(SECTIONS):
        id_=ident('folder:'+name);ids[name]=id_
        write(packdir/f'_folder-{id_}.json',{'_id':id_,'name':name,'type':'Item','folder':None,'sorting':'m','sort':(i+1)*100000,'color':'#67557d','_key':f'!folders!{id_}'})
    generated=0; reused=0;expected=set()
    for i,r in enumerate(records):
        id_=ident(str(r['lead'])+':'+norm(r['name']))
        oldasset=root/'assets/sw25-content/items'/f'{slug(r["name"])}.webp'
        if oldasset.is_file():
            img=f'modules/{module}/'+oldasset.relative_to(root).as_posix();reused+=1
        else:
            icon=f'{slug(r["name"])}-{id_}.svg'
            payload=svg(icon_direction(r))
            ET.fromstring(payload)
            (art/icon).write_text(payload,encoding='utf-8')
            img=f'modules/{module}/assets/legacy-equipment/{icon}'
            generated+=1
        doc=make_document(r,module,system,ids[section(r)],img,(i+1)*1000)
        assert doc['_id']==id_ and (root/img.removeprefix(f'modules/{module}/')).is_file()
        fn=f'{slug(r["name"])}-{id_}.json';expected.add(fn);write(packdir/fn,doc)
    assert len(expected)==len(records)
    assert {p.name for p in packdir.glob('*.json') if not p.name.startswith('_folder-')}==expected
    if not any(p['name']==PACK for p in manifest['packs']):
        manifest['packs'].append({'name':PACK,'label':LABEL,'path':f'packs/{PACK}','type':'Item','ownership':{'PLAYER':'NONE','ASSISTANT':'OWNER'},'system':system})
        manifest.setdefault('packFolders',[]).append({'name':'Optional Legacy 2.0 (Testing)' if module.endswith('-test') else 'Optional Legacy 2.0','sorting':'m','color':'#67557d','packs':[PACK]})
        write(root/'module.json',manifest)
    else:
        assert sum(p['name']==PACK for p in manifest['packs'])==1
    assert {p.name for p in (root/'_source').iterdir() if p.is_dir()}=={p['name'] for p in manifest['packs']}
    print(f'PASS optional legacy pack: {len(records)} entries, {len(ledger)} audited leads, {generated} SVG icons, {reused} exact art reuses; {dict(counts)}')
    print(f'{sum(r["restricted"] for r in records)} restricted; {sum(r["campaign"] for r in records)} campaign-specific; {sum(r["price"] is None for r in records)} no fixed native sale price.')

if __name__=='__main__':
    if len(sys.argv)!=2:raise SystemExit('Usage: generate.py <isolated-testing-stage>')
    generate(Path(sys.argv[1]))
