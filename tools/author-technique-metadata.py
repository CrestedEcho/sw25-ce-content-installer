#!/usr/bin/env python3
"""Author CE technique metadata without editing the existing rules text or system fields.
Used for the compendium and a canonical runtime fallback for already-owned items.
A review of the native CE character effect paths is required before extending the allowlist.
All unsupported context-dependent mechanics remain explicitly manual.
"""
from pathlib import Path
import argparse, collections, json, re, html
ROOT=Path(__file__).resolve().parents[1]
PACK=ROOT/'_source/sw25-class-techniques'
A='system.attributes.'
E='system.effect.'
AB='system.abilities.'
DEF=A+'efppmod'; ACC=A+'efhitmod'; EVA=A+'efdodgemod'; DMG=A+'efdmod'
MAGDEF=A+'efmppmod'; CAST=A+'efmckall'; MGP=E+'allmgp'; FORT=E+'vitres'; WILL=E+'mndres'
def ch(*pairs): return [{'key':k,'value':v} for k,v in pairs if v!=0]
def rank(k,vs): return {r:ch((k,v)) for r,v in zip(('b','a','s','ss'),vs)}
def rank_instant(k,vs): return {r:{k:v} for r,v in zip(('b','a','s','ss'),vs)}
# Straight numeric effects only. A raw score uses efvaluemodify; a bonus uses efmodify.
ENH={
 'Beetleskin':ch((DEF,2)), 'Cat\'s Eyes':ch((ACC,1)), 'Gazelle Feet':ch((EVA,1)),
 'Bear Muscle':ch((AB+'str.efmodify',2)), 'Centaur Legs':ch((AB+'agi.efvaluemodify',6)),
 'Daemonfinger':ch((AB+'dex.efvaluemodify',6)), 'Giant Arms':ch((AB+'str.efvaluemodify',12)),
 'Sphinx Knowledge':ch((AB+'int.efvaluemodify',6)), 'Troll Vitals':ch((MAGDEF,4))
}
SONG={
 'Ambience':ch((ACC,-1)), 'Ballad':ch((EVA,-1)), 'Morale':ch((ACC,1)),
 'Break':ch((FORT,-1),(WILL,-1)), 'Resistance':ch((FORT,1),(WILL,1)),
 'Cacophony':ch((CAST,-1)), 'Trance':ch((CAST,1)),
 'Lazy':ch((E+'allsk',-1)),
}
ALCH={
 'Barkmail':rank(DEF,[1,2,4,8]), 'Crush Fang':rank(DMG,[-1,-2,-4,-10]),
 'Mirage Daze':rank(ACC,[0,-1,-2,-4]),'Paralyze Mist':rank(EVA,[0,-1,-2,-4]),
 'Vorpal Weapon':rank(DMG,[1,2,3,6])
}
TACT={
 'Flowing Fortunes II':ch((EVA,1)), 'Flowing Fortunes III':ch((EVA,2)),
 'Flowing Fortunes IV':ch((EVA,2)), 'Flowing Fortunes V':ch((EVA,4)),
 'Foresight I':ch((EVA,3)), 'Foresight II':ch((EVA,5)),
 'Ironclad Defense I':ch((DEF,1)), 'Ironclad Defense II: Solid Form':ch((DEF,2)),
 'Ironclad Defense III: Steel Armor':ch((DEF,3)), 'Ironclad Defense IV: Castle Armor':ch((DEF,3)),
 'Ironclad Defense V: Steel Citadel':ch((DEF,7)),
 'Surging Offense I':ch((DMG,1)), 'Surging Offense II: Raging Flame':ch((DMG,2)),
 'Surging Offense II: Whirlwind':ch((ACC,1)), 'Surging Offense III: Roaring Flame':ch((DMG,3)),
 'Surging Offense III: True Aim':ch((ACC,1),(DMG,1)), 'Surging Offense IV: Blaze':ch((DMG,3)),
 'Surging Offense IV: Radiant Strikes':ch((ACC,1),(DMG,1)), 'Surging Offense V: Hellfire':ch((DMG,6)),
 'Surging Offense V: Typhoon':ch((ACC,2),(DMG,2))
}
# Original adjudication guidance, not new rules text. Deliberately exclude generic
# damage/casting modifiers where the RAW bonus is element-, check-, attack-, section-,
# or trigger-specific.
GUIDE={
 'enhancearts': 'Confirm the technique-specific trigger and resolve its non-numeric or conditional behavior from the item description; no general modifier is implied.',
 'magicalsong': 'Confirm hearing, eligibility, required Rhythm, resistance and ongoing performance; adjudicate the remaining effect as described on the item.',
 'alchemytech':'Resolve the chosen material card rank, target eligibility, resistance and any special or conditional effect using the item description.',
 'tactics':'Confirm the stratagem line/rank or maneuver trigger and legal recipients; adjudicate the remaining effect from the item description.',
 'phasearea':'Verify the domain and eligible target under the Geomancer rules, then adjudicate the selected Qi expenditure and any special result.',
 'ridingtrick':'Verify the mount, its type and affected sections/passengers. This stunt changes mount-specific mechanics; apply under the stated mounted conditions.',
 'infusion':'Verify the Heritor ancestry, current form, prerequisite and applicable section. Apply the stated section-specific change, not a global actor modifier.',
 'essenceweave':'Confirm the target, prerequisite, rolled/capped HP cost as applicable, resistance and any attack-type or conditional effect described.',
 'barbarousskill':'Resolve the ancestry/section, selected skill rank, activation, resistance and any unique attack or state changes from the item description.'
}
MANUAL={
 'Antibody':'Apply the +4 only to Poison/Disease Fortitude or Willpower checks, never general resistance.',
 'Meditation':'Apply +4 only to Psychic Willpower checks.',
 'Strong Blood':'Reduce only Fire and Water/Ice damage by 5; do not grant universal damage reduction.',
 'Animal Shape':'Handle transformation and equipment restrictions without replacing the base actor.',
 'Dragon Tail':'Confirm whether the actor already has a tail and choose the appropriate tail-only modifier/weapon.',
 'Fenrir\'s Bite':'Use the bite weapon and Enhancer attack base once per round as appropriate.',
 'Balloon Seed Shot':'Resolve the thrown weapon attack using the specified Enhancer check once per round.',
 'Fire Breath':'The activation enables a separate major-action breath attack; do not deal damage merely by activating it.',
 'Healthy Body':'Select exactly one eligible Poison, Disease or Psychic effect; exclude Curse+Psychic.',
 'Owl Sight':'Track darkvision as a temporary condition; changes in token sight are GM-controlled.',
 'Rabbit Ears':'Apply the stated modifier only to the two named checks.',
 'Jii Prophecy':'Apply only the specific Danger Sense modifier and resolve foreknowledge manually.',
 'Chameleon Camouflage':'Resolve concealment/range and the Hide bonus manually; do not change token visibility automatically.',
 'Chic Chick':'Track jump and falling modifiers; do not add flight or universal defense.',
 'Wide Wings':'Track flight and the appropriate flying speed, not ground movement.',
 'Scale Leggings':'Apply water movement and breathing constraints as stated.',
 'Strider Walk':'Resolve eligible surface movement and Full Move restriction.',
 'Kraken Stability':'Adjudicate throw/prone immunity and ground-contact conditions.',
 'Sphinx Knowledge':'For fixed-value NPCs/monsters, apply the appropriate fixed-value Magic Power or other intelligence-based adjustment manually.',
 'Centaur Legs':'For fixed-value NPCs/monsters, verify the stated Initiative and Evasion adjustment rather than assuming raw ability scores exist.',
 'Daemonfinger':'For fixed-value NPCs/monsters, verify the fixed Accuracy adjustment manually.',
 'Giant Arms':'For fixed-value NPCs/monsters, verify the fixed damage adjustment manually.',
 'Dance':'Check the Grappler-specific exception before applying accuracy/evasion penalties.',
 'Reduction':'Apply only to spell MP costs, respecting minimum and metamagic ordering; not a global MP reduction.',
 'Elements':'Choose the eligible damage type and apply only to that type.',
 'Requiem':'Confirm Undead eligibility; avoid an unconditional blanket penalty.',
 'Lullaby':'Resolve sleep/drowsiness conditions and duration; do not silently alter unrelated status effects.',
 'Early Bird':'Compare the relevant effect success value when awakening magical sleep.',
 'Armorust':'Apply the selected rank penalty with a floor of zero Defense; do not let Defense become negative.',
 'Critical Ray':'Apply the rank-based bonus to the qualifying physical weapon power-table roll and consume when appropriate.',
 'Poison Needle':'Track the rank-based Poison damage at the caster’s turn end; do not apply universal damage.',
 'Mana Sprout':'Track temporary MP separately from the permanent pool, consuming temporary points and discarding leftovers when it expires.',
 'Encyclopedia':'Apply only to the next eligible Monster Knowledge check and consume then.',
 'Initiative Boost':'Apply only to the appropriate initiative check in the eligible phase.',
 'Lean Force':'Apply rank-dependent bonus only to magic damage, never magical healing.',
 'Manadown':'Apply rank-dependent penalty only to dealt magic damage, not generic magic power or healing.',
 'Bind Ability':'Limit the penalty to eligible unique skills; do not reduce resistance or monster base checks.',
 'Dispel Needle':'Select only removable technique/song/evocation/unique-skill effects, not spell/item effects.',
 'Combine Materials':'Resolve the allowed rank conversion and card quantities before paying for the next evocation.',
 'Instant Weapon':'Create/choose the specified temporary weapon separately; do not edit permanent owned equipment.',
 'Flowing Fortunes I':'Bonus is consumed by the first Evasion check, rather than persisting for all checks in the round.',
 'Great Challenge':'Handle target choice, forced attack behavior and legal stratagem conditions manually.',
 'Godspeed Stance':'Apply both normal and Limited Move changes in their correct context.',
 'Finding Flaws':'Apply the extra damage only against detected qualifying weak points.',
 'Injury Assessment':'Trigger the bonus recovery only on eligible recovery events.',
 'Hymn of the Brave':'Connect the stratagem to the selected spellsong and its legal targets.',
 'Careful Guard I':'Damage reduction excludes Poison, Disease and Curse; adjudicate per damage instance.',
 'Careful Guard II':'Damage reduction excludes Poison, Disease and Curse; adjudicate per damage instance.',
 'Ironclad Defense V: Giant Wall':'Damage reduction excludes Poison, Disease and Curse; adjudicate per damage instance.',
 'Concentration I':'Apply only to the next qualifying single spellcasting check and consume.',
 'Concentration II':'Apply only to the next qualifying single spellcasting check and consume.',
 'Efficiency I':'Choose damage or healing and apply only to one qualifying spell target.',
 'Efficiency II':'Choose damage or healing and apply only to one qualifying spell target.',
 'Strategic Ingenuity':'Choose the alternative Tactician plus Intelligence initiative basis in the initiative roll.',
 'Sweeping Victory':'Confirm the qualifying defeat occurred before granting Edge.',
 'Solid Line':'Confirm the requisite healing event occurred before granting Edge.',
 'Earthly Domain: Quicksand':'Choose the Qi amount and account for the tiered movement and evasion restrictions.',
 'Earthly Domain: Mirage':'Select the permitted damage type; apply reduction only against it.',
 'Earthly Domain: Mountain Rapture':'Confirm the specific HP/unconscious state and resolve awakening and recovery.',
 'Earthly Domain: Cursed Snake Eyes':'Resolve the trigger on qualifying double-one rolls in range.',
 'Heavenly Domain: Karma':'Apply feedback damage only after the specified dealt-damage trigger.',
 'Heavenly Domain: Guiding Winds':'Apply accuracy only to ranged attacks, not melee.',
 'Heavenly Domain: Wrath of Tenma':'Increase only dealt magic damage (not healing) by Qi spent.',
 'Spirit Domain: Terror':'Reduce qualifying damage from this target specifically to the Geomancer.',
 'Spirit Domain: Sundered Soul':'Apply the Qi-based penalty only to HP/MP recovery events.',
 'Spirit Domain: Determination':'Choose the valid effect and compare the Qi-derived success value.',
 'Spirit Domain: Mana Siphon':'Use the selected Qi amount to reduce Magic Power only, not a broad skill modifier.',
 'Dark Life':'Apply the optional HP cost after seeing the specified eligible roll; do not automatically modify every resistance/evasion check.',
 'Dark Magic Techniques':'Apply the optional HP cost after the eligible roll and preserve the Death Check exclusion.',
 'Mind Binding Technique I':'Check non-overlap with higher Mind Binding tiers and the separate Binding Technique Enhancement before applying.',
 'Mind Binding Technique II':'Apply the penalty only to qualifying active opposed checks and avoid overlapping other Mind Binding tiers.',
 'Mind Binding Technique III':'Apply the correct action-check-only penalty and avoid overlapping other Mind Binding tiers.',
 'Mass Looting':'Handle the qualifying always-obtained low-price loot manually; the plain Loot roll does not allocate loot.',
 'Spectral Protective Circle':'Apply the special reduction for the creature classifications in the item description, not a universally larger modifier.',
 'Type Infusion: Roar':'Apply the weapon attack type/magical conversion only to qualifying attacks during the effect.',
 'Type Infusion: Tear':'Apply the weapon attack type/magical conversion only to qualifying attacks during the effect.',
 'Attack Obstruction':'Verify each selected recipient is a mounted jockey or passenger and remove when that recipient dismounts.',
 'Improved Attack Obstruction':'Verify only the incremental +1 is applied in addition to the prerequisite, not +2 twice.',
 'Elevated Attack':'Verify the actor is mounted; the damage bonus applies to the jockey’s physical attacks.',
 'Improved Elevated Attack':'Apply the incremental +1 over the prerequisite, never the cumulative value twice.',
 'Greater Elevated Attack':'Apply the incremental +2 over both prerequisites, never the cumulative value twice.',
}
def native_duration(s):
 t=s.get('time') or ''
 if ' / ' in t or 'Instant/' in t or 'Instant /' in t or ('Instant' in t and t.strip()!='Instant'): return None
 m=re.search(r'\((\d+) rounds?\)',t)
 if m:return {'rounds':int(m.group(1))}
 m=re.fullmatch(r'(\d+)\s*(seconds?|minutes?|hours?|days?)',t.strip(),flags=re.I)
 if m:return {'seconds':int(m.group(1))*({'s':1,'m':60,'h':3600,'d':86400}[m.group(2)[0].lower()])}
 return None
