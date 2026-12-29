"""Verified numeric effects from the user's licensed local reference.
No reference passages included. Update only these canonical fields and fixture copies.
"""
import json
from pathlib import Path
import re
ROOT=Path(__file__).resolve().parents[2]
D={
'dark-mist':(1,False,{'evasion':-2},'MA p.89',''),
'counter-magic':(18,True,{'willpower':2},'MA p.89',''),
'fanaticism':(18,True,{'accuracy':2,'evasion':-2},'MA p.89',''),
'vitality':(18,True,{'fortitude':2},'MA p.79',''),
'earth-shield':(18,True,{'defense':2},'MA p.90',''),
'mist-hide':(1,True,{'evasion':2},'MA p.142',''),
'shadow-body':(6,True,{'evasion':1},'MA p.128',''),
'divine-furusil/cold-rain':(1,False,{'evasion':-1},'MA p.118','Only on failed resistance.'),
'chilling-breath':(1,False,{'accuracy':-2,'evasion':-2},'ML p.24','Only on failed Fortitude resistance.'),
'daemons-scream':(18,False,{'fortitude':-2,'willpower':-2},'ML p.42','Resisted duration is one round.'),
'divine-grendal/signature-torch':(6,False,{'evasion':-2},'MA p.111','Lighting and visibility adjudicated manually.'),
'auto-guard':(1,True,{'evasion':1,'defense':1},'MA p.128','Alternate mount/jockey recipient and section eligibility require GM adjudication.'),
'auto-guard-ii':(1,True,{'evasion':2,'defense':2},'MA p.132','Alternate mount/jockey recipient and section eligibility require GM adjudication.'),
'blood-mist':(1,False,{'accuracy':-2,'evasion':-2},'ML p.41',''),
'targeting-sight':(1,True,{'accuracy':1},'MA p.127','Caster only.'),
'stun':(1,False,{},'MA p.149','Next Evasion fails, then remove this effect; one check across all sections. Attack card handles consumption; other Evasion routes may require manual removal.'),
'poisonous-attacker':(1,True,{},'ML p.25','Manual: qualifying physical attack gains +5 damage and Poison-type magic weapon conversion. Generic Damage modifier would incorrectly affect other attacks.'),
}
def patch(d):
    f=d.get('flags',{}).get('sw25-ce',{})
    slug=f.get('slug')
    if d.get('type')!='spell' or slug not in D: return False
    rounds,buff,changes,source,note=D[slug]
    st=dict(id='stun' if slug=='stun' else '',label=d['name'],rounds=rounds,review=slug in {'stun','poisonous-attacker','auto-guard','auto-guard-ii','divine-grendal/signature-torch'},note=f'Verified: {source}. {note}'.strip(),description=note or '',buff=buff,changes=[dict(key=k,value=v) for k,v in changes.items()])
    old=d['system'].get('status')
    d['system']['status']=st
    f['effectAudit']={'source':source,'mode':'numeric' if changes else 'manual-marker'}
    if slug=='stun': f['effectAudit']['castingCheckBonus']=2
    return old!=st
n=0
for p in (ROOT/'_source/sw-spells').glob('*.json'):
    d=json.loads(p.read_text())
    if patch(d):
        p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
        n+=1
m=0
for p in (ROOT/'_source/sw-test-adventurers').glob('*.json'):
    # Preserve the fixture's original formatting and untouched item records.
    lines=p.read_text().splitlines(keepends=True)
    dirty=False
    for i,line in enumerate(lines):
        if not line.startswith('    {"_id"'):continue
        item=json.loads(line.strip().rstrip(','))
        if patch(item):
            lines[i]='    '+json.dumps(item,ensure_ascii=False,separators=(',',':'))+(',' if line.rstrip().endswith(',') else '')+'\n'
            dirty=True;m+=1
    if dirty:p.write_text(''.join(lines))
print(f'{n} canonical spell effects and {m} fixture copies updated')
