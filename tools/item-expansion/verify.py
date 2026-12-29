#!/usr/bin/env python3
"""Validate generated testing items and coverage without Foundry runtime."""
import json,re,sys,collections,xml.etree.ElementTree as ET
from pathlib import Path
from generate import slug
root=Path(sys.argv[1]); pack=root/'_source/sw-items'
mf=json.loads((root/'module.json').read_text());sysid=mf['relationships']['systems'][0]['id'];assert sysid.endswith('-test') or (sysid=='sw25-ce' and (root/'.ce-stable-build').is_file())
report=json.loads((root/'item-expansion-report.json').read_text())
all_docs=[json.loads(f.read_text()) for f in pack.glob('*.json')]
assert len({d['_id'] for d in all_docs})==len(all_docs)
byid={d['_id']:d for d in all_docs}
items=[byid[r['id']] for r in report['entries']]
assert len(items)==report['created']
assert len({slug(d['name']) for d in items})==len(items)
assert len(report['coverage'])==387
assert {r['index'] for r in report['coverage'] if 'index' in r}==set(range(351))
assert {r['offeringIndex'] for r in report['coverage'] if 'offeringIndex' in r}==set(range(36))
for i in items:
 s=i['system'];d=i['flags'][sysid]['data']
 assert byid[i['folder']]['type']=='Item'
 assert i['img'].startswith('modules/'+mf['id']+'/')
 path=root/i['img'].split('/',2)[2]
 assert path.is_file()
 if path.suffix=='.svg':ET.parse(path)
 assert d['edition']=='2.5' and d['sources'] and d['price']
 if d['price']['notForSale'] or d['price']['variable']:assert s['price']==''
 if d['referenceOnly']:assert i['type']=='item' and not s['usepower']
 if i['type']=='weapon':
  assert s['rank'] in ['B','A','S','SS'] and 0<=s['power']<=100 and 7<=s['cvalue']<=13
  assert s['usage'] in ('1H','1HB','1HR','1HT','1HN','1H#','2H','S2H','P2H','2HT','2H#')
  if 'altgrip' in s:assert s['altgrip']['usage']=='2H' and s['altgrip']['usage']!=s['usage']
 if i['type']=='armor':assert s['rank'] in ['B','A','S','SS'] and s['pp']>=0
 if i['type']=='accessory':assert s['accpart'] in ('','rhand','lhand','head','ear','face','waist','neck','leg','back','other')
mako=[i for i in items if i['system'].get('isMako')]
assert len(mako)==20
for i in mako:
 s=i['system'];n=s['makoPoints']['max'];assert i['type']=='consumable' and n==s['makoPoints']['value'] and s['price']==100*n*((n-1)//5+1)
assert {i['system']['makoPoints']['value'] for i in mako}==set(range(1,21))
assert all(d['name']!='Wing of Judgement' for d in items)
assert any(d['name']=='Mana Coat+' for d in items)
print('Verified source records, 387 audit rows, native typed profiles, 20 functional Mako capacities, price restrictions, SVG references, aliases, and document IDs.')
