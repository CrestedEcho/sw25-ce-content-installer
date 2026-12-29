#!/usr/bin/env python3
"""Materialize source-verified 2.5 item additions in an isolated testing stage."""
import argparse, collections, hashlib, html, importlib.util, json, re, sys, unicodedata
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'loot-art'))
spec=importlib.util.spec_from_file_location('loot_visuals',HERE.parent/'loot-art'/'generate.py')
art=importlib.util.module_from_spec(spec);spec.loader.exec_module(art)

def slug(s):
    return re.sub(r'[^a-z0-9]+','-',unicodedata.normalize('NFKD',s.replace('+',' plus ')).encode('ascii','ignore').decode().lower()).strip('-')
def uid(key):return hashlib.sha256(('sw25-item-expansion:'+key).encode()).hexdigest()[:16]
def dump(path,obj):path.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n')
def price(raw,restricted):
    # Numeric native price is only a specific verified price; all caveats stay in metadata.
    match=re.match(r'^\s*([\d,]+)',raw)
    value=int(match[1].replace(',','')) if match else None
    banned=restricted or bool(re.search(r'not for sale|not sold|cannot be trad|nontrad|restricted|not trad|^\s*$',raw,re.I))
    rep=re.search(r'\+\s*(\d+)\s*rep',raw,re.I)
    variable=(' min' in raw.lower() or '–' in raw or re.search(r'\d\s*[-/]\s*\d',raw) or (raw.strip().endswith('+')) or ('per ' in raw.lower()))
    return {'raw':raw,'value':value,'notForSale':banned,'reputation':int(rep[1]) if rep else None,'variable':bool(variable)}
def pretty(r):
    if 'offeringIndex' in r:return 'Daemon summoning offerings'
    if 'Unofficial' in r['classification'] or 'Unofficial' in r['source']:return 'Optional replay (unofficial)'
    if r['kind']=='ref':return 'Reference only - manual or non-item'
    if re.search(r'campaign|fiction|restricted',r['classification'],re.I):return 'Campaign-specific and restricted'
    if r.get('mako'):return 'Mako Stones - usable capacities'
    return {'w':'Weapons','armor':'Armor and shields','a':'Accessories','p':'Consumables','h':'Consumables','c':'Consumables','i':'Tools, materials and other items'}[r['kind'].split(':')[0]]
