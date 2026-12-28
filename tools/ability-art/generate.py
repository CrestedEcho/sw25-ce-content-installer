#!/usr/bin/env python3
"""Create the testing-only ability thumbnail files and set image references.
Uses only Python stdlib. Generated stand-alone SVGs use no external fonts, scripts,
resources, or private data, and are sized for Foundry's portrait/thumbnail slots.
"""
import argparse, collections, hashlib, json, math, re, sys
from pathlib import Path
from classify import classify, SCHOOL_DEFAULT, ELEMENT, RACE_DEFAULT
from motifs import G,T

PALETTES={ # frame, low, mid, highlight, background
 'truespeech':('#9dcaff','#205096','#519be2','#e2f5ff','#10254f'),
 'spiritualism':('#cbaaff','#5f3188','#a565d0','#f6dcff','#2d174a'),
 'divine':('#f9d78c','#996216','#e0ae48','#fff0bd','#463318'),
 'fairy':('#c2e8a8','#34654e','#6cba87','#e8ffce','#152d32'),
 'magitech':('#a8e5ef','#176573','#48aebe','#d9ffff','#153d4c'),
 'nature':('#c7db9a','#596828','#9cbe50','#f1ffd2','#25391e'),
 'summoning':('#eb9d85','#933f45','#e16c61','#ffe0bd','#511f35'),
 'abyssal':('#a9aaff','#4b3b9a','#8d7be6','#e9dcff','#27204c'),
 'arcane':('#f0bae5','#85458c','#c27ac4','#ffe9f6','#3c1c47'),
 'combatability':('#e6c8a4','#81533a','#c38f57','#ffefd2','#423130'),
 'bard':('#e6adde','#863b79','#cb77b7','#ffe5f8','#442139'),
 'enhancer':('#f1c292','#8c4927','#d89043','#fff2d2','#4b3021'),
 'alchemist':('#a2eccb','#237650','#65be98','#dbffe2','#173b37'),
 'rider':('#d8bf8f','#86682f','#c5a255','#fff4c9','#453921'),
 'tactician':('#e5b9a1','#7d383d','#bb6664','#ffe5c9','#49292b'),
 'dark-hunter':('#b6a9f1','#4c387c','#8574c1','#f3e3ff','#262345'),
 'geomancer':('#cdddcf','#4e7778','#90b4af','#f4fff4','#263c47'),
 'heritor':('#efa7ad','#8d3c5d','#d57888','#ffe0d6','#471f32'),
 'raceability':('#c8e9e6','#517b84','#92bdc6','#f2ffed','#31424e'),
}
EFFECT_COLORS={ # low mid bright, only used on effect element itself (class frame intact)
 'fire':('#a02c26','#ef6e33','#fff5a7'), 'ice':('#2366a2','#65bfe3','#e9fbff'), 'water':('#195e93','#50afde','#e1faff'),
 'wind':('#397b8e','#9ddece','#f2ffe0'),'earth':('#8b5326','#c99b50','#fff3b8'),'light':('#bd7826','#f4d15a','#ffffdf'),
 'dark':('#43265e','#9873d0','#efdfff'),'lightning':('#a87819','#f5d046','#fffce0'),'poison':('#38652b','#8fca55','#efffb6'),
 'psychic':('#82366c','#e58bc0','#fff0fa'),'curse':('#7d2835','#db6371','#ffe1d9'),'disease':('#59652d','#b0bd53','#fff6ba'),
 'healing':('#226f52','#75dfaa','#ebffdf'),'pure energy':('#37599e','#91acf9','#effaff'),'energy':('#395fa2','#98bdf7','#f4fdff'),
 'chaos':('#743382','#ce67c3','#ffe5ff'), 'water/ice':('#276ba0','#7cd3f3','#ecffff'),
}
MOTIF_ELEMENT={'fire':'fire','ice':'ice','snow':'ice','drop':'water','wave':'water','rain':'water','wind':'wind','stone':'earth','mountain':'earth','sun':'light','moon':'dark','lightning':'lightning','venom':'poison','brain':'psychic','skull':'curse','spore':'disease','heal':'healing','bolt':'energy','soul':'pure energy','vortex':'chaos'}
TYPES={'spell','combatability','raceability','magicalsong','enhancearts','essenceweave','phasearea','barbarousskill','infusion','alchemytech','ridingtrick','tactics'}
PACKS=['sw-spells','sw-feats','sw25-class-techniques','sw-races']

