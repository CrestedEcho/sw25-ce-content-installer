#!/usr/bin/env python3
"""Testing-stage loot art and source-linked stat-block thumbnail propagation.
Original SVG inventory icons; no changes to mechanics, IDs, links, rolls or prices.
"""
import argparse, collections, hashlib, json, re, sys, xml.etree.ElementTree as ET
from pathlib import Path
from loot_motifs import L,T

# Family palette: frame, metal shadow, midtone, lit edge, dark ground.
PALETTES={
 'trophy':('#e4bc99','#79533d','#b89162','#fff2d4','#3e2928'),
 'material':('#b3c7dd','#41586d','#7ca0b8','#ebf5ff','#263345'),
 'gem':('#b4dce8','#315273','#62b7d4','#e7ffff','#223746'),
 'botanical':('#b1cb91','#456333','#8aac58','#efffd4','#283822'),
 'magitech':('#b6e4e6','#275f6d','#6bb9c3','#efffff','#1b3a43'),
 'treasure':('#eccb86','#895b29','#d0a653','#fff6d2','#463422'),
 'magic':('#d3b6ee','#644789','#9d78c6','#fdecff','#342449'),
 'equipment':('#d5c1aa','#7e563e','#b38e61','#fff0d6','#3f3331'),
 'provisions':('#f7b98b','#895434','#e5a664','#fff7d0','#44301e'),
 'liquid':('#b7cfa2','#3c6344','#9ac77c','#e8ffda','#293c32'),
 'empty':('#aab1bf','#414650','#858c9a','#e7e9ef','#272d39'),
}
COLORS={
 'blackened':('#19172b','#4c5066','#cbd1e0'), 'black':('#19172b','#4c5066','#cbd1e0'), 'jet-black':('#151629','#424660','#c5d4e9'), 'obsidian':('#281e39','#695683','#d7c5ff'), 'onyx':('#171b29','#646a7f','#d9e4f0'), 'dark':('#2a2343','#6a608e','#dfd3ff'),
 'white':('#7d8fa6','#d7e1f1','#fffef5'), 'snow':('#6d92aa','#d3ecf1','#ffffff'), 'silver':('#5a718e','#b1c8dd','#fcffff'), 'grey':('#656777','#b1b0b9','#faffee'), 'gray':('#666b7d','#b0b6c4','#f4f4ee'), 'lazuli':('#1b438d','#3f87db','#d8e8ff'),
 'blue':('#1e4b91','#61a3e0','#e1f4ff'), 'purple':('#513d7e','#aa76c8','#f6dbff'), 'violet':('#4d3475','#a875c5','#fff1ff'), 'red':('#7b3039','#d66050','#ffe3c2'), 'crimson':('#781e35','#d4484a','#ffdab4'), 'green':('#335a3b','#8dbb60','#eaffb8'), 'jade':('#225f52','#4ab793','#e4ffe3'), 'gold':('#916125','#d9b047','#fff1b7'), 'golden':('#916125','#d9b047','#fff1b7'), 'brown':('#5c3926','#b3895a','#f5d19c'), 'amber':('#8b4e19','#d9a946','#fff0a4'), 'ivory':('#a29479','#e8dbc1','#fff9e5'),
 'ice':('#37729b','#8ed0e6','#f0ffff'), 'frost':('#397da9','#8ddced','#e8ffff'), 'glacial':('#367caa','#8bdcf3','#edffff'), 'frozen':('#3e7aab','#91d3e8','#eeffff'), 'ignis':('#a13c27','#ec7941','#fff5af'), 'fire':('#a13c27','#ec7941','#fff5af'), 'fiery':('#a13c27','#ec7941','#fff5af'), 'flame':('#8e3223','#fa8b39','#fff6b0'), 'lightning':('#8c6a24','#f0d75a','#ffffd9'), 'thunder':('#706023','#edcb4b','#fffac7'), 'electric':('#78612c','#f8df67','#ffffda'), 'wind':('#376b77','#8fcfc4','#efffda'), 'water':('#296183','#63b7ce','#ddffff'), 'venom':('#3a5835','#a0c954','#edffc0'), 'poisonous':('#476830','#b1d452','#f2ffc4'), 'miasma':('#654474','#b98ccf','#eed5ff'), 'blood':('#7b283b','#d65f60','#ffd9d5'),
 'rainbow':('#7e5da6','#f2bb72','#effcff'), 'seven-colored':('#7e5da6','#eda9c9','#efffff'), 'seven-color':('#685ca0','#edac9f','#f1ffff'), 'transparent':('#547c88','#acd0d3','#f3ffff'), 'crystal':('#355c7a','#90bad9','#efffff'), 'obsidian':('#30283f','#625879','#e0d9ff'),
}
# Most specific words first. Every loot record gets a tangible object silhouette.
SPEC=[
 ('empty','empty','^nothing$'),
 ('treasure','bag-coins',r'bag of (?:gold|silver)'),('treasure','chest',r'wooden chest|\btreasure\b|treasure trove|expensive heirlooms|gorgeous heirloom|valuable heirloom'),
 ('magic','core',r'\bcore\b|regenerative nucleus|agglomerated regenerative nucleus'),('magitech','components',r'components|magitech parts|manabike parts|rotation mechanism|small blast furnace|steam distillation|research data'),('magitech','circuit',r'signal circuit'),
 ('magitech','wire',r'wired hair|wire anchor'),('magitech','orb',r'magisphere'),('magitech','machine',r'recording device'),('magitech','bullet',r'explosive rounds'),
 ('gem','powder',r'gemstone powder'),('gem','pearl',r'pearl'),('gem','crystal',r'crystallized|crystalized|\bcrystal\b|transparent crystal|frozen mana|rainbow magic power|incandescent evil eye'),
 ('gem','gem',r'\bgems?\b|\bjewels?\b|jade|tetrahedron|clear jewel|tarot jewel'),('gem','shard',r'\bshard\b|gem fragments|fragment of .*crystal|fragments of mirror|shattered crystal'),
 ('magic','shard',r'fragment of (?:unknown )?disaster|fragment of soulscarred core|abyss shard'),('magic','rune',r'runestones|holy symbol|medusa.s curse|fragment of unknown disaster|hero.s mark'),
 ('trophy','patagium',r'patagium|draconic membrane|dragon membrane'),('trophy','membrane',r'membrane'),('trophy','antlers',r'antlers?|antler'),('trophy','horn-tusk',r'\bhorns?\b|\btusks?\b|\bivory\b'),('trophy','fang-single',r'fangs?|\btooth\b|\bteeth\b'),('trophy','beak',r'beak'),('trophy','pincer',r'pincers?'),('trophy','claw',r'claws?|nails?|paw blade'),('trophy','stinger',r'stinger|poisonous needle|poison needle|glacial needle|ice needle'),('trophy','spikes',r'\bspikes?\b|spiked shell'),
 ('trophy','scales',r'\bscales\b|dragon scale|false-dragon scale'),('trophy','scale',r'\bscale\b'),('trophy','feather',r'feathers?|tail feather'),('trophy','wing',r'\bwings?\b'),('trophy','fin',r'fins?|gills'),('trophy','tail',r'\btail\b'),('trophy','octopus',r'tentacles?'),('trophy','fur',r'\bfur\b|ash fluff|dangerous fluff|fluff'),('trophy','pelt',r'\bpelt\b'),('trophy','mane',r'\bmane\b|messy hair'),('trophy','hair',r'\bhair\b|fleece|fiber'),('trophy','beast-hide',r'mythical beast hide|wolf hide|wolf hide|beast hide|dragon hide'),('trophy','leather',r'\bhide\b|\bskin\b|leather|leathery'),('trophy','shell',r'shells?|shellfish husk'),('trophy','bone',r'\bbone\b|sacrum'),('trophy','bones',r'\bbones\b|skeleton'),('trophy','skull',r'skull|skulls'),('trophy','spine',r'\bspine\b'),('trophy','leg',r'\blegs?\b|hind legs'),('trophy','arm',r'\barms?\b'),('trophy','hoof',r'hooves|hoof'),('trophy','paw',r'paws?'),('trophy','nose',r'nose'),('trophy','fang-single',r'tongue'),('trophy','compound-eye',r'compound eyes'),('trophy','eye-gem',r'evil eye|onyx eye|eyes of stone|petrifying eyes|glass eye'),('trophy','eyeball',r'\beyes?\b|eyeball'),('trophy','face-relic',r'\bface\b|facial skin|angry face|lamenting face'),
 ('trophy','organgem',r'heart|liver|innards|piece of flesh|flesh'),('liquid','gland',r'\bgland\b|poison sac'),('provisions','meat',r'\bmeat\b|slime delicacy'),('liquid','venom',r'venom|poison|phytotoxin|toxin|antiseptic|acid'),('liquid','blood',r'\bblood\b|pureblood'),('liquid','perfume',r'perfume'),('provisions','cup',r'seasoning|sauce'),('provisions','vial',r'juice|dye|medicin(?:e|al) leaf liquid|serum'),('liquid','oil',r'\boil\b'),('liquid','sap',r'\bsap\b'),('liquid','slime',r'mucus|jelly-like|slimy|mini-blob'),('liquid','liquid',r'fluid|liquid|sticky water|solidified droplets|fizzing|body fluid|steam'),('liquid','cloud',r'\bgass?\b|\bgas\b|musk|smoke'),('liquid','potion',r'potion|bottle|vial'),('liquid','fire',r'green fire|burning green fire|lighting green fire|fiery residue'),
 ('botanical','mycelium',r'mycelium|mushroom bed'),('botanical','mushroom',r'mushrooms?|ganoderma'),('botanical','pollen',r'pollen|spore'),('botanical','leaf',r'leaves|\bleaf\b|seaweed|algae'),('botanical','bark',r'\bbark\b'),('botanical','vines',r'vine|vines|ivy'),('botanical','root',r'\broots?\b'),('botanical','seed',r'seeds?'),('botanical','wood',r'\bwood\b'),('botanical','branch',r'\bbranch(?:es)?\b|sapling'),('botanical','bulb',r'bulb'),('botanical','fruit',r'fruit|devil bean|slime delicacy'),('botanical','berries',r'berries'),('botanical','flower',r'petals|flower|lotus'),('botanical','soil',r'\bsoil\b'),('botanical','bread',r'straw bundle'),('provisions','fish',r'fermented fish|\bfish\b'),('provisions','potion',r'\bhoney\b'),
 ('material','ore',r'\bore\b|\bblackstone\b|\bstone\b|stones|rocky|\bclay\b|\bmud\b|soulscarred ash|corrupted ash|fossil shell|calcareous|\bceramic\b'),('material','ingot',r'ingot|\biron\b|\bbrass\b|\bbronze\b|mithril|gold nuggets|lump of (?:gold|silver)'),('material','powder',r'powder|\.powder|\bash\b|residue|tears of'),('material','components',r'\bmaterial\b|\bimplement\b|enchanted object'),('material','shard',r'fragments?|debris'),('material','spark',r'\bdisaster\b'),
 ('treasure','jewellery',r'necklace|\bdecoration\b|jewelry|ornaments|heirloom|accessory'),('treasure','bracelet',r'bracelet'),('treasure','earring',r'earrings?'),('treasure','ring',r'\brings?\b|clasp'),('treasure','medal',r'medal|insignia|memento|mementos'),('treasure','coin',r'\bcoins?\b|silverware'),('treasure','glasses',r'glasses'),('treasure','bookmark',r'bookmark'),('treasure','crown',r'crown'),('treasure','mask',r'mask'),('treasure','scepter',r'god statue|holy statue'),('treasure','cup',r'gold and silver decoration'),
 ('magic','book',r'book|grimoire|spellbook'),('magic','scroll',r'writings|decree|directives|orders|lithograph'),('magic','card',r'card|cards'),('magic','music',r'sheet music'),('magic','staff',r'staff'),
 ('equipment','hood',r'\bhood\b'),('equipment','cloak',r'cloak|cape'),('equipment','robe',r'robe|night robe|winter attire|attires|costume|outfit|horse clothing'),('equipment','kimono',r'kimono'),('equipment','cloth',r'\bcloth\b|fluff|thread|fiber'),('equipment','armor',r'armor|battle gear'),('equipment','helm',r'helmet|helm'),('equipment','shield',r'shield'),('equipment','trident',r'trident'),('equipment','scythe',r'scythe|sickle'),('equipment','axe',r'\baxe\b'),('equipment','spear',r'spear|glaive'),('equipment','arrow',r'arrowhead|\barrow\b'),('equipment','sword',r'weapon|weapons|sword|sword hilt'),('equipment','chain',r'chain'),('equipment','reins',r'reins|hook rope'),('equipment','whip',r'whip'),('equipment','banner',r'banner|flag'),('equipment','bell',r'bell'),('equipment','horn',r'trumpet'),('equipment','harp',r'instrument'),('equipment','lantern',r'lantern'),
 ('provisions','bread',r'food|edible'),('equipment','potion',r'alchemy kit'),('equipment','lipstick',r'lipstick'),
 ('magic','ghost',r'remains of the dead|rehydrated monster remains|artifacts of the dead'),
]
# Explicit art directions for exceptional words that don't describe a concrete item directly.
EXACT={
 'a rank material card':('magic','card'),'forest marvel':('botanical','leaf'),'enchanted gemstones':('gem','gem'),'magical stone':('gem','gem'),'enchanted oak branch':('botanical','branch'),'great yggdrasil branch':('botanical','branch'),'yggdrasil branch':('botanical','branch'),'abyssal acid':('liquid','venom'),'strong abyssal acid':('liquid','venom'),'toad stone':('gem','stone'),
 'faint dream musk':('liquid','perfume'),'daemon-resistant material':('magitech','components'),'treasure':('treasure','chest'),
 'strange god statue':('treasure','scepter'),'artifact of the dead':('magic','coffin'),'magic stones':('gem','gem'),
 'bottle of phytotoxin':('liquid','vial'),'vial of phytotoxin':('liquid','vial'),'clear sounding bell':('equipment','bell'),
 'black mud stone':('material','ore'),'brown mud stone':('material','ore'),'miasmic rotten flesh':('trophy','meat'),'miasma covered rotten flesh':('trophy','meat'),
 'blackened compound eyes':('trophy','compound-eye'),'beautiful branch snake':('botanical','branch'),'poisonous flower':('botanical','flower'),'faintly glowing scale':('trophy','scale'),'glowing blue pollen':('botanical','pollen'),'glowing blue scale':('trophy','scale'),'white green pollen':('botanical','pollen'),'beautiful feathered kimono':('equipment','kimono'),'shining feathered kimono':('equipment','kimono'),'water feathered kimono':('equipment','kimono'),'fine fur':('trophy','fur'),'fine meat':('provisions','meat'),'fine outfit':('equipment','robe'),'fine quality rocky skin':('trophy','leather'),'fine spotted skin':('trophy','leather'),'slime delicacy':('provisions','slime'),'slimy skin':('trophy','leather'),'rocky hide':('trophy','leather'),'memento':('treasure','medal'),'mementos':('treasure','medal'),'spore bag':('botanical','mushroom'),'holy symbol of evil god':('magic','rune'),'holy symbol of the evil god':('magic','rune'),'torn branch snake':('botanical','branch'),
 'crystallized ice deer antlers':('trophy','antlers'),'crystallized magical eye':('trophy','eye-gem'),'crystallized magical eyes':('trophy','eye-gem'),
 'crystallized tears of regret':('gem','drop'),'crystal tears of regret':('gem','drop'),'crystal tears of resentment':('gem','drop'),'crystal tears of sorrow':('gem','drop'),
 'flesh ganoderma':('botanical','mushroom'),'big flesh ganoderma':('botanical','mushroom'),'bell fruit':('botanical','fruit'),
 'cleansed gills':('trophy','fin'),'poison stinger with deadly poison sac':('trophy','stinger'),'poison stinger with intact poison sac':('trophy','stinger'),
 'deceased\'s facial skin':('trophy','face-relic'),'troll\'s black blood':('liquid','blood'),'wolf hide (20g/red b':('trophy','beast-hide'),
 'remaining mako stones (see above)':('gem','gem'),'unmeltable hail':('gem','ice'),'a rank material card':('magic','card'),
 'viper of medusa':('trophy','snake'),'vindictive residue':('material','powder'),'explosive seed':('botanical','seed'),'sword shard':('gem','shard'),'sword shard x 1d':('gem','shard'),
 'fragment of explosive reactant crystal':('gem','shard'),'explosive reactant crystal debris':('gem','shard'),'fiery hoof':('trophy','hoof'),'black dragon patagium':('trophy','patagium'),
 'damaged ivory tusk':('trophy','horn-tusk'),'crimson lotus ivory tusk':('trophy','horn-tusk'),'fiery evil eye':('trophy','eye-gem'),'incandescent evil eye':('trophy','eye-gem'),
 'magical bones':('trophy','bones'),'fossil shell':('trophy','shell'),'butterfly scales':('trophy','scales'),'jelly-like heart':('trophy','organgem'),
 'crab innards':('trophy','organgem'),'glutton\'s liver':('trophy','organgem'),'rich liver':('trophy','organgem'),'succubus lipstick':('equipment','lipstick'),
 'sharp wired hair':('trophy','hair'),'plaint trumpet':('equipment','horn'),'pure mithril':('material','ingot'),'mithril':('material','ingot'),
 'gold thread decoration':('treasure','jewellery'),'gold and silver decoration':('treasure','jewellery'),'glittering magic stone':('gem','gem'),'magic bronze':('material','ingot'),
}
# Directed specificity pass for related loot families and ambiguous names. These
# accents visually distinguish condition, provenance, geometry and rarity.
DETAIL={
 'poisonous flower':['venom'],'bag of gold':['coin'],'bag of silver':['coin'],'nothing':[],'dense magic jewel':['core','star'],'sandworm gem':['snake','gem'],'gems':['group','gem'],
 'abyssal vines':['portal'],'bewitching vine':['rune'],'dry vine':['sun','crack'],'elastic vines':['swap'],'mighty vine':['crown','up'],'strong vine':['up'],
 'enchanted clay':['rune','soil'],'enchanted gemstones':['rune'],'enchanted stone':['rune'],'magical stone':['wand'],'enchanted oak branch':['rune','tree'],
 'keen weapon':['target'],'large weapon':['up'],'massive weapon':['mountain'],'sharp weapon':['slash'],
 'abyss tree leaves':['portal','tree'],'belladonna leaves':['venom'],'ent leaves':['tree'],'fresh seaweed':['wave'],
 'beautiful shell':['flower'],'good quality shell':['star'],'superior shell':['crown'],
 'beautiful tetrahedron':['rune','flower'],'glittering magic stone':['star','wand'],'rare gems':['crown','group'],
 'crocodile skin':['dragon','water'],'rocky hide':['stone'],'slimy skin':['slime'],'spotted skin':['paw'],
 'dance costume':['music'],'night robe':['moon'],'robe of darkness':['ghost'],'winter attires':['snow'],
 'glossy skin':['drop','star'],'perfect crocodile skin':['dragon','star'],'supreme crocodile skin':['dragon','crown'],
 'rare weapon':['gem','crown'],'well-kept weapon':['shield','star'],'advanced signal circuit':['up','lightning'],'intermediate signal circuit':['gear'],'signal circuit':['lightning'],
 'antiseptic fur':['heal'],'fine fur':['star'],'glossy fur':['drop','sun'],'fine quality rocky skin':['stone','star'],'fine spotted skin':['paw','star'],'superior crocodile skin':['dragon','crown'],'spotted fur':['paw'],'barbarous decree':['crown','horns'],'barbarous directives':['flag','horns'],"barbarous' orders":['speech','horns'],
 'beautiful decorated horn':['ring','flower'],'luxury horn':['gem'],'majestic horn':['crown'],
 'dazzling scales':['sun'],'fine scales':['star'],'glittering scales':['gem'],'engraved weapon':['rune'],'ornate sword hilt':['gem','hand'],'sacred sword hilt':['sun','hand'],
 'extended tentacle':['up','anchor'],'slimy tentacles':['slime','drop'],'tentacle':['wave'],"glutton's liver":['cup'],'jelly-like heart':['slime'],'rich liver':['star','cup'],
 'gold bracelet':['coin'],'yellowed golden bracelet':['clock','coin'],'gold ring':['coin'],'yellowed golden ring':['clock','coin'],"medusa's curse":['snake','skull'],
 'magic bronze':['rune','coin'],'magic iron ingot':['rune','hammer'],'magical brass':['rune','gear'],
 'rattling tail':['music'],'slimy tongue':['slime'],'wagging tongue':['swap'],'aged horse clothing':['horse','clock'],'old horse clothing':['horse','down'],
 'artifacts of the dead':['coffin'],'remains of the dead':['bones'],'beating heart':['heart'],'loud heart':['horn'],
 'beautiful horn':['flower'],'exquisite horn':['star'],'best fur':['crown'],'shining fur':['sun'],'bird skull without power':['bird','down'],'soulscarred bird skull':['bird','soul'],
 'black spike':['stone'],'jet black spike':['moon'], 'bond-deep reins':['heart'],'ghostly reins':['ghost'],
 'book of mastership':['crown'],'spellbook':['wand'],'bottle of phytotoxin':['venom','drop'],'vial of phytotoxin':['venom','needle'],
 'broken memento':['crack'],'broken mementos':['crack','group'],'cheap weapon':['coin','down'],'crude weapon':['stone','down'],'clarified toad oil':['drop','beast'],'high viscosity oil':['drop','anchor'],
 'clean green hair':['sun'],'green hair':['leaf'],'corrupted claw':['skull'],'sinister cursed claw':['skull','horns'],
 'cracked ignis ore core':['crack','fire'],'dull ignis ore core':['down','fire'],'creepy arm':['skull'],'twitching arm':['lightning'],
 'crimson ivory tusk':['blood'],'crimson lotus ivory tusk':['flower','blood'],'crystallized magical eye':['gem','star'],'crystallized magical eyes':['gem','group'],
 'curved fangs':['moon'],'fangs':['group'],'decorated fang':['ring'],'fang':['claw'],'developed feathers':['up'],'feathers':['wing'],
 'dirty hood':['soil','down'],'worn hood':['crack','down'],'dirty weapon':['soil','down'],'dirty weapons':['soil','group'],'energetic roots':['lightning'],'vitality root':['heart'],
 'engraved signet ring':['rune'],'heraldic ring':['flag'],'expensive heirlooms':['coin'],'gorgeous heirloom':['flower'],
 'explosive seed':['bomb'],'mandrake seed':['root'],'extravagant weapon':['crown','gem'],'high-quality weapon':['star','shield'],'eyes of stone':['stone'],'glass eye':['gem'],
 'faint dream musk':['moon'],'succubus perfume':['heart','horns'],'flight feathers':['wind'],'strange flight feathers':['wind','star'],'forest marvel':['star','tree'],'yggdrasil leaf':['tree','sun'],
 'fossil shell':['stone'],'mysterious shells':['rune','group'],'grayish-white fur':['snow'],'white fur':['fur'], 'hard wood':['stone'],'super hard wood':['stone','shield'],
 'highly poisonous shell':['venom','up'],'poisonous shell':['venom'],'iron ingot':['hammer'],'iron':['ore'],"large great daemon's horn":['horns','up'],'noble draconian horn':['dragon','crown'],
 'long and sharp fangs':['arrow','slash'],'sharp fangs':['slash'],'manabike parts':['wheel'],'rotation mechanism':['gear'],'medicine leaf liquid':['leaf','heal'],'sacred medicine leaf liquid':['leaf','sun'],
 'memento':['heart'],'mementos':['heart','group'],'milky white membrane':['drop'],'white membrane':['wing'],'mysterious magitech components':['rune'],'trove of magical components':['gem','chest'],
 'poison stinger':['venom'],'poison stinger with intact poison sac':['venom','gland'],'pollen ball':['flower'],'spore bag':['spore'],'royal treasured sword':['crown','gem'],"veteran's weapon":['flag','crown'],
 'shining fang':['sun'],'splendid fang':['star'],'slime delicacy':['cup'],'tender meat':['heart'],'sticky water':['drop'],'very sticky water':['drop','anchor'],
 'stripe mushroom':['leaf'],'wilted mushrooms':['down'],'sturdy hind legs':['shield'],'thick hind legs':['up'],'sword shard':['sword'],'sword shard x 1d':['sword','dice'],
 'water-repellent hide':['drop','shield'],'water-repellent skin':['drop','scale'],
}
# Clean only the source price suffix; keep embedded qualifiers, grade/point information and names intact.
def name_of(s):return re.sub(r',\s*\d[\d,]*\s*G\b.*$','',s,flags=re.I).strip()
def norm(s):return re.sub(r'[^a-z0-9]+',' ',name_of(s).lower()).strip()
RULES=[(g,m,re.compile(p,re.I)) for g,m,p in SPEC]
QUAL=[
 ('crack',r'broken|cracked|shattered|crushed|chipped|damaged|twisted|missing|debris|decayed|decaying|rotten|rusty|stale|dull|discarded|torn|worthless'),
 ('star',r'rare|exquisite|luxury|luxurious|majestic|magnificent|premium|splendid|perfect|fine|superior|supreme|high[- ]quality|best|sophisticated|well[- ](?:kept|maintained|balanced)|beautiful|elegant|extravagant|excellent|good quality|valuable|lustrous|glittering|glossy|dazzling|shining|shiny|glazed|clear|pure|pristine'),
 ('skull',r'evil|cursed|curse|malice|malignant|ominous|sinister|tainted|corrupt|vindictive|dead|deceased|daemon|draconian|soulscarred|defiled|zombie|ghoul|revenant'),
 ('venom',r'poison|venom|toxin|acid|petrifying|dangerous|deadly'),
 ('gem',r'crystallized|crystalized|crystalline|fossil|petrifying|enchanted|magical|magic|mysterious|mystical|arcana'),
 ('fire',r'ignis|fire|fiery|flame|burning|heated|incandescent|glowing|glimmering'),('lightning',r'lightning|thunder|electric|charged'),('ice',r'ice|icy|frost|frozen|glacial|snow|unmeltable'),
 ('wind',r'wind|flight|floating|airborne'),('drop',r'water|wet|sticky|viscosity|fluid|transparent|oil|sap'),('leaf',r'ancient tree|yggdrasil|forest|abyss tree|living tree|fresh'),
 ('crown',r'king|royal|regal|noble|general|veteran|great|greater|legendary|tyrant|giant'),('up',r'large|big|massive|huge|thick|heavy|long|sturdy|hardened|hard|strong|sharp|keen|ferocious'),('down',r'small|thin|light|weak|cheap|crude|rough|dirty|old|aged|worn|chargeless|poor|meager|ordinary'),
]
Q=[(m,re.compile(r'(?<![a-z])(?:'+p+r')(?![a-z])',re.I)) for m,p in QUAL]
# Use a secondary associated source shape when it identifies the harvested tissue.
ANIMAL=[('dragon',r'dragon|draconic|wyvern|draconian'),('horns',r'daemon|devil|demon'),('wolf',r'wolf|lykant'),('bear',r'bear'),('cat',r'cat|tiger|lynx|lion'),('bird',r'bird|pigeon|owl|cockatrice'),('snake',r'snake|serpent|basilisk|viper'),('horse',r'horse|unicorn|monoceros'),('antlers',r'deer'),('scorpion',r'scorpion'),('insect',r'beetle|butterfly|insect'),('shell',r'crab|shellfish'),('fish',r'fish|sahagin'),('beast',r'chimera|mythical beast|beast'),('rabbit',r'lemming|al-mi.raj'),('boar',r'boar|hog'),('leaf',r'plant|ent|yggdrasil'),('flame',r'ignis')]
AM=[(m,re.compile(r'(?<![a-z])(?:'+p+r')(?![a-z])',re.I)) for m,p in ANIMAL]
# Tier hints adjust border, never gameplay values. These badges are not labels.
def classifier(n,card=''):
 base=name_of(n); title=base.lower(); group,motif=EXACT.get(title,('', ''))
 if not motif:
  for g,m,r in RULES:
   if r.search(title) and m in L: group,motif=g,m;break
 if not motif:group,motif='material','ore';method='review'
 else:method='curated'
 second=[m for m,r in Q if r.search(title) and m!=motif]
 subjects=[m for m,r in AM if r.search(title) and m!=motif and m in L and m not in second]
 tags=(DETAIL[title] if title in DETAIL else second+subjects)[:2]; color=next((c for c in sorted(COLORS,key=len,reverse=True) if re.search(r'(?<!\w)'+re.escape(c)+r'(?!\w)',title)),None)
 # Distinct physical silhouettes for appropriate singular/plural variations; never just name text.
 if motif=='fang-single' and re.search(r'fangs|teeth',title):motif='fang'
 if motif=='fur' and 'pelt' in title:motif='pelt'
 if motif=='fang-single' and 'tongue' in title: motif='tail'
 if motif=='spikes' and 'shell' in title: motif='shell'; tags=['spikes']+tags[:1]
 if motif=='shell' and 'scorpion' in title: tags=['scorpion']+tags[:1]
 if motif=='pincer' and 'poison' in title: tags=['venom']+tags[:1]
 if motif=='trophy':motif='skull'
 return {'group':group,'motif':motif,'tags':tags,'color':color,'method':method,'base':base,'card':str(card or '')}