def art_for(r,known,assets,module):
    name=r['name'];k=r['kind'].split(':')[0];key=slug(name)
    candidates=[key]
    if r.get('mako'):candidates=['mako-stone-1-5-pts','mako-stone']
    if name.startswith(('Moonlight Charm','Sunlight Charm')):candidates=[slug(name.split(' (+')[0])]
    if name=='Mana Coat+':candidates=['mana-coat']
    for candidate in candidates:
        img=known.get(candidate)
        if img and img.startswith(f'modules/{module}/') and (assets.parent/img.split('/',2)[2]).is_file():
            return img,'reused'
    c=art.classifier(name,r['kind'].split(':')[-1] if ':' in r['kind'] else '')
    directed={
        "Dragon's Bead of the Lesser Dragon":('gem','gem',['dragon']), 'Trusty Sidecar':('magitech','wheel',['machine']), 'Barbarous Portable Set':('equipment','bag-coins',['tools']), 'Soulscar Shackles':('magic','chain',['ghost']), 'Magilamp':('magitech','lantern',['lightning']), 'Snow Clip':('equipment','claw',['snow']), 'Shredded Tobacco':('botanical','leaf',['smoke']), 'Tobacco':('botanical','leaf',['smoke']), 'Fabled Lute':('equipment','harp',['music']), 'Daemon Seminarium':('magic','book',['portal']), 'Glamour Pole':('magic','staff',['star']), 'Golden Tassels Replica':('treasure','thread',['coin']), 'Pullback Rope':('equipment','reins',['swap']), 'Puppet Orchestra Doll':('equipment','doll',['music']), 'Puppet Orchestra Doll (Rare)':('magic','doll',['music','star']), 'Puppet Orchestra Foundation':('equipment','doll',['gear']), 'Barraganbuk Recipe':('provisions','scroll',['cup']), 'Fireless Pot':('equipment','chalice',['cancel']), 'Geothermal War Fan':('magic','wind',['fire']), 'Pyroclastic War Fan':('magic','fire',['wind']), 'Rail Eater Kiln':('magitech','train',['fire']), 'Horse Head Cowl':('equipment','horse',['hood']), 'Magical Essence Activator':('magic','orb',['lightning']), 'Matouqin':('equipment','harp',['horse']), 'Oak Sleipnir Miniature':('botanical','horse',['wood']), 'Dragon Bead of Awakening':('gem','gem',['dragon','star']), "Eiryak's Warship":('equipment','ship',['wave']), 'Ice Barrier Cage':('magic','cage',['ice']), 'Ice Barrier Prison':('magic','cage',['ice','lock']), 'Magic Turner':('magic','sword',['swap']), 'Magnetite Anchor':('equipment','anchor',['stone']), "Mirtabar's Scalpel":('equipment','dagger',['heal']), 'Moonlight Bow of Sien':('magic','bow',['moon']), 'Piece of the Great Mother':('magic','shard',['tree']), "Tidan's Piercing Beads":('magic','pearl',['sun']), 'Hundred-litre Pail':('equipment','cup',['water']), 'Loader Gauntlet':('equipment','glove',['gear']), 'Dragon Caller':('magic','horn',['dragon']), 'Encyclopedia of Daemons':('magic','book',['portal']), 'Lamp of Homecoming':('magic','lantern',['house']),
    }
    if name.startswith('One-Shot Golden Tassels'): c.update(group='treasure',motif='thread',tags=['sword'],method='directed')
    if name in directed:
        g,m,tags=directed[name];c.update(group=g,motif=m,tags=tags,method='directed')
    # Typed equipment silhouettes override ambiguous names.
    motifs={'sword':'sword','spear':'spear','throw':'spear','axe':'axe','flail':'chain','mace':'hammer','grapple':'fist','crossbow':'bow','warhammer':'hammer','bow':'bow','staff':'staff','gun':'gun'}
    if k=='w':
        m=motifs.get(r['kind'].split(':')[1],'sword')
        c.update(group='equipment',motif=m if m in art.L else ('sword' if m!='hammer' else 'axe'),method='typed')
    elif k=='armor':c.update(group='equipment',motif='shield' if ':shield:' in r['kind'] else 'armor',method='typed')
    elif k=='a' and c['method']=='review':
        m={'head':'crown','ear':'earring','face':'mask','neck':'jewellery','rhand':'bracelet','waist':'chain','leg':'armor','back':'cloak'}.get(r['kind'].split(':')[1],'jewellery')
        c.update(group='treasure',motif=m,method='slot')
    elif k in ('p','h','c') and c['method']=='review':
        c.update(group='botanical' if k=='h' else 'liquid',motif='leaf' if k=='h' else 'potion',method='consumable')
    elif c['method']=='review':
        # Reference items are represented by a folio, tools by an actual instrument / components.
        words=name.lower()
        for reg,m,g in [(r'book|manual|note|document|map|ticket|permit|pass|letter|record|contract|certificat|license|bill|seal|tag|talisman|mark','scroll','magic'),(r'key|lock|pick|needle|pin|blade|knife|saw|tool|handle|grip|brush','sword','equipment'),(r'stone|gem|jewel|sphere|orb|crystal','gem','gem'),(r'hat|cap|crown|helmet|veil','crown','treasure'),(r'shoe|boot|sock|sandal|glove|belt|cloth|tent|cushion|bag|cover|pack','cloth','equipment'),(r'fish|frog|goat|monkey|crocodile|spider|shrimp','meat','provisions'),(r'food|ration|cookie|candy|cheese|cake|soup','bread','provisions'),(r'herb|grass|flower|plant|tree|root|leaf','leaf','botanical'),(r'pill|drug|medicine|drink|scent|aroma|incense|perfume|water','potion','liquid'),(r'machine|magitech|circuit|device|apparatus|mechanism|wheel|engine','components','magitech'),(r'comb|flute|pipe|horn|bell|song|instrument','horn','equipment'),(r'coin|money|tribute|offering|sacrifice','coin','treasure')]:
            if re.search(reg,words):
                c.update(group=g,motif=m,method='named');break
        else:c.update(group='magic' if k=='ref' else 'magitech',motif='book' if k=='ref' else 'components',method='manual-review')
    # Named variants use the same real object, with grade/capacity signaled in the frame.
    c['base']=name
    target=assets/'icons'/'item-expansion'/f'{key}-{uid(name)[:5]}.svg'
    target.parent.mkdir(parents=True,exist_ok=True);target.write_text(art.svg(c),encoding='utf-8')
    return f'modules/{module}/{target.relative_to(assets.parent).as_posix()}',c['method']

def modes(profile):
    out=[]
    for row in profile.split(';'):
        stance,strength,hit,power,crit,damage=row.split()
        out.append({'Stance':{'1HB':'1H†','1HT':'1H*','2HT':'2H*','1HN':'1HW'}.get(stance,stance),'Min STR':strength,'Acc':{'':hit},'Power':power,'Crit':crit,"Add'l Dmg":damage})
    return out

