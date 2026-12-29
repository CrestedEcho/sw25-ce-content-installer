#!/usr/bin/env python3
"""Rebuild god journal lore/portrait presentation while keeping existing document IDs.

The compact deities.tsv includes new paraphrases and source-directed image prompts,
not book extracts. The images are actual separate imagegen illustrations.
"""
from pathlib import Path
import json,re,hashlib,html,copy,subprocess,collections,sys
from PIL import Image
ROOT=Path(__file__).resolve().parents[2]; PACK=ROOT/'_source/sw-gods'
ART=ROOT/'assets/sw25-content/gods'; MODULE='sw25-compendium'; SYSTEM='sw25-ce'
ROWS={a[0]:a[1:] for a in (line.strip().split('|') for line in (Path(__file__).parent/'deities.tsv').read_text().splitlines() if line.strip())}
def uid(s):return hashlib.sha256(('sw25-gods-qc:'+s).encode()).hexdigest()[:16]
def esc(s):return html.escape(str(s))
def dump(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
def norm(s):return re.sub(r'[^a-z0-9]','',s.lower())
def page_id(doc):return uid(doc['_id']+':art')
# Source-directed extra doctrine and social detail. These are paraphrases, not quotes.
DETAIL={
'adeni':('Clean woven fabric protects dignity and health. Repair what is torn, shelter those who have lost their homes, and never neglect the sick.','Medical workers, household attendants, weavers, and people who tend others.','Healing, weaving, shelter, order'),
'asteria':('Freedom is valuable when coupled with responsibility. Preserve nature, cultivate beauty and music, and resist threats to the natural world.','Elves in particular, along with Meria, Lykans, artists and those who live close to nature.','Fairies, nature, freedom, beauty, song'),
'aurmata':('Courage is for the defense of others, not personal glory. The strong must remember the people whose lives are at stake.','Kingsguard, frontier soldiers, and defenders of vulnerable communities.','Defense, duty, Magitech armor'),
'dalion':('Accept nature as both giver and taker. Treat forests as living communities, and give back to the land that sustains you.','Meria, elves, humans, and forest-dwelling communities.','Trees, forests, nature, abundance'),
'dalkhrem':('Strength determines status in this faith. A worthy opponent should be confronted openly; deception against the weak is despised.','Barbarous warriors and followers who embrace self-assertion through raw power.','War, strength, destruction, liberation'),
'dovruk':('One doctrine seeks courage, relief and insight through drink. The more secretive, cruel doctrine uses intoxication and dependence to subjugate others.','Giants, Youma, other Barbarous, and clandestine Humanoid cults; distinct teachings often reflect social rank.','Alcohol, intoxication, ecstasy, manipulation'),
'dreven':('Do not assume the Shallow Abyss is safe. Discover creative methods against it, share findings, and persist even in hopeless conditions.','Dhampirs, Dark Trolls, Diablos, Drakes, and others who seek to destroy Shallow Abysses.','Abyss hunting, ingenuity, perseverance'),
'eiryak':('The sea is a field of competition; this faith glorifies taking what one desires by strength and wandering in search of new opportunities.','Seafaring Barbarous, raiders, and others who glorify maritime predation.','Seas, predation, raiding, wandering'),
'eve':('Maintain discipline, prepare for threats before they emerge, and protect the world from Daemons rather than letting abuses go unnoticed.','Wall Guardians, guards, soldiers, humans, Tiens and dwarves.','Abyss defense, discipline, protection'),
'furusil':('Never let oppression or stagnation choke the life of a community. Change can replenish as rain does, and the spirit should move freely like wind.','Elves, humans, Meria, Lykans, farmers, and opponents of tyranny.','Wind, rain, storms, fertility, liberation'),
'gamel':('Money should circulate through fair exchange instead of being hoarded. Responsible spending and equitable dealings sustain society.','Humans especially, as well as dwarven artisans, Lildraken merchants and businesspeople.','Money, exchange, commerce, fortune'),
'grendal':('Refine your craft and your own spirit through work and struggle. Fire is both destructive and life-restoring. Protect the hearth and forge.','Dwarves, artisans, warriors, and some Barbarous drawn to strength or destruction.','Fire, forge, craftsmanship, warfare, renewal'),
'gurvazo':('Preparation and clever design defeat brute force. Followers may value control through fear and suffering rather than open battle.','Barbarous magicians and plotters, with some Humanoid devotees of intrigue.','Traps, planning, control, cunning'),
'harula':('Guide those who have lost their way. Encourage atonement and rehabilitation instead of immediately condemning people for mistakes.','Travelers, merchants, adventurers, and people who guide the vulnerable; humans, Tiens, elves and Lykans.','Guidance, forgiveness, stars, travel'),
'kaggu':('Let action demonstrate conviction. Channel elemental force with decisive martial purpose, protecting allies without needless recklessness.','Martial devotees of the First Sword; imagery may use human, elf or dwarf form.','Martial arts, elements, fairies, guardianship'),
'kilhia':('Gather knowledge, share it, and think beyond momentary impulses. Do not choose force merely because reflection is difficult.','Scholars, teachers, researchers, and those who value broad learning.','Wisdom, knowledge, reflection, learning'),
'laris':('The sects prize individual freedom over imposed religious restraint, including acts other faiths consider forbidden. This makes doctrine and imagery markedly varied.','Especially Daemons, alongside heretical and secretive Raxian followers; beliefs and practices differ widely.','Taboo magic, madness, freedom, rebellion'),
'lyphos':('Seek cooperation, social stability and reconciliation. Protect community and order; distrust destructive forces that threaten the world.','Widespread among humanoid settlements and all humanoid ancestries capable of worship.','Harmony, civilization, community, order'),
'meigal':('Subvert accepted systems of wealth and status through trickery and manipulation. This is opposed by those who defend fair business.','Fraudsters and people who profit from destabilizing expected rules of exchange.','Fraud, disorder, commerce, deception'),
'miritsa':('Offer healing and mercy to the suffering, and defend the vulnerable with force when necessary. Her compassion and vengeance are two sides of the same duty.','Many ancestries, especially humans. The book describes women as the only people who hear her voice and become priests; access to temples for adult men varies by temple.','Love, healing, compassion, protection, vengeance'),
'mirtabar':('Hidden valuables and knowledge should be brought into the open. Cultivate skill, curiosity, discernment and exploration.','Adventurers, thieves, scholars, archaeologists, and researchers.','Discovery, dexterity, knowledge, secrets'),
'myles':('Preparing food and making art can bring joy to others. Cultivate care, effort, artistry and generosity in the things you create.','Cooks, gourmets, brewers, producers, artisans and artists; dwarves, Lildrakens and some Kobolds.','Cooking, food, artistry, sustenance'),
'nivaceps':('The cult pursues superiority by elevating itself and those it favors while oppressing those it deems inferior. Its practices are cruel and self-serving.','Nosferatu, violent Barbarous, and rare Humanoid devotees who exalt power and privilege.','Tyranny, superiority, blood, domination'),
'paro':('Gather and examine information before sharing it. Deliver what matters promptly, impartially and accurately, even when the news is unwelcome.','Messengers, postal workers, counselors, advisors, and leaders who rely on reliable records.','Messages, information, accuracy, communication'),
'sadur':('Travel freely, respect strangers and seek the unexplored. The road is a path toward discovery and independence, not possession.','Wanderers, travelers, merchants, and free people of many ancestries; shrines appear in natural places.','Travel, freedom, wanderers, chivalry'),
'sien':('Be gentle with the wounded, exhausted and lost. Rest and forgiveness can end conflicts where violence cannot.','Humans, elves, Lykans, Nightmares, caretakers, travelers and those who seek sanctuary.','Moon, night, mercy, rest, forgiveness'),
'strasford':('Build a path between the familiar and the unknown. Technology and determined invention make distant people and ideas accessible.','Most prominent in Kingsfall and the Kingslay Republic; engineers, travelers and railroad workers.','Railways, invention, progress, connection'),
'tidan':('Stand for impartial judgment, productive life and the clarity of daylight. Protect the living against the undead.','Farmers, producers, judges, guards and people who associate sunlight with justice.','Sun, judgment, agriculture, protection'),
'zeides':('This faith rejects the natural process of reincarnation and embraces immortality, beauty, and secrecy. It seeks to protect a chosen eternal existence.','Undead and followers attracted by eternal beauty or immunity from natural death.','Immortality, undeath, beauty, secrecy'),
'zoras-valles':('Disaster and adversity can arrive regardless of virtue. The twin cult teaches surviving and overcoming calamity, often at the expense of sympathy.','Intelligent Upper Barbarous and other followers drawn to the power of natural calamities.','Natural disasters, earth, storms, tribulation'),
'elpuce':('Hold onto hope and act toward the future you wish to create. Accept that choices shape later events.','The Arcane Relic account associates her with sailors and the hope of future voyages; identity and other details remain mysterious.','Time, future, hope, spinning'),
'zaargias':('Legacy lore presents death as liberation of souls and glorifies killing. This is a dangerous fictional cult, not a verified current Priest rules package.','Rare and clandestine, especially among some Barbarous in 2.0 lore.','Death, separation of soul and body, killing'),
'yuliskaroa':('Legacy lore celebrates victory in battle and daily endeavor, bravery and discipline, with a faith that declined over time.','Historically warriors, duelists, strategists and anyone dedicated to prevailing; 2.0 source only.','Victory, strategy, courage'),
'tycheloko':('Public doctrine asks mentors to recognize talents, offer training and guide younger people toward meaningful accomplishments. Consult the supplement separately for GM-only lore.','Educators, mentors, and those who seek and train promising heroes.','Heroes, guidance, talent, mentorship'),
'aznareps':('Aznareps seeks the ruin of this bubble world by cultivating jealousy, hatred and despair. Its special pact rules belong to the local Returned from Death campaign.','Monochromatica residents who make bargains with local deities, not a standard Raxian Priest tradition.','Despair, discord, dark flame, destruction'),
'ethirael':('Dreams offer glimpses of the past and future; a contracted character may receive perceptions through the Dreaming Goddess. Consult Pact Blessing rules rather than ordinary divine spellcasting.','Monochromatica residents, dream interpreters, and those seeking hidden truth.','Dreams, revelation, past, present, future'),
'tirkat':('Respect the thresholds separating concepts and lands. Those able to travel beyond them may be guided; reckless trespassers risk being caught.','Monochromatica researchers, explorers, inventors and pact bearers.','Boundaries, thresholds, exploration, discovery'),
'neraingatos':('The rhythm of the goddess makes time flow; legends tell of feasts during which she pauses time. Her contracted characters use unique campaign rules with significant consequences.','Monochromatica residents and those making local divine pacts.','Time, dance, rhythm, temporal suspension'),
'medoro':('Capricious and ever changing, Medoro causes disturbances and appears in countless forms. Pact bearers receive a local transformation blessing.','Monochromatica residents and those attracted to change or playfulness.','Chaos, transformation, shapeshifting, play'),
'ryujin':('Those following Nigimitama pacify the divine spirit for harmony; those following Aramitama harness its wild power. Their conflicting beliefs once split the same deity. Local shrine practices and spiritual magic are setting-specific.','The Ryūgai Archipelago: Humanoids honor Nigimitama, Oni honor Aramitama; Fugeki and Kannagi practice different forms of local religious service.','Dragon soul, land, peace, purification, calamity'),
'sacaros':('Legacy lore values conviviality, welcoming strangers, feeding the needy, and resolving disagreements through good company rather than violence.','Hosts, entertainers, travelers, merchants and those who seek joy and fortune; a contrasting ideal to Dovruk.','Drinking, hospitality, joy, fortune'),
}
ALIASES={
'lyphos':['Raikō No Ō-kami (Great God of Ceremonial Radiance)'],
'tidan':['Teitan No Ō-mekami (Great Goddess of Dawn)'],
'sien':['Shiin No Ō-kami (Great God of Silent Shadows)'],
'kilhia':['Kiruhia No Ō-kami (Great God of Sacred Wisdom)'],
'dovruk':['Dovrok (campaign spelling)','Dovruk, God of Drunker Ecstasy (translation variant)'],
'laris':['God of Madness'],
'miritsa':['Goddess of Love and Hate (translation variant)'],
'zoras-valles':['Zoras and Valles (the twin figures of one paired deity)'],
'furusil':['Fulsil (translation spelling, Constellation of Colonies Cyrecode)'],
'ryujin':['Great Divine Dragon Soul','Dragon Divine Spirit Nigimitama (peaceful aspect)','Dragon Divine Spirit Aramitama (wild aspect)'],
'tycheloko':['God Who Guides Heroes','Tycheroko (translation spelling in spell description)'],
}
REGIONAL={'lyphos','tidan','sien','kilhia'}
EXTRA={
 'elpuce':('Elpuce','Goddess of Spinning','ancient','first','A spinning wheel; later depictions may resemble gears (2.0 iconography).','canon-lore-only'),
 'zaargias':('Zaargias','God of Death','ancient','second','Two crossed scythes (2.0).','legacy-reference'),
 'yuliskaroa':('Yuliskaroa','Goddess of Victory','ancient','third','A four-bladed windmill (2.0).','legacy-reference'),
 'sacaros':('Sacaros','God of Drinking','major','first','A bunch of grapes (2.0).','legacy-reference'),
 'tycheloko':('Tycheloko','God Who Guides Heroes','major','public-tradition','Winged lantern, often paired with a raptor’s talons; the owl carries a lantern.','canon-supplement'),
 'aznareps':('Aznareps','Root of Despair','major-equivalent','local','No standard Raxian holy symbol established; ancient legend depicts an eight-winged serpent within dark flame.','campaign-local'),
 'ethirael':('Ethirael','Dreaming Goddess','major-equivalent','local','No standard Raxian holy symbol established; the sacred appearance is a sleeping, luminous jellyfish head.','campaign-local'),
 'tirkat':('Tirkat','Keeper of the Boundaries','major-equivalent','local','No standard Raxian holy symbol established; red spider body and boundary webs are sacred imagery.','campaign-local'),
 'neraingatos':('Neraingatos','Daughter of Time','major-equivalent','local','No standard Raxian holy symbol established; a white dancing goddess with gold mist is described.','campaign-local'),
 'medoro':('Medoro','Formless Chaos','major-equivalent','local','No standard Raxian holy symbol established; genuine form is unknown.','campaign-local'),
 'ryujin':('Ryūjin','Great Divine Dragon Soul','unspecified','local','Nature shrines enshrine objects such as ancient trees and stones; the dragon body is the archipelago.','campaign-local'),
}
def generate():
  files={}; folders={}
  for f in PACK.glob('*.json'):
    doc=json.loads(f.read_text());s=doc.get('flags',{}).get(SYSTEM,{}).get('data',{}).get('slug')
    if s:files[s]=(f,doc)
    elif doc.get('type')=='JournalEntry':folders[doc['name']]=doc['_id']
  template=copy.deepcopy(files['lyphos'][1])
  legacyfolder=uid('folder:legacy')
  legacydoc=copy.deepcopy(json.loads(next(PACK.glob('Ancient_Gods_*.json')).read_text()))
  legacydoc.update(_id=legacyfolder,name='Legacy deity references (SW2.0)',sort=400000,_key='!folders!'+legacyfolder)
  legacydoc['flags']={SYSTEM:{'path':'/Legacy deity references (SW2.0)'}};dump(PACK/f'Legacy_Deity_References_{legacyfolder}.json',legacydoc)
  localfolder=uid('folder:campaign-local');ld=copy.deepcopy(legacydoc);ld.update(_id=localfolder,name='Campaign and Bubble World deities',sort=500000,_key='!folders!'+localfolder);ld['flags']={SYSTEM:{'path':'/Campaign and Bubble World deities'}};dump(PACK/f'Campaign_Deities_{localfolder}.json',ld)
  for slug,(name,title,rank,sword,symbol,status) in EXTRA.items():
    if slug not in files:
      d=copy.deepcopy(template); d['_id']=uid('journal:'+slug);d['name']=name;d['_key']='!journal!'+d['_id']
      d['folder']=legacyfolder if status=='legacy-reference' else localfolder if status=='campaign-local' else folders['Major Gods'] if rank=='major' else folders['Ancient Gods']
      d['flags']={SYSTEM:{'slug':slug,'rank':rank,'data':{'slug':slug,'name':name,'title':title,'rank':rank,'sword':sword,'domain':title,'holySymbol':symbol,'specialSpells':[]}}}
      pg=d['pages'][0];pg['_id']=uid('page:'+slug);pg['name']=name;pg['_key']='!journal.pages!'+d['_id']+'.'+pg['_id'];d['pages']=[pg]
      files[slug]=(PACK/f'{name}_{d["_id"]}.json',d)
  tree=subprocess.check_output(['git','-C',str(ROOT),'ls-tree','--name-only','HEAD:_source/sw-spells'],text=True).splitlines()
  i=collections.defaultdict(list)
  for f in tree:
    n,sid=f[:-5].rsplit('_',1);i[norm(n)].append(sid)
  for slug,(f,d) in files.items():
    src,lore,prompt=ROWS[slug];doctrine,followers,domains=DETAIL[slug];meta=d['flags'][SYSTEM]['data']
    state=EXTRA.get(slug,('',)*5+('canon',))[-1]
    portrait=ART/f'{slug}.webp';assert portrait.exists(),slug
    with Image.open(portrait) as im:
      # Thumbnail crops the upper icon/figure region where the divine face is usually centered.
      w,h=im.size;size=min(w,h);top=min(int(h*.10),h-size);left=(w-size)//2
      thumb=im.crop((left,top,left+size,top+size)).resize((256,256),Image.Resampling.LANCZOS)
      thumb.save(ART/f'{slug}-thumb.webp','WEBP',quality=86,method=6)
    path=f'modules/{MODULE}/assets/sw25-content/gods/{slug}.webp';thumb=f'modules/{MODULE}/assets/sw25-content/gods/{slug}-thumb.webp'
    original_source=meta.get('source','')
    source=src
    spell_source=meta.get('spellSource','')
    if not spell_source and 'Rank/sword and spells:' in original_source:spell_source=original_source.split('Rank/sword and spells: ')[-1].split('. Rank wording')[0]
    if spell_source:source+='; '+spell_source
    if slug in REGIONAL:source+="; Tales of the Dragon's Remains Blade pp.101,187 (regional aliases)"
    if slug=='furusil':source+='; Constellation of Colonies Cyrecode (Fulsil alias)'
    meta.update(lore=lore,doctrine=doctrine,alignmentRaceNotes=followers,domains=[x.strip() for x in domains.split(',')],source=source,spellSource=spell_source,aliases=ALIASES.get(slug,[]),canonicalStatus=state,portrait=path,thumbnail=thumb,sayings=[doctrine],todo='')
    # Preserve the existing specialized spell metadata and bind its original document UUID.
    for sp in meta.get('specialSpells',[]):
      ids=i[norm(sp['name'])]
      if len(ids)==1:sid=ids[0]
      elif sp['name']=='Vampiric Weapon':sid={'zeides':'gvM9T5VH7ustKbaq','nivaceps':'k8DEMpQKDEo432JM'}[slug]
      else:raise ValueError((slug,sp['name'],ids))
      sp['uuid']=f'Compendium.{MODULE}.sw-spells.Item.{sid}'
      if '[hammericon.png]' in sp.get('description',''):sp['description']='Defense and Extra Damage +2; Earth-type weapon conversion. See linked spell for details.'
    d['flags'][SYSTEM]['portrait']=path;d['flags'][SYSTEM]['thumbnail']=thumb
    title=meta['title']; rank={'major-equivalent':'Major God-equivalent (local)', 'unspecified':'Not specified (local)'}.get(meta['rank'],meta['rank'].title()+' God'); sword={'first':'First Sword · Lumiere','second':'Second Sword · Ignis','third':'Third Sword · Cardia','local':'Local Bubble World deity · Sword affiliation not established','public-tradition':'Publicly portrayed as First Sword · GM consult source'}.get(meta['sword'],meta['sword'])
    if slug=='laris':sword='Associated with Ignis; divine origin unknown'
    affiliation='First Sword spells' if meta['sword'] in ('first','third') else 'Second Sword spells'
    if slug=='laris':affiliation='Special exception: both First and Second Sword spells (Magus Arts p.102).'
    if slug=='dreven':affiliation='Choose a First or Second Sword spell route at initial worship, then keep it (Barbarous Saga p.17).'
    if state in ('canon-lore-only','legacy-reference'):affiliation='No verified official 2.5 specialized spell rules in the supplied source.'
    if slug=='tycheloko':affiliation='Special God; consult the spellcasting guidance in the supplement p.106. Public tradition associates this deity with Lumiere.'
    if state=='campaign-local':affiliation='Setting-specific pact/blessing or spiritual magic; not an ordinary Alframe Priest spell list.'
    status_note={'legacy-reference':'<p><strong>Legacy reference:</strong> SW2.0 lore, included because of the supplied knowledge base or referenced by a current book. Not a verified 2.5 Priest option. Do not use legacy spell mechanics as current RAW without GM approval.</p>','canon-lore-only':'<p><strong>Canon lore only:</strong> Explicitly named in a 2.5 source, but no verified specialized divine spell list is included. The illustration uses older iconographic evidence where the 2.5 source is silent.</p>','canon-supplement':'<p><strong>Campaign spoiler — GM reference:</strong> This is the spoiler-free public portrayal of an official SW2.5 supplement deity. GMs should consult the cited pages separately for additional information.</p>','campaign-local':'<p><strong>Local setting:</strong> Official SW2.5 campaign-specific deity; do not treat local blessings, pacts or spiritual powers as standard Raxian divine magic.</p>','canon':''}[state]
    aliases='<p><strong>Other names:</strong> '+esc('; '.join(meta['aliases']))+'</p>' if meta['aliases'] else ''
    if slug=='tidan':aliases+='<p>In the Ryūgai regional tradition, Teitan is portrayed as a goddess of dawn; this is explicitly identified with Tidan, not a separate deity.</p>'
    if slug=='sien':aliases+='<p>In the Ryūgai regional tradition, Shiin is portrayed as a male moon god; this is explicitly identified with Sien, not a separate deity.</p>'
    if slug=='dovruk':aliases+='<p>Barbarous sacred images usually depict a giant or Dark Troll-like figure, while Humanoid cults portray a stout bearded man. Both hold a bottle and cup.</p>'
    if slug=='tycheloko':aliases+='<p>The public sacred image is an entirely hooded sage with a staff and a lantern-bearing owl.</p>'
    image=f'<figure><img src="{path}" alt="{esc(d["name"])} — original devotional illustration" style="max-width:100%; max-height:780px; object-fit:contain;display:block;margin:auto" /><figcaption>Original artwork interpreting the sacred imagery; artistic design details are not canonical rules.</figcaption></figure>'
    txt=f'<h2>{esc(title)}</h2>{status_note}<p><strong>Divine rank:</strong> {rank}<br><strong>Sword:</strong> {esc(sword)}<br><strong>Domains:</strong> {esc(domains)}<br><strong>Spell affiliation:</strong> {esc(affiliation)}<br><strong>Holy symbol:</strong> {esc(meta["holySymbol"])}</p>{aliases}{image}<h3>Legend and nature</h3><p>{esc(lore)}</p><h3>Doctrine</h3><p>{esc(doctrine)}</p><h3>Followers and worship</h3><p>{esc(followers)}</p>'
    spells=meta.get('specialSpells',[])
    if spells:
      txt+='<h3>Specialized divine magic</h3><p>Open the actual compendium spell for its current mechanics, cost, timing and effects.</p><ul>'+''.join(f'<li>Level {sp["level"]}: @UUID[{sp["uuid"]}]{{{esc(sp["name"])}}}</li>' for sp in spells)+'</ul>'
    if slug=='tycheloko':
      meta['referenceSpells']=[{'name':s,'source':'Swords, Wilderness and Vagrants 2 p.106','availableInPack':False} for s in ('Detect Heroism','Counselling','Perfect Instruction','Fatal Torch','Hero’s Journey')]
      txt+='<h3>Specialized magic in the supplement</h3><p>These five official spells are described on p.106, but are not yet authored as usable Item documents in this compendium: Detect Heroism, Counselling, Perfect Instruction, Fatal Torch, Hero’s Journey. Consult the book for exact rules; do not substitute existing unrelated spells.</p>'
    if state=='campaign-local':
      txt+='<h3>Local rules reference</h3><p>Consult the cited campaign source for special pact, blessing, or spiritual-power procedures, including the effects of leaving the Bubble World. No general-use spell automation is asserted here.</p>'
    txt+=f'<h3>Sources</h3><p>{esc(source)}. Lore summarized in original wording; consult the cited editions for full rules.</p>'
    pg=next(x for x in d['pages'] if x['type']=='text');pg['text']={'content':txt,'format':1};pg['name']=d['name'];pg['sort']=100000
    artpage=copy.deepcopy(pg);artpage.update(_id=page_id(d),name='Divine portrait',type='image',src=path,text={'content':'','format':1},image={'caption':f'{d["name"]} · {title}'},sort=200000,_key='!journal.pages!'+d['_id']+'.'+page_id(d))
    d['pages']=[pg,artpage];dump(f,d)
  print(f'Updated {len(files)} deity journals; {len([x for x in files if x in EXTRA])} supplemental entries.')
if __name__=='__main__':generate()