def esc(s): return str(s).replace('&','&amp;').replace('<','&lt;').replace('>','&gt;').replace('"','&quot;')
def safe(s): return re.sub(r'[^a-z0-9-]+','-',str(s).lower()).strip('-') or 'ability'
def fmeta(d,ns): return d.get('flags',{}).get(ns,{})
def key(d,ns): return (d.get('type'), fmeta(d,ns).get('slug') or d.get('name'))
def rank(c):
 title=c['title']; m=re.search(r'\b(Lv)\s*(\d+)\b',title,re.I)
 if m:return {6:2,8:3,11:4,16:5}.get(int(m.group(2)),max(1,1+(int(m.group(2))-1)//3))
 m=re.search(r'\b(VIII|VII|VI|IV|III|II|IX|X|V|I)\b(?=[:\s]*(?:$|:))',title)
 if m:return {'I':1,'II':2,'III':3,'IV':4,'V':5,'VI':6,'VII':7,'VIII':8,'IX':9,'X':10}[m.group(1)]
 m=re.search(r'\b(A|SS|S)\s*(?:/\*\*|$)',title)
 if m:return {'A':1,'S':2,'SS':3}[m.group(1)]
 return max(1,min(5,1+(c['level']-1)//3))

def svg(c):
 group=c['group']; frame,low,mid,lit,bg=PALETTES.get(group,PALETTES['arcane'] if group=='arcana' else PALETTES['raceability'])
 motifs=c['motifs']; tier=rank(c); school=c['school']; e=c['element']; chosen=c['data']
 # Use the main spelled-out effect and explicit element to choose the enamel hue.
 if e not in EFFECT_COLORS: e=MOTIF_ELEMENT.get(motifs[0],e)
 if e in EFFECT_COLORS: low,mid,lit=EFFECT_COLORS[e]
 # Design shape ornament by family, distinct between classes while shared dark enamel frames.
 family={
 'truespeech':'diamond','spiritualism':'round','divine':'arch','fairy':'petal','magitech':'hex','nature':'petal',
 'summoning':'hex','abyssal':'round','arcane':'diamond','combatability':'diamond','bard':'arch','enhancer':'hex',
 'alchemist':'hex','rider':'arch','tactician':'diamond','dark-hunter':'round','geomancer':'diamond','heritor':'hex','raceability':'round',
 }.get(group,'round')
 # Background shapes emphasize the effect category rather than decoration chosen by hash.
 effect=c['data'].get('resistance') or ''; effect=str(effect).lower()
 harmful=any(x in effect for x in ['neg','half']) or any(k in motifs for k in ['skull','venom','impact','slash','lightning','fire','horns','heartbreak','crack','down'])
 restorative=any(k in motifs for k in ['heal','heart','hands','shield','cancel','up','armor']) and not harmful
 ring=(f'<path d="M64 16L111 64 64 112 17 64Z" fill="none" stroke="{frame}" stroke-width="1.5" opacity=".50"/>' if family=='diamond' else
       f'<path d="M64 13L106 38 106 90 64 115 22 90 22 38Z" fill="none" stroke="{frame}" stroke-width="1.4" opacity=".55"/>' if family=='hex' else
       f'<path d="M23 108V52Q23 14 64 14Q105 14 105 52V108" fill="none" stroke="{frame}" stroke-width="1.5" opacity=".50"/>' if family=='arch' else
       f'<path d="M64 14Q82 10 85 35Q110 38 112 64Q110 89 85 92Q82 118 64 114Q46 118 43 92Q18 89 16 64Q18 38 43 35Q46 10 64 14Z" fill="none" stroke="{frame}" stroke-width="1.2" opacity=".55"/>' if family=='petal' else
       f'<circle cx="64" cy="64" r="46" fill="none" stroke="{frame}" stroke-width="1.4" opacity=".45"/>')
 accent=f'<g opacity=".45" stroke="{lit}" fill="none" stroke-width="1.4" stroke-linecap="round">'
 if harmful: accent+='<path d="M13 88Q31 36 109 19M17 99Q58 99 113 31M24 15L19 30M104 87L112 71"/>'
 elif restorative:accent+='<path d="M15 78Q33 105 59 106M113 50Q95 23 70 22M19 43L28 32M104 86L96 96"/><circle cx="24" cy="47" r="2"/><circle cx="97" cy="80" r="2"/>'
 else:accent+='<path d="M21 22H41M87 106H108M22 106V87M106 22V41M27 102H36M102 27V36"/>'
 accent+='</g>'
 def pip(x,y,active):return f'<path d="M{x} {y-3.5}l3.5 3.5 -3.5 3.5 -3.5 -3.5z" fill="{lit if active else bg}" stroke="{frame}" stroke-width=".8"/>'
 pips=''.join(pip(64+(i-(min(tier,7)-1)/2)*8,119,True) for i in range(min(tier,7))) if tier>1 else ''
 # School motif as a subtle corner medallion; central artwork takes most of square.
 # Secondary emblem is intentionally different scale and aligned bottom-right; 32px readability.
 s0=motifs[0]; s1=motifs[1] if len(motifs)>1 else school; s2=motifs[2] if len(motifs)>2 else None
 # Center + integrated corner seal. No text, fonts, or numbers in actual thumbnails.
 primary=T(G[s0],'translate(15 15) scale(.91)')
 secondary=(f'<g><circle cx="101" cy="101" r="22" fill="#100d1e" opacity=".92" stroke="{frame}" stroke-width="1.7"/>'
             +T(G[s1],'translate(82 82) scale(.38)')+'</g>') if s1!=s0 else ''
 # A third visual concept is kept small, not allowed to obscure subject; class is frame + palette.
 tertiary=(f'<g opacity=".97"><path d="M16 7L29 20 16 33 3 20Z" fill="{bg}" stroke="{frame}" stroke-width="1.2"/>'
             +T(G[s2],'translate(6 10) scale(.2)')+'</g>') if s2 and s2!=s0 and s2!=s1 else ''
 # Ability classes retain base/advanced variants with rank marks; individual artwork semantics vary by subject/effect.
 return f'''<svg xmlns="http://www.w3.org/2000/svg" width="192" height="192" viewBox="0 0 128 128" role="img" aria-label="{esc(c['title'])}"><title>{esc(c['title'])}</title><defs>
 <linearGradient id="metal" x1=".12" y1=".08" x2=".86" y2="1"><stop offset="0" stop-color="{lit}"/><stop offset=".34" stop-color="{mid}"/><stop offset=".67" stop-color="{low}"/><stop offset="1" stop-color="{lit}"/></linearGradient>
 <radialGradient id="bg"><stop offset="0" stop-color="{low}"/><stop offset=".62" stop-color="{bg}"/><stop offset="1" stop-color="#12131f"/></radialGradient>
 <linearGradient id="frame" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{frame}"/><stop offset=".48" stop-color="{low}"/><stop offset="1" stop-color="{frame}"/></linearGradient>
 <radialGradient id="spark"><stop offset="0" stop-color="{lit}" stop-opacity=".85"/><stop offset="1" stop-color="{lit}" stop-opacity="0"/></radialGradient>
 <style>.m{{fill:url(#metal);stroke:#171523;stroke-width:2.6;stroke-linecap:round;stroke-linejoin:round;paint-order:stroke fill}}.d{{fill:{bg};stroke:#161522;stroke-width:2.2;stroke-linejoin:round}}.h{{fill:{lit};stroke:none;opacity:.9}}.l{{fill:none;stroke:{lit};stroke-width:2.5;stroke-linecap:round;stroke-linejoin:round;opacity:.85}}.hline{{fill:none;stroke:{lit};stroke-width:3.8;stroke-linejoin:round;stroke-linecap:round}}.thick{{fill:none;stroke:{mid};stroke-width:5.8;stroke-linecap:round;stroke-linejoin:round}}.thickdark{{fill:none;stroke:#141624;stroke-width:4.5;stroke-linecap:round;stroke-linejoin:round}}.evenodd{{fill:url(#metal);fill-rule:evenodd;stroke:#171523;stroke-width:2}}</style></defs>
 <rect width="128" height="128" rx="9" fill="#18131d"/><rect x="2" y="2" width="124" height="124" rx="8" fill="url(#frame)"/><rect x="5" y="5" width="118" height="118" rx="6" fill="url(#bg)"/><rect x="8" y="8" width="112" height="112" rx="4" fill="none" stroke="{frame}" stroke-width=".9" opacity=".55"/>
 <ellipse cx="60" cy="53" rx="53" ry="49" fill="url(#spark)" opacity=".42"/>{ring}{accent}
 <g fill="{lit}" opacity=".75"><circle cx="22" cy="31" r="1.4"/><circle cx="106" cy="33" r="1.5"/><circle cx="24" cy="91" r="1.4"/><path d="M101 13L104 17 101 21 98 17Z"/><path d="M16 103L19 107 16 111 13 107Z"/></g>
 {primary}{secondary}{tertiary}{pips}</svg>'''

def load_json(path):return json.loads(path.read_text('utf-8'))
def write_json(path,doc):path.write_text(json.dumps(doc,ensure_ascii=False,indent=2)+'\n','utf-8')

def generate(root):
 manifest=load_json(root/'module.json'); moduleid=manifest['id']; ns=manifest['relationships']['systems'][0]['id']
 # Called after source files have been namespaced but before writing stage manifest;
 # stage passes canonical or testing context through manifest.
 assetroot=root/'assets/icons/abilities'; assetroot.mkdir(parents=True,exist_ok=True)
 index={}; idindex={}; nameidx=collections.defaultdict(list); rows=[]; counts=collections.Counter(); filehashes={}
 def record(d,origin):
  c=classify(d)
  k=key(d,ns); slug=fmeta(d,ns).get('slug') or d['name']; group=c['group']
  assert group in PALETTES or group in ('arcana',), (group,d['name'])
  path=assetroot/safe(group)/(safe(slug)+'-'+d['_id']+'.svg')
  path.parent.mkdir(parents=True,exist_ok=True)
  content=svg(c); assert '<script' not in content and 'href=' not in content
  path.write_text(content,'utf-8'); h=hashlib.sha256(content.encode()).hexdigest();filehashes[str(path)]=h
  ref=f'modules/{moduleid}/'+path.relative_to(root).as_posix()
  d['img']=ref
  row={'name':d['name'],'id':d['_id'],'type':d['type'],'slug':slug,'group':group,'motifs':c['motifs'],'method':c['method'],'rank':rank(c),'level':c['level'],'element':c['element'],'path':ref,'origin':origin}
  rows.append(row);counts[group]+=1
  return ref
 for pack in PACKS:
  for f in sorted((root/'_source'/pack).glob('*.json')):
   d=load_json(f)
   if d.get('type') not in TYPES:continue
   k=key(d,ns)
   if k in index: print('Duplicate slug, retain exact source ID matching',k)
   ref=record(d,pack); index.setdefault(k,[]).append((d['_id'],ref));idindex[d['_id']]=ref;nameidx[(d['type'],d['name'])].append((d['_id'],ref));write_json(f,d)
 embedded=collections.Counter(); unique_local=[]
 for f in sorted((root/'_source/sw-test-adventurers').glob('*.json')):
  d=load_json(f)
  if d.get('type')!='character':continue
  for item in d.get('items',[]):
   if item.get('type') not in TYPES:continue
   fm=fmeta(item,ns); src=(item.get('_stats') or {}).get('compendiumSource') or (item.get('_stats') or {}).get('duplicateSource') or fm.get('raceLink') or ''
   srcid=src.rsplit('.',1)[-1] if isinstance(src,str) else ''
   candidate=index.get(key(item,ns),[])
   if srcid in idindex: ref=idindex[srcid]
   elif item['_id'] in idindex:ref=idindex[item['_id']]
   elif len(candidate)==1:ref=candidate[0][1]
   else:
    nm=nameidx.get((item['type'],item['name']),[])
    if len(nm)==1:ref=nm[0][1]
    else:
     ref=record(item,'embedded fixture'); unique_local.append((d['name'],item['name']))
   item['img']=ref; embedded[item['type']]+=1
  write_json(f,d)
 assert all((root/r['path'].split(f'modules/{moduleid}/',1)[-1]).is_file() for r in rows)
 report={'module':moduleid,'groups':dict(sorted(counts.items())),'embedded':dict(embedded),'localOnly':unique_local,'records':rows}
 (root/'assets/icons/abilities/catalog.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n','utf-8')
 print('Generated',len(rows),'standalone ability art files in',len(counts),'families; linked',sum(embedded.values()),'embedded ability copies; local-only',len(unique_local))
 print('Icon group counts:',dict(sorted(counts.items())))
 print('Direction source counts:',dict(collections.Counter(r['method'] for r in rows)))
 print('Fallback visual names:',[r['name'] for r in rows if r['method']=='fallback'])
 return report

if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('stage',type=Path);args=ap.parse_args();generate(args.stage)