def target_max(s):
 t=s.get('target') or ''
 m=re.fullmatch(r'\s*(\d+)\s+characters?\s*',t,flags=re.I)
 return int(m.group(1)) if m else None
def metadata(d):
 t,n,s=d['type'],d['name'],d['system']; flags=d['flags']['sw25-ce']
 selftarget=t=='enhancearts' or s.get('target','').lower()=='caster' or (t=='tactics' and s.get('type')=='camp')
 r={'version':1,'target':'self' if selftarget else 'selected'}
 duration=native_duration(s)
 if t=='magicalsong' and s.get('type')=='song': duration={'sustained':True}
 if t=='tactics' and (n in TACT or 'For 10 seconds (1 round)' in s.get('description','')): duration={'rounds':1}
 if duration:r['duration']=duration
 if target_max(s):r['targetMax']=target_max(s)
 if n in ENH and t=='enhancearts':r['changes']=ENH[n]
 if n in SONG and t=='magicalsong':r['changes']=SONG[n]
 if n in ALCH and t=='alchemytech':r['rankChanges']=ALCH[n]
 if n in TACT and t=='tactics':r['changes']=TACT[n]
 if t=='enhancearts' and n=='Recovery':r.update(instant={'healPerClass':'Enhancer'},oncePerRound=True)
 if t=='alchemytech' and n=='Heal Spray':r['rankInstant']=rank_instant('hp',[3,10,20,50])
 if t=='alchemytech' and n=='Vivid Liquid':r['rankInstant']=rank_instant('mp',[0,3,10,20])
 if t=='phasearea' and n=='Earthly Domain: Healing Earth': r.update(instant={'hpPerQi':2},daily=True)
 if t=='phasearea' and n=='Spirit Domain: Refresh':r.update(instant={'mpPerQi':1,'mpCapFraction':0.5},daily=True)
 if t=='phasearea' and n in ('Heavenly Domain: Descending Thunder','Spirit Domain: Dream Eater'):r.update(instant={'damagePerQi':2})
 if t=='phasearea' and n=='Heavenly Domain: Mana Break':r.update(instant={'mpPerQi':-2})
 if t=='phasearea' and n=='Earthly Domain: Sand Shield':r.update(qiChanges=[{'key':DEF,'perQi':2}])
 if t=='phasearea' and n=='Spirit Domain: Mana Siphon':r.update(qiChanges=[{'key':MGP,'perQi':-1}])
 if t=='ridingtrick' and n in ('Attack Obstruction','Improved Attack Obstruction','Elevated Attack','Improved Elevated Attack','Greater Elevated Attack'):
  r.update(duration={'condition':'mounted'},changes=ch((EVA,1)) if 'Obstruction' in n else ch((DMG,2 if n=='Greater Elevated Attack' else 1)))
  if 'Elevated Attack' in n:r['target']='self'
 if t=='essenceweave' and n=='Mind Binding Technique I':r.update(changes=ch((EVA,-1)),stackGroup='mind-binding')
 # Include only numerically safe, unconditional effects. Mark other components explicitly.
 if n in MANUAL:r['manual']=MANUAL[n]
 elif not any(k in r for k in ('changes','rankChanges','rankInstant','instant','qiChanges','powerResult')):
  r['manual']=GUIDE[t]
 # All Geomancer application requires eligible randomly determined targets; rank/resist
 # decisions must stay with GM; a manual reminder does not replace a verified numeric effect.
 if t=='phasearea' and 'manual' not in r:
  r['manual']='Confirm the eligible target under the current domain rules before applying. Qi and the numeric result are calculated separately.'
 if t=='tactics' and n in TACT and s.get('type')=='drum':
  r['stackGroup']='stratagem'
  r['manual']='Confirm eligible recipients and legal current stratagem/rank; do not stack conflicting stratagems.'
 if t=='magicalsong' and s.get('type')=='song' and 'manual' not in r:
  r['manual']='Confirm range, listener eligibility and resistance; effects last only while the song is sustained.'
 if t=='alchemytech' and n in ALCH:
  r['manual']='Verify chosen action, target and resistance; if resistance shortens the effect, use the resulting duration.'
 if t=='magicalsong' and s.get('type')=='final':
  limits={'Spring Breeze':1,"Winter's Chill":1,'Summer Vitality':1,'Autumn Harvest':1,"Beast's Roar":3,'Breath of the Meadows':3,'Banquet of Flowers':3,'Screaming Snake-Pit Symphony':3,'Dance of the Fire Dragon':5,'Roar of the Water Dragon':5,'Bright Sunshine':5,'Blue Moon Light':5}
  if n in limits:r['targetMax']=limits[n]
  rates={'Spring Breeze':10,"Winter's Chill":10,'Summer Vitality':20,'Autumn Harvest':0,"Beast's Roar":20,'Breath of the Meadows':30,'Banquet of Flowers':10,'Screaming Snake-Pit Symphony':20,'Dance of the Fire Dragon':30,'Roar of the Water Dragon':30,'Bright Sunshine':40,'Blue Moon Light':20}
  hp_names={'Summer Vitality','Breath of the Meadows','Bright Sunshine'}
  mp_names={'Autumn Harvest','Banquet of Flowers','Blue Moon Light'}
  if n in rates:
   mode='hp' if n in hp_names else 'mp' if n in mp_names else 'magicDamage'
   r.update(powerResult=mode,powerRate=rates[n],critical=10 if mode=='magicDamage' else 13,checkRequired=True)
  r['manual']='Confirm recipients and resistance; apply only the proper resisted/unresisted result.'
  if n in hp_names:r['manual']='Confirm eligible living recipients; healing limits are per recipient ('+('once per day' if n=='Bright Sunshine' else 'once per hour')+'). Do not heal excluded creature categories.'
  if n in mp_names:r['manual']='Confirm eligible recipients and once-per-recipient-per-day limit. Do not restore MP of excluded categories.'
 return r
