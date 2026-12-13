"""Import danych z TFS 7.4 (https://github.com/bvsiek/theforgottenserver-7.4) - pliki XML -> dane silnika.

Użycie (z głównego folderu repozytorium):
    python3 narzedzia/import_tfs.py <ścieżka do theforgottenserver-7.4>/server/data

Co robi:
  - potwory: wszystkie monster/*.xml -> data/740/monsters/definitions/*.json
    (HP, doświadczenie, prędkość, atak wręcz, pancerz, ciało, loot, okrzyki, ucieczka, czary zapisane w polu "spells")
  - przedmioty: atrybuty z items/items.xml (waga, atak, obrona, pancerz, slot, typ broni, zasięg, pojemność,
    rozkład, ładunki itd.) nadpisują dane w data/740/items/definitions.json
  - NPC: oferty sklepów z npc/*.xml i npc/scripts/*.lua -> listy towarów NPC na wyspie
  - czary i runy: spells/spells.xml -> data/740/tfs/spells.json (dla przyszłej implementacji czarów)
Spawny na wyspie zostają (te same nazwy potworów dostają te same numery).
"""
import os, sys, json, re, math, glob
import xml.etree.ElementTree as ET

TFS = sys.argv[1]
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'data', '740')
ITEMS_PATH = os.path.join(DATA, 'items', 'definitions.json')
ITEMS = json.load(open(ITEMS_PATH))


def num(v):
    try:
        return int(v)
    except (TypeError, ValueError):
        try:
            return float(v)
        except (TypeError, ValueError):
            return v


def parse_xml(path):
    # Część plików TFS ma śmieci po zamknięciu korzenia albo brak nagłówka - parser bywa wybredny
    text = open(path, encoding='utf-8', errors='replace').read()
    text = re.sub(r'<\?xml[^>]*\?>', '', text).strip()
    return ET.fromstring(text)


# ------------------------------------------------------------------ przedmioty
KNOWN_TYPES = {'container', 'depot', 'door', 'key', 'readable', 'teleport', 'mailbox', 'trashholder', 'magicfield', 'fluidContainer', 'rune', 'splash'}
item_changes = 0
names = {}
for el in parse_xml(os.path.join(TFS, 'items', 'items.xml')).findall('item'):
    if el.get('id'):
        ids = [int(el.get('id'))]
    elif el.get('fromid'):
        ids = list(range(int(el.get('fromid')), int(el.get('toid')) + 1))
    else:
        continue
    attrs = {a.get('key'): num(a.get('value')) for a in el.findall('attribute') if a.get('key')}
    for iid in ids:
        if el.get('name'):
            names[iid] = el.get('name')
        entry = ITEMS.get(str(iid))
        if entry is None:
            continue
        props = entry.get('properties') or {}
        before = json.dumps(props, sort_keys=True)
        for key in ('name', 'article', 'plural'):
            if el.get(key):
                props[key] = el.get(key)
        for key, value in attrs.items():
            if key == 'type':
                # Nie zmieniaj typu, którego silnik już używa (np. "corpse"); dodaj tylko znane typy
                if 'type' not in props and value in KNOWN_TYPES:
                    props['type'] = value
                continue
            if key == 'fluidsource':
                key = 'fluidSource'
            # Depozyt silnika ma własną pojemność (w TFS szafka trzyma tylko skrzynię depozytu)
            if key == 'containerSize' and props.get('type') == 'depot':
                continue
            props[key] = value
        if 'type' not in props and 'corpseType' in props and 'containerSize' in props:
            props['type'] = 'corpse'
        entry['properties'] = props
        if json.dumps(props, sort_keys=True) != before:
            item_changes += 1
json.dump(ITEMS, open(ITEMS_PATH, 'w'), indent=4)

# ------------------------------------------------------------------ potwory
MDIR = os.path.join(DATA, 'monsters', 'definitions')
old_registry = json.load(open(os.path.join(DATA, 'monsters', 'definitions.json')))
old_names = {}
for mid, fn in old_registry.items():
    try:
        old_names[json.load(open(os.path.join(MDIR, fn)))['creatureStatistics']['name'].lower()] = int(mid)
    except Exception:
        pass

RACE = {'blood': 0, 'venom': 1, 'undead': 2}


def max_melee(skill, attack):
    # TFS: Weapons::getMaxMeleeDamage
    return int(math.ceil(skill * (attack * 0.05) + attack * 0.5))


