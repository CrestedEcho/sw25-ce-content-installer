#!/usr/bin/env python3
"""Source-level validation for generated testing ability icons, no dependency."""
import argparse, collections, hashlib, json, re, xml.etree.ElementTree as ET
from pathlib import Path
from generate import TYPES,PACKS,load_json,fmeta,key

def verify(root):
 m=load_json(root/'module.json'); mod=m['id'];ns=m['relationships']['systems'][0]['id']; pre=f'modules/{mod}/'; folder=root/'assets/icons/abilities'; r=load_json(folder/'catalog.json'); rows=r['records']; assert r['module']==mod
 paths={x['path'] for x in rows}; assert len(paths)==len(rows); files=list(folder.rglob('*.svg')); assert len(files)==len(paths)
 visuals=collections.defaultdict(set)
 row_by_path={x['path']:x for x in rows}
 # Structural parse and local-only asset references.
 for path in paths:
  assert path.startswith(pre+'assets/icons/abilities/') and path.endswith('.svg'),path
  f=root/path[len(pre):]; assert f.is_file(),path
  content=f.read_text('utf-8')
  # <title>/aria-label do not count as visual distinction. Identical names
  # shared between races/fixture copies may intentionally reuse art.
  art=re.sub(r'aria-label="[^"]*"|<title>.*?</title>','',content)
  visuals[hashlib.sha256(art.encode()).hexdigest()].add(row_by_path[path]['name'])
  el=ET.fromstring(content); assert el.tag.endswith('svg') and el.attrib['viewBox']=='0 0 128 128'
  assert not any(str(e.tag).endswith(('script','image','foreignObject')) or any('href' in k for k in e.attrib) for e in el.iter()),f
 collision=[x for x in visuals.values() if len(x)>1]
 assert not collision, 'Distinct names with identical visual composition: '+str(collision)
 tally=collections.Counter();idx=collections.defaultdict(set); core_count=0
 for pack in PACKS:
  for f in (root/'_source'/pack).glob('*.json'):
   d=load_json(f)
   if d.get('type') not in TYPES:continue
   assert d['img'] in paths,(pack,d['name']);core_count+=1
   idx[key(d,ns)].add(d['img']);tally[d['type']]+=1
 embedded=0
 for f in (root/'_source/sw-test-adventurers').glob('*.json'):
  d=load_json(f)
  if d.get('type')!='character':continue
  self_marker=d['prototypeToken']['flags'][ns]['tokenFlipSelf']
  assert self_marker['actorId']==d['_id']
  assert set(self_marker['faceIds'])=={f['id'] for f in d['prototypeToken']['flags']['tokenflip']['tokenfaces'] if f['actorId']==d['_id']}
  for i in d['items']:
   if i.get('type') not in TYPES:continue
   assert i['img'] in paths,(d['name'],i['name'])
   k=key(i,ns)
   if len(idx[k])==1:assert i['img'] in idx[k],(d['name'],i['name'])
   embedded+=1
 assert core_count==sum(tally.values())
 assert len(rows)==core_count+len(r['localOnly'])
 assert embedded==sum(r['embedded'].values())
 print(f'PASS {len(files)} independently loadable SVG files; {core_count} canonical abilities, {embedded} embedded copies, {len(r["groups"])} families; no generic placeholders.')
 print(f'{len(visuals)} distinct visual definitions (identical names may share artwork).')
 print('Canonical document counts:',dict(sorted(tally.items())))
 return r
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('stage',type=Path);args=ap.parse_args();verify(args.stage)