def run():
 ap=argparse.ArgumentParser()
 ap.add_argument('--write',action='store_true');ap.add_argument('--registry',type=Path);args=ap.parse_args()
 registry={};counts=collections.Counter();numeric=collections.Counter()
 for f in sorted(PACK.glob('*.json')):
  d=json.loads(f.read_text())
  if d.get('type') not in GUIDE or not d.get('system'):continue
  flags=d['flags']['sw25-ce'];s=flags['slug'];key=d['type']+':'+s
  if key in registry:raise ValueError(key)
  m=metadata(d);registry[key]=m;counts[d['type']]+=1
  if any(k in m for k in ['changes','rankChanges','rankInstant','instant','qiChanges','powerResult']):numeric[d['type']]+=1
  if args.write:
   # Preserve all unrelated data and existing formatting conventions.
   before=d.copy();flags['technique']=m
   f.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
  else:
   if flags.get('technique')!=m:raise ValueError(str(f)+': different authored metadata, use --write')
 if len(registry)!=308:raise ValueError(f'Expected 308 technique items, found {len(registry)}')
 if args.registry:args.registry.write_text(json.dumps(dict(sorted(registry.items())),ensure_ascii=False,indent=2)+'\n')
 print('Class metadata coverage:',dict(counts))
 print('Verified numerical metadata:',dict(numeric),'total',sum(numeric.values()))
if __name__=='__main__':run()