def esc(s):return str(s).replace('&','&amp;').replace('<','&lt;').replace('>','&gt;').replace('"','&quot;')
def safe(s):return re.sub(r'[^a-z0-9-]+','-',s.lower()).strip('-') or 'loot'
def svg(c):
 frame,low,mid,lit,bg=PALETTES[c['group']];tag=c['color']
 if tag: low,mid,lit=COLORS[tag]
 motif=c['motif']; tags=[m for m in c['tags'] if m in L and m!=motif]
 # Material grade informs subtle frame ranking, while the object stays dominant.
 card=c['card'].strip().split(); grade=card[-1] if card else ''
 rank={'B':1,'A':2,'S':3,'SS':4}.get(grade,0)
 # Named iridescent colors use multicolor enamel gradient stop transitions.
 spectrum=tag in ('rainbow','seven-colored','seven-color')
 stops=(f'<stop offset="0" stop-color="#f9f0ff"/><stop offset=".2" stop-color="#df768a"/><stop offset=".4" stop-color="#f3c763"/><stop offset=".58" stop-color="#6fcba7"/><stop offset=".78" stop-color="#7d93ed"/><stop offset="1" stop-color="#f8d0ec"/>' if spectrum else f'<stop offset="0" stop-color="{lit}"/><stop offset=".31" stop-color="{mid}"/><stop offset=".74" stop-color="{low}"/><stop offset="1" stop-color="{lit}"/>')
 pattern=f'<path d="M64 14L113 64 64 114 15 64Z" fill="none" stroke="{frame}" stroke-width="1.25" opacity=".28"/>'
 if motif in ('components','core','circuit','orb','wire'):
  pattern=f'<path d="M23 20H42V32H63M106 108H86V96H65M20 98V75H33M108 30V53H95" fill="none" stroke="{frame}" opacity=".45" stroke-width="1.5"/>'
 elif c['group'] in ('botanical','trophy'):
  pattern=f'<ellipse cx="64" cy="64" rx="45" ry="49" fill="none" stroke="{frame}" stroke-width="1.2" opacity=".24"/>'
 object_art=T(L[motif],'translate(13 13) scale(1.02)')
 badges=''
 if tags:
  badges+=f'<g><circle cx="103" cy="103" r="20" fill="#141420" opacity=".96" stroke="{frame}" stroke-width="1.6"/>'+T(L[tags[0]],'translate(86 86) scale(.34)')+'</g>'
 if len(tags)>1:
  badges+=f'<g><path d="M16 8L29 21 16 34 3 21Z" fill="{bg}" stroke="{frame}" stroke-width="1.2"/>'+T(L[tags[1]],'translate(6 11) scale(.2)')+'</g>'
 pips=''.join(f'<path d="M{64+(i-(rank-1)/2)*8} 115l3 3 -3 3 -3 -3Z" fill="{frame}" stroke="{bg}" stroke-width=".6"/>' for i in range(rank))
 # Item icons have no caption/price text. All visuals are standalone and readable at thumbnail size.
 return f'''<svg xmlns="http://www.w3.org/2000/svg" width="192" height="192" viewBox="0 0 128 128" role="img" aria-label="{esc(c['base'])}"><title>{esc(c['base'])}</title><defs><linearGradient id="metal" x1=".10" y1=".04" x2=".88" y2="1">{stops}</linearGradient><linearGradient id="frame" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{frame}"/><stop offset=".55" stop-color="{low}"/><stop offset="1" stop-color="{frame}"/></linearGradient><radialGradient id="bg"><stop offset="0" stop-color="{low}"/><stop offset=".66" stop-color="{bg}"/><stop offset="1" stop-color="#14141e"/></radialGradient><radialGradient id="glow"><stop offset="0" stop-color="{lit}" stop-opacity=".6"/><stop offset="1" stop-color="{lit}" stop-opacity="0"/></radialGradient><style>.m{{fill:url(#metal);stroke:#171523;stroke-width:2.6;stroke-linejoin:round;stroke-linecap:round;paint-order:stroke fill}}.d{{fill:{bg};stroke:#171523;stroke-width:2.1;stroke-linejoin:round}}.h{{fill:{lit};opacity:.94}}.l{{fill:none;stroke:{lit};stroke-width:2.5;stroke-linejoin:round;stroke-linecap:round;opacity:.85}}.hline{{fill:none;stroke:{lit};stroke-width:3.8;stroke-linejoin:round;stroke-linecap:round}}.thick{{fill:none;stroke:{mid};stroke-width:5.8;stroke-linejoin:round;stroke-linecap:round}}.thickdark{{fill:none;stroke:#151522;stroke-width:4.5;stroke-linejoin:round;stroke-linecap:round}}.evenodd{{fill:url(#metal);fill-rule:evenodd;stroke:#171523;stroke-width:2}}</style></defs><rect width="128" height="128" rx="9" fill="#17131e"/><rect x="2" y="2" width="124" height="124" rx="8" fill="url(#frame)"/><rect x="5" y="5" width="118" height="118" rx="6" fill="url(#bg)"/><rect x="8" y="8" width="112" height="112" rx="4" fill="none" stroke="{frame}" stroke-width=".8" opacity=".55"/><ellipse cx="62" cy="57" rx="51" ry="46" fill="url(#glow)" opacity=".42"/>{pattern}<ellipse cx="63" cy="111" rx="35" ry="5" fill="#11101b" opacity=".5"/>{object_art}{badges}{pips}</svg>'''