def flat_loot(node, factor=1.0):
    out = []
    for it in node.findall('item'):
        chance = int(it.get('chance', it.get('chance1', '100000'))) / 100000.0 * factor
        children = it.findall('item') + (it.find('inside').findall('item') if it.find('inside') is not None else [])
        if children:
            holder = ET.Element('x')
            for c in children:
                holder.append(c)
            out += flat_loot(holder, chance)
            continue
        iid = int(it.get('id', 0))
        if str(iid) not in ITEMS:
            continue
        entry = {'id': iid, 'probability': round(min(1.0, chance), 5)}
        countmax = int(it.get('countmax', '1'))
        if countmax > 1:
            entry.update(min=1, max=countmax)
        out.append(entry)
    return out


monsters = {}
for path in sorted(glob.glob(os.path.join(TFS, 'monster', '*.xml'))):
    if os.path.basename(path) == 'monsters.xml':
        continue
    try:
        r = parse_xml(path)
    except ET.ParseError as error:
        print('pomijam', os.path.basename(path), error)
        continue
    if r.tag != 'monster':
        continue
    name = r.get('name')
    health = r.find('health'); look = r.find('look'); defenses = r.find('defenses')
    flags = {}
    for f in r.findall('flags/flag'):
        flags.update({k: num(v) for k, v in f.attrib.items()})
    melee = 0; interval = 2000; spells = []
    for a in r.findall('attacks/attack'):
        attrs = {k: num(v) for k, v in a.attrib.items()}
        if attrs.get('name') == 'melee':
            if 'skill' in attrs and 'attack' in attrs:
                melee = max(melee, max_melee(attrs['skill'], attrs['attack']))
            elif 'max' in attrs:
                melee = max(melee, abs(int(attrs['max'])))
            interval = attrs.get('interval', interval)
        else:
            attrs['attributes'] = {b.get('key'): b.get('value') for b in a.findall('attribute')}
            spells.append(attrs)
    defense_spells = [{k: num(v) for k, v in d.attrib.items()} for d in r.findall('defenses/defense')]
    voices = [v.get('sentence') for v in r.findall('voices/voice') if v.get('sentence')]
    loot = flat_loot(r.find('loot')) if r.find('loot') is not None else []
    corpse = int(look.get('corpse', 0)) if look is not None else 0
    data = {
        'creatureStatistics': {
            'name': name[:1].upper() + name[1:],
            'health': int(health.get('max', health.get('now', 1))) if health is not None else 1,
            'maxHealth': int(health.get('max', health.get('now', 1))) if health is not None else 1,
            'mana': 0, 'maxMana': 0,
            'attack': melee,
            'attackSlowness': max(1, round(int(interval) / 50)),
            'attackSpeed': max(1, round(int(interval) / 50)),
            'defense': int(defenses.get('armor', 0)) if defenses is not None else 0,
            # TFS 7.4 ma prędkości w starej skali (podwójne); silnik używa obecnych wzorów Tibii
            'speed': max(10, round(int(r.get('speed', 100)) / 2)),
            'outfit': {'id': int(look.get('type', 0)) if look is not None and look.get('type') else 0}
        },
        'fluidType': RACE.get(r.get('race', 'blood'), 0),
        'experience': int(r.get('experience', 0)),
        'corpse': corpse if str(corpse) in ITEMS else 2813,
        'behaviour': {
            'type': 2 if flags.get('hostile', 1) == 1 else 0,
            'fleeHealth': int(flags.get('runonhealth', 0)),
            'openDoors': False,
            'senseInvisible': False
        },
        'loot': loot,
        # Dane TFS, których silnik jeszcze nie używa (czary potworów, odporności, obrona)
        'tfs': {
            'nameDescription': r.get('nameDescription'),
            'race': r.get('race'),
            'armor': int(defenses.get('armor', 0)) if defenses is not None else 0,
            'defense': int(defenses.get('defense', 0)) if defenses is not None else 0,
            'spells': spells,
            'defenseSpells': defense_spells,
            'immunities': [k for i in r.findall('immunities/immunity') for k, v in i.attrib.items() if v == '1'],
            'elements': {k: num(v) for e in r.findall('elements/element') for k, v in e.attrib.items()},
            'flags': flags,
            'summonCost': int(r.get('manacost', 0))
        }
    }
    if voices:
        data['behaviour']['sayings'] = {'texts': voices, 'slowness': 300, 'chance': 0.75}
    monsters[name.lower()] = data