def generate(root):
    mf=json.loads((root/'module.json').read_text());module=mf['id'];system=mf['relationships']['systems'][0]['id']
    if not ((module.endswith('-test') and system.endswith('-test')) or (module=='sw25-compendium' and system=='sw25-ce' and root.name==module and (root/'.ce-stable-build').is_file())):raise ValueError('Requires isolated release stage')
    pack=root/'_source/sw-items';assets=root/'assets'
    for generated in pack.glob('Expansion_*.json'):
        previous=json.loads(generated.read_text())
        if previous.get('_id') != uid(previous['name']) and not generated.name.startswith('Expansion_folder_'):raise ValueError('Unexpected generated filename: '+str(generated))
        generated.unlink()
    existing=[json.loads(p.read_text()) for p in pack.glob('*.json')]
    ids={d['_id'] for d in existing};known={slug(d['name']):d.get('img') for d in existing if d.get('type') not in (None,'Item')};names={slug(d['name']) for d in existing if d.get('_key','').startswith('!items!')}
    roots={};created=[];collisions=[]
    parent=uid('folder:root');folders=[{'_id':parent,'name':'Expanded Sword World 2.5 Items','type':'Item','folder':None,'sorting':'a','sort':9000000,'color':'#415f80','flags':{},'_key':'!folders!'+parent}]
    for r in json.loads((HERE/'catalog.json').read_text()):
        name=r['name'];key=slug(name);sid=uid(name);kind=r['kind'].split(':')[0]
        if key in names:
            collisions.append({'name':name,'index':r.get('index'),'reason':'existing normalized name; left intact'});continue
        if sid in ids:raise ValueError('ID collision '+name)
        names.add(key);ids.add(sid)
        folder=pretty(r)
        if folder not in roots:
            fid=uid('folder:'+folder);roots[folder]=fid
            folders.append({'_id':fid,'name':folder,'type':'Item','folder':parent,'sorting':'a','sort':0,'color':None,'flags':{},'_key':'!folders!'+fid})
        typ={'w':'weapon','armor':'armor','a':'accessory','c':'consumable','h':'consumable','p':'consumable','i':'item','ref':'item'}[kind]
        restricted=kind=='ref' or 'restricted' in r['classification'].lower() or 'unofficial' in r['classification'].lower() or 'Unofficial' in r['source'] or (r.get('index') in [179,223,227,228,229,230,231,232,233,234])
        p=price(r['price'],restricted)
        nat={'quantity':1,'price':'' if p['notForSale'] or p['variable'] or p['value'] is None else p['value'],'overview':r['summary'],'rules':[],'usepower':False,'usedice':False,'type':'','isMagicitem':bool(r.get('mako'))}
        data={'id':'expansion/'+key,'name':name,'edition':'2.5','sourcePage':r['source'],'sources':[f"{r['source']} p. {r['page']}"],'price':p,'category':folder,'auditClass':r['classification'],'notes':r['summary'],'referenceOnly':kind=='ref','campaignOnly':folder in ('Campaign-specific and restricted','Optional replay (unofficial)'),'manualReview':not bool(r.get('mako')),'reviewReason':'Special effects, conditional modes and prerequisites require GM adjudication; no unsupported automation added.'}
        if kind=='w':
            cat,rank=r['kind'].split(':')[1:];native=r['weapon'].split(';')[0].split()
            stance,req,hit,powv,crit,damage=native
            usage={'2Hp':'P2H','2Hs':'S2H'}.get(stance,stance)
            assert usage in ('1H','2H','1HT','1HB','1HR','1H#','1HN','2HT','2H#','S2H','P2H'),(name,usage)
            nat.update(type='both' if cat=='warhammer' else 'blade' if cat in ('sword','spear','axe','throw','bow','crossbow') else 'blow' if cat in ('flail','mace','grapple','staff') else 'other',category=cat,rank=rank,usage=usage,equip=False,dedicated=False,reqstr=int(req),hit=int(hit),power=int(powv),cvalue=int(crit),dmod=int(damage),range=f"{1 if r['range']<=10 else 2}({r['range']}m)" if r.get('range') else '',usepower=cat!='gun',powertable=[])
            parts=r['weapon'].split(';')
            if len(parts)==2 and usage in ('1H','1HB') and parts[1].startswith('2H '):
                u,req2,hit2,pow2,crit2,dam2=parts[1].split()
                nat['altgrip']={'usage':u,'reqstr':int(req2),'hit':int(hit2),'power':int(pow2),'cvalue':int(crit2),'dmod':int(dam2)}
            mm=modes(r['weapon']);data.update(rank=rank,weaponType=cat,stats=mm[0],altModes=mm[1:],equipSlot='weapon')
            if 'spirit' in r:data['requiredSpirit']=r['spirit']
            if 'Claw Wedge'==name:nat['type']='blade'
        elif kind=='armor':
            cat,rank=r['kind'].split(':')[1:];req,ev,df,*mp=r['armor'];nat.update(category=cat,rank=rank,equip=False,dedicated=False,reqstr=req,dodge=ev,pp=df,mpp=mp[0] if mp else 0,usage='1H' if cat=='shield' else '');data.update(rank=rank,equipSlot='shield' if cat=='shield' else 'armor',stats={'Min STR':req,'Evasion':ev,'Defense':df})
        elif kind=='a':
            slot=r['kind'].split(':')[1];nat.update(accpart=slot if slot in ('rhand','lhand','head','ear','face','waist','neck','leg','back','other') else 'other' if slot=='any' else '',equip=False,dedicated=False,deffect='');data['equipSlot']=slot
        elif typ=='consumable':
            n=r.get('mako',0);nat.update(type={'h':'herb','p':'potion'}.get(kind,''),limitedUses=True,uses={'value':1,'max':1},isMako=bool(n),makoPoints={'value':n,'max':n},makoDaily=False)
            if n:data.update(manualReview=False,reviewReason='',capacity=n,perPointPrice=p['value']//n)
        elif typ=='item':nat.update(uses={'value':0,'max':0})
        img,method=art_for(r,known,assets,module)
        note='Reference only; not a transferable/usable item. ' if kind=='ref' else ''
        note+=('Not for ordinary sale. ' if p['notForSale'] else '')
        if p['variable']:note+='Variable price: consult listed formula; native price intentionally unset. '
        if data['campaignOnly']:note+='Campaign-specific; obtain only when the GM authorizes it. '
        if data['manualReview']:note+=data['reviewReason']
        if r.get('spirit'):note+=f" Required Spirit {r['spirit']} (not a Strength requirement)."
        desc=f'<p>{html.escape(r["summary"])}</p><p><strong>Price/acquisition:</strong> {html.escape(r["price"] or "No listed purchase price")}</p>'
        if 'weapon' in r:
            desc+='<table><tr><th>Stance</th><th>Requirement</th><th>Accuracy</th><th>Power</th><th>Critical</th><th>Extra damage</th></tr>'+''.join('<tr>'+''.join('<td>'+html.escape(str(x))+'</td>' for x in line.split())+'</tr>' for line in r['weapon'].split(';'))+'</table>'
        if 'armor' in r:desc+='<p>Minimum STR: %s; Evasion: %s; Defense: %s.</p>'%tuple(r['armor'][:3])
        desc+=f'<p>{html.escape(note)}</p><p><small>Source: {html.escape(r["source"])} p. {html.escape(r["page"])} (2.5)</small></p>'
        nat['description']=desc
        doc={'_id':sid,'name':name,'type':typ,'img':img,'folder':roots[folder],'sort':0,'system':nat,'effects':[],'ownership':{'default':0},'flags':{system:{'slug':key,'key':'expansion/'+key,'bundle':'items-2.5-expansion','data':data}},'_stats':{'coreVersion':'14.360','systemId':system},'_key':'!items!'+sid}
        dump(pack/f'Expansion_{key}_{sid}.json',doc)
        created.append({'name':name,'id':sid,'type':typ,'iconMethod':method,'path':img,'index':r.get('index'),'offeringIndex':r.get('offeringIndex')})
    for d in folders:
        if d['_id'] in ids:raise ValueError('Folder collision '+d['name'])
        dump(pack/f'Expansion_folder_{d["_id"]}.json',d)
    for c in created:
        assert (root/c['path'].split('/',2)[2]).is_file(),c
    allcoverage=json.loads((HERE/'coverage.json').read_text())
    resolved={c['name'] for c in created+collisions}
    for entry in allcoverage:
        if 'entries' in entry:assert set(entry['entries'])<=resolved,entry
    report={'created':len(created),'folders':len(folders),'typeCounts':collections.Counter(x['type'] for x in created),'iconMethods':collections.Counter(x['iconMethod'] for x in created),'collisions':collisions,'entries':created,'coverage':allcoverage}
    dump(root/'item-expansion-report.json',report)
    print(f"2.5 expansion: {len(created)} items; {len(folders)} folders; {len(collisions)} existing names preserved. {dict(report['typeCounts'])}")
    return report
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('root',type=Path);args=ap.parse_args();generate(args.root.resolve())