def pick_reuse(name,byname):
 n=norm(name);a=byname.get(n,[])
 if a:
  # Only existing unambiguous meaningful item image; identical duplicates share path.
  paths={i['img'] for i in a}
  if len(paths)==1:return next(iter(paths))
 if n.startswith('mako stone') or n.startswith('remaining mako stone'):
  for k,docs in byname.items():
   if k.startswith('mako stone') and docs:return docs[0]['img']
 if n.startswith('unicorn horn '):
  a=byname.get('unicorn horn',[]);return a[0]['img'] if a else None
 if n=='a rank material card':
  a=byname.get('material card',[]);return a[0]['img'] if a else None
 return None

def write(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n','utf-8')
def read(p):return json.loads(p.read_text('utf-8'))
def generate(root):
 man=read(root/'module.json');mod=man['id'];ns=man['relationships']['systems'][0]['id'];prefix=f'modules/{mod}/'; artroot=root/'assets/icons/loot';artroot.mkdir(parents=True,exist_ok=True)
 byname=collections.defaultdict(list)
 for p in (root/'_source/sw-items').glob('*.json'):
  d=read(p);ref=d.get('img') or ''
  if ref.startswith(prefix) and (root/ref[len(prefix):]).is_file():byname[norm(d['name'])].append(d)
 loot=[]; byid={};bykey={}; nreused=0; unique_contents={};
 def icon(c,slug):
  path=artroot/c['group']/(safe(slug)+'.svg');path.parent.mkdir(parents=True,exist_ok=True);data=svg(c); path.write_text(data,'utf-8');ref=prefix+path.relative_to(root).as_posix();unique_contents[ref]=hashlib.sha256(re.sub(r'aria-label="[^"]*"|<title>.*?</title>','',data).encode()).hexdigest();return ref
 for p in sorted((root/'_source/sw-monster-loot').glob('*.json')):
  d=read(p)
  if d.get('type')!='item':continue
  f=d['flags'][ns]; key=f['monsterLoot']['key']; card=f.get('data',{}).get('materialCard','');name=d['name'];ref=pick_reuse(name,byname);c=classifier(name,card)
  if ref:nreused+=1
  else:ref=icon(c,key+'-'+d['_id'])
  assert d['_id'] not in byid; byid[d['_id']]=ref;bykey[key]=ref;d['img']=ref;write(p,d);loot.append({'id':d['_id'],'key':key,'name':name,'card':card,'img':ref,'reused':not ref.startswith(prefix+'assets/icons/loot/'),**c})
 assert len(loot)==len(byid)
 empty=icon(classifier('Nothing'),'nothing');nrows=nembedded=nempty=0;unlinked=[]; actors=0
 for p in sorted((root/'_source/sw-monsters').glob('*.json')):
  d=read(p); rows=d.get('system',{}).get('sb',{}).get('loot',[])
  if not rows and not d.get('items'):continue
  updated=False;actors+=1
  for row in rows:
   rid=str(row.get('uuid','')).split('.')[-1]; name=row.get('item','');ref=byid.get(rid)
   if not ref:
    if norm(name)=='nothing' and not rid:ref=empty;nempty+=1
    else:unlinked.append((d['name'],name,rid));continue
   row['img']=ref;nrows+=1;updated=True
  for i in d.get('items',[]):
   f=i.get('flags',{}).get(ns,{}).get('monsterLoot',{}); key=f.get('key'); rid=str(f.get('sourceUuid','')).split('.')[-1];ref=byid.get(rid) or bykey.get(key)
   if key and ref:i['img']=ref;nembedded+=1;updated=True
  if updated:write(p,d)
 assert not unlinked,unlinked
 report={'module':mod,'sourceLoot':len(loot),'newArt':len(loot)-nreused,'reused':nreused,'rows':nrows,'emptyRows':nempty,'embedded':nembedded,'actors':actors,'distinctArtwork':len(set(unique_contents.values())),'records':loot,'emptyImage':empty}
 (artroot/'catalog.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n','utf-8')
 print('Loot art:',{k:v for k,v in report.items() if k!='records'});print('Families:',dict(collections.Counter(c['group'] for c in loot)));print('Review:',[c['name'] for c in loot if c['method']=='review']);return report

def verify(root):
 man=read(root/'module.json');mod=man['id'];ns=man['relationships']['systems'][0]['id'];prefix=f'modules/{mod}/';r=read(root/'assets/icons/loot/catalog.json'); byid={x['id']:x for x in r['records']}; bykey={x['key']:x['img'] for x in r['records']}; nr=ne=nn=0
 local=set()
 for item in r['records']:
  ref=item['img'];assert ref.startswith(prefix); assert (root/ref[len(prefix):]).is_file(),ref
  if not item['reused']:local.add(ref)
 local.add(r['emptyImage'])
 for ref in local:
  path=root/ref[len(prefix):];el=ET.fromstring(path.read_text('utf-8'));assert el.tag.endswith('svg');assert not any(str(x.tag).endswith(('script','foreignObject','image')) or any('href' in k for k in x.attrib) for x in el.iter())
 assert len(local)==r['newArt']+1
 for p in (root/'_source/sw-monster-loot').glob('*.json'):
  d=read(p)
  if d.get('type')=='item':assert d['img']==byid[d['_id']]['img']
 for p in (root/'_source/sw-monsters').glob('*.json'):
  d=read(p)
  for row in d.get('system',{}).get('sb',{}).get('loot',[]):
   rid=str(row.get('uuid','')).split('.')[-1];want=byid[rid]['img'] if rid else r['emptyImage'];assert row.get('img')==want,(d['name'],row);nr+=1;nn+=not bool(rid)
  for i in d.get('items',[]):
   f=i.get('flags',{}).get(ns,{}).get('monsterLoot',{});key=f.get('key');rid=str(f.get('sourceUuid','')).split('.')[-1]
   if key:want=byid[rid]['img'] if rid in byid else bykey[key];assert i['img']==want,(d['name'],i['name']);ne+=1
 assert (nr,ne,nn)==(r['rows'],r['embedded'],r['emptyRows'])
 assert len(byid)==r['sourceLoot'];print(f'PASS loot icons: {len(byid)} canonical items; {nr} rows ({nn} nothing); {ne} embedded copies; {len(local)} original SVG files and {r["reused"]} reused item references.')
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('stage',type=Path);ap.add_argument('--verify-only',action='store_true');a=ap.parse_args()
 if not a.verify_only:generate(a.stage)
 verify(a.stage)
