#!/usr/bin/env python3
"""Verify god source coverage, assets, artwork uniqueness and spell references."""
from pathlib import Path
import collections,hashlib,json,subprocess,re,sys
from PIL import Image
root=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path(__file__).resolve().parents[2]
here=Path(__file__).resolve().parent
module=json.loads((root/'module.json').read_text());mid=module['id'];sysid=module['relationships']['systems'][0]['id']
pack=root/'_source/sw-gods';docs=[json.loads(p.read_text()) for p in pack.glob('*.json')]
journals=[d for d in docs if d.get('_key','').startswith('!journal!')]
folders={d['_id']:d for d in docs if d.get('_key','').startswith('!folders!')}
assert len(journals)==41 and len(folders)==5
assert len({d['_id'] for d in docs})==len(docs)
rows={l.split('|')[0]:l.split('|')[1] for l in (here/'deities.tsv').read_text().splitlines()}
slugs=set();portraits=set();thumbs=set();hashes=set();states=collections.Counter();spellcount=0
spellpath=root/'_source/sw-spells'
spellids={p.stem.rsplit('_',1)[-1] for p in spellpath.glob('*.json')} if spellpath.exists() else {f[:-5].rsplit('_',1)[-1] for f in subprocess.check_output(['git','-C',str(root),'ls-tree','--name-only','HEAD:_source/sw-spells'],text=True).splitlines()}
for d in journals:
    m=d['flags'][sysid]['data'];s=m['slug'];slugs.add(s);states[m['canonicalStatus']]+=1
    assert m['source'].startswith(rows[s]);assert m['doctrine'] and m['lore'] and m['alignmentRaceNotes'] and m['domains'] and m['holySymbol']
    assert d['folder'] in folders
    p=d['pages'];assert len(p)==2 and {x['type'] for x in p}=={'text','image'} and len({x['_id'] for x in p})==2
    assert all(x['_key']=='!journal.pages!'+d['_id']+'.'+x['_id'] for x in p)
    txt=next(x['text']['content'] for x in p if x['type']=='text');assert m['portrait'] in txt
    assert next(x['src'] for x in p if x['type']=='image')==m['portrait']
    for k,union in [('portrait',portraits),('thumbnail',thumbs)]:
      path=m[k];assert path.startswith(f'modules/{mid}/')
      assert path not in union;union.add(path);local=root/path.split('/',2)[2];assert local.is_file()
      with Image.open(local) as im:
        assert im.format=='WEBP' and (im.size==(256,256) if k=='thumbnail' else im.width>=1000 and im.height>=1000)
      digest=hashlib.sha256(local.read_bytes()).hexdigest();assert digest not in hashes;hashes.add(digest)
    if m['canonicalStatus']=='canon':
      assert len(m['specialSpells'])==5 and [sp['level'] for sp in m['specialSpells']]==[2,4,7,10,13]
      for sp in m['specialSpells']:
        assert sp['uuid'].startswith(f'Compendium.{mid}.sw-spells.Item.') and sp['uuid'].split('.')[-1] in spellids and sp['uuid'] in txt
        spellcount+=1
    else:
      assert not m['specialSpells']
      if s=='tycheloko':
        assert len(m['referenceSpells'])==5 and not any(x['availableInPack'] for x in m['referenceSpells'])
        assert not re.search(r'collect.{0,20}souls|second sword|ignis|apostle',json.dumps(d),re.I)
assert slugs==set(rows)
assert states=={'canon':30,'canon-supplement':1,'canon-lore-only':1,'legacy-reference':3,'campaign-local':6},states
assert spellcount==150
print('Verified',len(journals),'distinct deity journals; 82 unique WebP paths/hashes; 150 valid spell references; classifications',dict(states))
