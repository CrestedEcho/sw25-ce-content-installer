#!/usr/bin/env python3
"""Guard against broken IDs, cross-edition collisions and invalid equipment.

Run after all item generators, before packaging. With --baseline, every original
source document must retain its ID. The optional system checkout verifies native
item types against the current schema rather than assuming a particular edition.
"""
from pathlib import Path
import argparse, collections, json, math, re, unicodedata


def normalized(name):
    s = unicodedata.normalize('NFKD', str(name)).casefold().replace('+', ' plus ')
    return ''.join(c for c in s if c.isalnum())


def read_pack(root, pack):
    data = {}
    for f in sorted((root / '_source' / pack).glob('*.json')):
        d = json.loads(f.read_text(encoding='utf-8'))
        id_ = d['_id']
        assert re.fullmatch(r'[A-Za-z0-9]{16}', id_), f'Invalid document ID {f}: {id_}'
        assert id_ not in data, f'Duplicate document ID in {pack}: {id_}'
        data[id_] = d
    return data


def run(root, baseline=None, system=None):
    manifest = json.loads((root / 'module.json').read_text())
    packs = {p['name']: p for p in manifest['packs']}
    assert len(packs) == len(manifest['packs'])
    assert set(packs) == {p.name for p in (root / '_source').iterdir() if p.is_dir()}
    assert 'sw-legacy-equipment' in packs
    legacy = packs['sw-legacy-equipment']
    assert legacy['type'] == 'Item' and '2.0' in legacy['label'] and 'conversion' in legacy['label'].lower()
    groups = [g for g in manifest.get('packFolders', []) if legacy['name'] in g['packs']]
    assert len(groups) == 1 and groups[0]['packs'] == [legacy['name']], 'Legacy content must be in its own group'
    item_packs = ['sw-items', 'sw-resources', 'sw-monster-loot', 'sw-legacy-equipment']
    catalog = {p: read_pack(root, p) for p in item_packs}
    old = {p: read_pack(baseline, p) if baseline and (baseline / '_source' / p).is_dir() else {} for p in item_packs}
    if baseline:
        for p,d in old.items():
            assert not (set(d) - set(catalog[p])), f'Existing IDs lost from {p}'
    names25 = collections.defaultdict(list)
    for p in item_packs[:-1]:
        for d in catalog[p].values():
            if d['type'] != 'Item':
                names25[normalized(d['name'])].append((p,d['_id']))
    valid_types = {'weapon','armor','accessory','consumable','item','resource'}
    if system:
        valid_types &= set(json.loads((system / 'template.json').read_text())['Item']['types'])
    result = {}
    for p in item_packs:
        rows = catalog[p]; folders = {i for i,d in rows.items() if d['type']=='Item'}
        new = [d for i,d in rows.items() if i not in old[p] and d['type'] != 'Item'] if baseline or p==item_packs[-1] else []
        assert all(d.get('folder') is None or d['folder'] in folders for d in new), f'Bad folder in {p}'
        seen = set()
        for d in new:
            label = f'{p}/{d["name"]}'
            assert d['type'] in valid_types, f'Unexpected item type: {label}'
            assert d.get('name','').strip() and isinstance(d.get('system'),dict),label
            s = d['system']
            assert isinstance(s.get('description',''),str) and s.get('description','').strip(),f'Missing description: {label}'
            assert not s.get('equip'), f'Compendium item starts equipped: {label}'
            price = s.get('price')
            if price not in (None, ''):
                assert isinstance(price,(int,float)) and not isinstance(price,bool) and math.isfinite(price) and price>=0, f'Bad price: {label}: {price}'
            if d['type'] in {'weapon','armor'}:
                assert not s.get('rank') or s['rank'] in {'B','A','S','SS'},f'Bad rank: {label}'
            if d['type']=='weapon' and s.get('power') is not None:
                assert isinstance(s['power'],(int,float)) and 0<=s['power']<=100,f'Bad weapon power: {label}'
            if s.get('isMako'):
                assert d['type']=='consumable', f'Mako payment requires consumable: {label}'
                mp=s['makoPoints'];assert isinstance(mp['max'],int) and 0<mp['value']<=mp['max']<=20,label
            img = d.get('img','')
            assert img, f'Missing image: {label}'
            prefix = 'modules/'+manifest['id']+'/'
            if img.startswith(prefix):
                assert (root/img[len(prefix):]).is_file(),f'Missing image: {label}: {img}'
            if p==item_packs[-1]:
                n=normalized(d['name'])
                assert n not in seen, f'Duplicate legacy name: {label}'
                assert n not in names25, f'Legacy item duplicates canonical equipment: {label}'
                seen.add(n)
        result[p] = {'documents':sum(d['type']!='Item' for d in rows.values()),'new':len(new),'types':dict(collections.Counter(d['type'] for d in new))}
    print(json.dumps(result,indent=2)); print('PASS: item identities, pack separation, types, folders, prices, and image paths.')
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('root',type=Path);p.add_argument('--baseline',type=Path);p.add_argument('--system',type=Path);args=p.parse_args();run(args.root,args.baseline,args.system)