# Te same numery dla potworów, które już są na wyspie (spawny ich używają)
for f in glob.glob(os.path.join(MDIR, '*.json')):
    os.remove(f)
registry = {}
used = set()
for lname, mid in sorted(old_names.items(), key=lambda kv: kv[1]):
    if lname in monsters:
        registry[mid] = lname; used.add(lname)
next_id = max(registry) + 1 if registry else 0
for lname in sorted(monsters):
    if lname not in used:
        registry[next_id] = lname; next_id += 1
reg_json = {}
for mid in sorted(registry):
    lname = registry[mid]
    fn = re.sub(r'[^a-z0-9]+', '-', lname).strip('-') + '.json'
    json.dump(monsters[lname], open(os.path.join(MDIR, fn), 'w'), indent=2)
    reg_json[str(mid)] = fn
json.dump(reg_json, open(os.path.join(DATA, 'monsters', 'definitions.json'), 'w'), indent=2)

# ------------------------------------------------------------------ czary i runy (spis)
spells = []
for el in parse_xml(os.path.join(TFS, 'spells', 'spells.xml')):
    if el.tag not in ('instant', 'rune', 'conjure'):
        continue
    entry = {'kind': el.tag}
    entry.update({k: num(v) for k, v in el.attrib.items()})
    entry['vocations'] = [v.get('name') for v in el.findall('vocation')]
    spells.append(entry)
os.makedirs(os.path.join(DATA, 'tfs'), exist_ok=True)
json.dump(spells, open(os.path.join(DATA, 'tfs', 'spells.json'), 'w'), indent=1)

# ------------------------------------------------------------------ sklepy NPC z TFS
shops = {}
for path in glob.glob(os.path.join(TFS, 'npc', '*.xml')):
    try:
        r = parse_xml(path)
    except ET.ParseError:
        continue
    params = {p.get('key'): p.get('value') for p in r.findall('parameters/parameter')}
    offers = []
    for part in (params.get('shop_buyable') or '').split(';'):
        bits = part.split(',')
        if len(bits) >= 3:
            offers.append({'name': bits[0].strip(), 'id': int(bits[1]), 'price': int(bits[2])})
    script = r.get('script')
    if script and os.path.exists(os.path.join(TFS, 'npc', 'scripts', script)):
        for m in re.finditer(r"addBuyableItem\(\{'([^']+)'\},\s*(\d+),\s*(\d+)(?:,\s*(\d+))?", open(os.path.join(TFS, 'npc', 'scripts', script)).read()):
            offers.append({'name': m.group(1), 'id': int(m.group(2)), 'price': int(m.group(3))})
    if offers:
        shops[r.get('name')] = offers
json.dump(shops, open(os.path.join(DATA, 'tfs', 'shops.json'), 'w'), indent=1)

# Towary NPC z TFS trafiają do NPC na wyspie: narzędzia -> Zielarka, broń dystansowa -> Kowal, runy -> Kapłanka
TARGET = {'Riona': 'zielarka', 'Tyoric': 'kowal', 'Eryn': 'kaplanka', 'Deruno': 'skryba'}
for tfs_name, slug in TARGET.items():
    path = os.path.join(DATA, 'npcs', 'definitions', slug + '.json')
    if tfs_name not in shops or not os.path.exists(path):
        continue
    npc = json.load(open(path))
    items = npc['conversation'].setdefault('trade', {}).setdefault('items', [])
    by_id = {o['id']: o for o in items}
    for offer in shops[tfs_name]:
        if str(offer['id']) not in ITEMS:
            continue
        by_id[offer['id']] = {'name': offer['name'].title(), 'id': offer['id'], 'price': offer['price'], 'sell': True}
    npc['conversation']['trade']['items'] = list(by_id.values())
    script = os.path.join(DATA, 'npcs', 'definitions', 'script', slug + '.js')
    if os.path.exists(script):
        s = open(script).read()
        if 'case "trade":' not in s:
            s = s.replace('  switch(message) {\n', '''  switch(message) {
    case "trade":
    case "handel":
    case "oferta":
      this.respond("Prosze, oto moj towar.");
      return this.tradeHandler.openTradeWindow(player);
''', 1)
            open(script, 'w').write(s)
    json.dump(npc, open(path, 'w'), indent=2, ensure_ascii=False)

print('przedmioty zmienione: %d, potwory: %d, czary/runy: %d, sklepy NPC: %s' % (item_changes, len(reg_json), len(spells), ', '.join('%s (%d)' % (k, len(v)) for k, v in shops.items())))
