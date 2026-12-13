"""Konwertuje mapa.json (Wyspa Początku) na świat dla silnika Forby/Tibia74-JS-Engine:
OTBM, potwory, spawny, NPC i plik z przypisaniem grafik (dla build_sprites.py)."""
import json, struct, random, os, sys, xml.etree.ElementTree as ET
MAPA, ENGINE, OTHIRE, POTWORY, OUTDIR = sys.argv[1:6]
M = json.load(open(MAPA)); W, H = M['szerokosc'], M['wysokosc']
S = [list(r) for r in M['pietra']['7']]; U = [list(r) for r in M['pietra']['8']]
OX, OY = 100, 100
DEF = json.load(open(os.path.join(ENGINE, 'data/740/items/definitions.json')))
WALK = set(M['chodliwe']); rnd = random.Random(74)
# fix stairs alignment: going down lands south of '<'; going up lands north of '>'
from collections import deque
def comp_size(G, sx, sy, stop):
    seen = {(sx, sy)}; q = deque([(sx, sy)])
    while q and len(seen) < 30:
        x, y = q.popleft()
        for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if (nx, ny) not in seen and (nx, ny) != stop and 0 <= nx < W and 0 <= ny < H and G[ny][nx] in WALK and G[ny][nx] not in '<>g':
                seen.add((nx, ny)); q.append((nx, ny))
    return len(seen)
def connect(G, sx, sy, stop, fill):
    # carve the shortest path from (sx,sy) to a walkable area that is not a tiny pocket
    if G[sy][sx] not in WALK: G[sy][sx] = fill
    if comp_size(G, sx, sy, stop) >= 30: return
    prev = {(sx, sy): None}; q = deque([(sx, sy)])
    while q:
        x, y = q.popleft()
        if (x, y) != (sx, sy) and G[y][x] in WALK and G[y][x] not in '<>g' and comp_size(G, x, y, stop) >= 30:
            while prev[(x, y)] is not None:
                if G[y][x] not in WALK: G[y][x] = fill
                x, y = prev[(x, y)]
            return
        for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if (nx, ny) not in prev and (nx, ny) != stop and 2 <= nx < W - 2 and 2 <= ny < H - 2 and G[ny][nx] not in '~#+DA$<>g':
                prev[(nx, ny)] = (x, y); q.append((nx, ny))
for y in range(H):
    for x in range(W):
        if S[y][x] in '>g' and U[y][x] == '<':
            connect(U, x, y + 1, (x, y), 'o' if U[y][x - 1] != 's' and U[y - 1][x] != 's' else 's')
            connect(S, x, y - 1, (x, y), ':')
# temple tiles (protection zone) = interior of first building (around altar)
ax, ay = [(x, y) for y in range(H) for x in range(W) if S[y][x] == 'A'][0]
def flood_interior(x0, y0):
    seen = set(); st = [(x0, y0)]
    while st:
        x, y = st.pop()
        if (x, y) in seen or S[y][x] not in '_AD$': continue
        seen.add((x, y)); st += [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]
    return seen
PZ = flood_interior(ax, ay + 1)
# item ids
G = dict(grass=268, flowers=108, sand=104, road=103, deep=493, shallow=495, swamp=531, wood=405, marble=967, door=448, pier=449,
         stairs_down=410, stairs_up=1385, cave=351, sewer=415, wall=371, cave_wall=372, fence=1533, altar=2606, locker=2589,
         trees=[2700, 2712, 2767], rocks=[1285, 1286, 1287])
def tile_items(c, z, x, y):
    if z == 7:
        if c == '~': return [G['deep']]
        if c == '≈': return [G['shallow']]
        if c == ',': return [G['sand']]
        if c == '.': return [G['grass']]
        if c == 'f': return [G['flowers']]
        if c == ':': return [G['road']]
        if c == 'T': return [G['grass'], rnd.choice(G['trees'])]
        if c == '^': return [G['grass'], rnd.choice(G['rocks'])]
        if c == '"': return [G['swamp']]
        if c == '#': return [G['wood'], G['wall']]
        if c == '_': return [G['marble'] if (x, y) in PZ else G['wood']]
        if c == 'D': return [G['door']]
        if c == '=': return [G['pier']]
        if c in '>g': return [G['stairs_down']]
        if c == 'A': return [G['marble'], G['altar']]
        if c == '$': return [G['wood'], G['locker']]
        if c == '+': return [G['grass'], G['fence']]
    else:
        if c == 'o': return [G['cave']]
        if c == 's': return [G['sewer']]
        if c == '<': return [G['cave'], G['stairs_up']]
        if c == 'X':
            near = any(0 <= x + dx < W and 0 <= y + dy < H and U[y + dy][x + dx] in WALK for dx in (-1, 0, 1) for dy in (-1, 0, 1))
            return [G['cave'], G['cave_wall']] if near else None
    return None
for gid in [v for k, v in G.items() if isinstance(v, int)] + G['trees'] + G['rocks']: assert str(gid) in DEF, gid
# ---------------- OTBM writer
def esc(b):
    out = bytearray()
    for ch in b:
        if ch in (0xFD, 0xFE, 0xFF): out.append(0xFD)
        out.append(ch)
    return bytes(out)
class Node:
    def __init__(s, typ, props=b''): s.typ, s.props, s.kids = typ, props, []
    def add(s, n): s.kids.append(n); return n
    def bytes(s):
        return b'\xfe' + esc(bytes([s.typ]) + s.props) + b''.join(k.bytes() for k in s.kids) + b'\xff'
def s16(t): b = t.encode('latin-1'); return struct.pack('<H', len(b)) + b
root = Node(0, struct.pack('<IHHII', 0, 512, 512, 1, 1))  # version, width, height, items major/minor (7.40 = 1,1)
md = root.add(Node(2, bytes([1]) + s16('Wyspa Poczatku - autorska mapa startowa')))
areas = {}
ntiles = 0
for z, grid in ((7, S), (8, U)):
    for y in range(H):
        for x in range(W):
            items = tile_items(grid[y][x], z, x, y)
            if not items: continue
            wx, wy = OX + x, OY + y; key = (wx & 0xFF00, wy & 0xFF00, z)
            if key not in areas: areas[key] = md.add(Node(4, struct.pack('<HHB', *key)))
            pz = z == 7 and (x, y) in PZ
            props = bytes([wx & 0xFF, wy & 0xFF])
            if pz: props += bytes([3]) + struct.pack('<I', 1)
            props += bytes([9]) + struct.pack('<H', items[0])
            t = areas[key].add(Node(5, props))
            for it in items[1:]: t.add(Node(6, struct.pack('<H', it)))
            ntiles += 1
towns = md.add(Node(12)); temple = (OX + ax, OY + ay + 1, 7)
towns.add(Node(13, struct.pack('<I', 1) + s16('Wioska') + struct.pack('<HHB', *temple)))
os.makedirs(OUTDIR, exist_ok=True); json.dump({'7': [''.join(r) for r in S], '8': [''.join(r) for r in U]}, open(os.path.join(OUTDIR, 'grids.json'), 'w'))
open(os.path.join(OUTDIR, 'wyspa.otbm'), 'wb').write(b'\0\0\0\0' + root.bytes())
# engine z is 15 - otbm z: surface 7 -> 8
def epos(x, y, z): return {'x': OX + x, 'y': OY + y, 'z': 15 - z}
# ---------------- monsters
P = {m['name']: m for m in json.load(open(POTWORY))}
NAMES = ['rat', 'cave rat', 'rabbit', 'deer', 'snake', 'spider', 'bug', 'wolf', 'troll', 'poison spider', 'bear', 'orc', 'skeleton', 'rotworm', 'minotaur']
mons, mon_ids, corpses = {}, {}, {}
# TibiaWiki (Summoned Creature / List of Creatures): hp, exp, speed (obecna skala), maks. obrażenia
WIKI = {'rat': (20, 5, 67, 8), 'cave rat': (30, 10, 75, 10), 'rabbit': (15, 0, 90, 0), 'deer': (25, 0, 98, 1), 'snake': (15, 10, 60, 9),
        'spider': (20, 12, 76, 9), 'bug': (29, 18, 80, 23), 'wolf': (25, 18, 82, 17), 'troll': (50, 20, 63, 15), 'poison spider': (26, 22, 80, 22),
        'bear': (80, 23, 78, 25), 'orc': (70, 25, 75, 35), 'skeleton': (50, 35, 77, 30), 'rotworm': (65, 40, 58, 40), 'minotaur': (100, 50, 84, 45)}
WIKI = {k: dict(zip(('hp', 'exp', 'speed', 'maxdmg'), v)) for k, v in WIKI.items()}
for i, n in enumerate(NAMES):
    m = P[n]; r = ET.parse(os.path.join(OTHIRE, 'data/monster/%s.xml' % n)).getroot(); look = r.find('look')
    lt, corpse = int(look.get('type')), int(look.get('corpse'))
    melee = [a for a in m['attacks'] if a.get('name') == 'melee']
    loot = []
    def flat(lst):
        for e in lst:
            if e.get('contains'): yield from flat(e['contains'])
            else: yield e
    for e in flat(m['loot']):
        if str(e['item_id']) not in DEF: continue
        l = {'id': e['item_id'], 'probability': round(min(1, e['chance_pct'] / 100), 4)}
        if e.get('count_max', 1) > 1: l.update(min=1, max=e['count_max'])
        loot.append(l)
    hostile = n not in ('rabbit', 'deer')
    w = WIKI[n]
    d = {'creatureStatistics': {'name': n.title(), 'health': w['hp'], 'maxHealth': w['hp'], 'mana': 0, 'maxMana': 0,
                                'attack': w['maxdmg'], 'attackSlowness': 40, 'attackSpeed': 40,
                                'defense': m['armor'], 'speed': w['speed'], 'outfit': {'id': lt}},
         'fluidType': 0 if n not in ('bug', 'spider', 'poison spider') else 1, 'experience': w['exp'], 'corpse': corpse if str(corpse) in DEF else 2813,
         'behaviour': {'type': 2 if hostile else 0, 'fleeHealth': m['flags'].get('runonhealth', 0), 'openDoors': False, 'senseInvisible': False},
         'loot': loot}
    if m['voices']: d['behaviour']['sayings'] = {'texts': m['voices'], 'slowness': 300, 'chance': 0.75}
    fn = n.replace(' ', '-') + '.json'; mons[str(i)] = fn; mon_ids[n] = i; corpses[d['corpse']] = lt
    json.dump(d, open(os.path.join(OUTDIR, 'monsters', fn) if os.path.isdir(os.path.join(OUTDIR, 'monsters')) else (os.makedirs(os.path.join(OUTDIR, 'monsters')) or os.path.join(OUTDIR, 'monsters', fn)), 'w'), indent=2)
json.dump(mons, open(os.path.join(OUTDIR, 'monsters.json'), 'w'), indent=2)
# ---------------- spawns
sp = [{'mid': mon_ids[s['potwor']], 'name': s['potwor'], 'position': epos(s['x'], s['y'], s['z']), 'radius': s['promien'], 'amount': s['ilosc'], 'respawnTime': s['respawn_s']} for s in M['spawny']]
json.dump(sp, open(os.path.join(OUTDIR, 'spawns.json'), 'w'), indent=1)
# ---------------- sprite plan for map ids
items = {str(G['grass']): ['tiles', ['grass0', 'grass1', 'grass2', 'grass3', 'grass4', 'grass5']], str(G['flowers']): ['named', 'flowers'], str(G['sand']): ['sand'],
         str(G['road']): ['tile', 'sand'], str(G['deep']): ['named', 'deep'], str(G['shallow']): ['named', 'shallow'], str(G['swamp']): ['named', 'swamp'],
         str(G['wood']): ['tile', 'planks'], str(G['marble']): ['tile', 'floor_temple'], str(G['door']): ['named', 'door'], str(G['pier']): ['tile', 'planks'],
         str(G['stairs_down']): ['named', 'stairs_down'], str(G['stairs_up']): ['named', 'stairs_up'], str(G['cave']): ['named', 'cave_floor'], str(G['sewer']): ['tile', 'floor_stone'],
         str(G['wall']): ['tile', 'wall'], str(G['cave_wall']): ['named', 'cave_wall'], str(G['fence']): ['named', 'fence'], str(G['altar']): ['named', 'altar'], str(G['locker']): ['icon', 'chest'],
         '2700': ['tile', 'tree0'], '2712': ['tile', 'pine0'], '2767': ['tile', 'tree2'], '1285': ['tile', 'rock0'], '1286': ['tile', 'rock1'], '1287': ['tile', 'rock2'], '2016': ['proc', 'splash', [160, 25, 25]]}
json.dump({'items': items, 'corpses': {str(k): v for k, v in corpses.items()}}, open(os.path.join(OUTDIR, 'map_ids.json'), 'w'), indent=1)
# ---------------- NPCs
info = {'temple': epos(ax, ay + 1, 7), 'npcs': [dict(n, pos=epos(n['x'], n['y'] + 1, 7)) for n in M['npc']], 'tiles': ntiles}
json.dump(info, open(os.path.join(OUTDIR, 'info.json'), 'w'), indent=1)
print('tiles', ntiles, 'areas', len(areas), 'temple', info['temple'], 'monsters', len(mons), 'spawns', len(sp))
# ---------------- places for /waypoint and NPC definitions
places = {'wioska': epos(ax, ay + 1, 7)}
for k, v in M['miejsca'].items():
    places[k.replace('_', '-')] = epos(v['x'], v['y'] + 1, 7) if k != 'przystan' else epos(v['x'] - 1, v['y'], 7)
SCRIPT = '''module.exports = function npc() {

  // Zdarzenia rozmowy
  this.setBaseState(baseTalkState);

  this.on("focus", player => this.say("%(hello)s".format(player.getProperty(CONST.PROPERTIES.NAME))));
  this.on("defocus", player => this.say("Do zobaczenia!"));
  this.on("exit", player => this.say("Hmpf, nawet sie nie pozegnal."));
  this.on("regreet", player => this.say("Tak, %%s?".format(player.getProperty(CONST.PROPERTIES.NAME))));
  this.on("idle", player => this.say("No coz, nastepny prosze."));
  this.on("busy", player => this.say("Chwileczke, %%s, rozmawiam juz z kims.".format(player.getProperty(CONST.PROPERTIES.NAME))));

}

function baseTalkState(state, player, message) {

  switch(message) {
%(cases)s
  }

}
'''
TRADE_CASE = '''    case "trade":
    case "handel":
    case "oferta":
      this.respond("Prosze, oto moj towar.");
      return this.tradeHandler.openTradeWindow(player);'''
HEAL_CASE = '''    case "heal":
    case "ulecz":
    case "lecz":
      if(player.getProperty(CONST.PROPERTIES.HEALTH) < 65) {
        player.setFull(CONST.PROPERTIES.HEALTH);
        return this.respond("Niech cie bogowie strzega, %s. Twoje rany sa uleczone.".format(player.getProperty(CONST.PROPERTIES.NAME)));
      }
      return this.respond("Nie wygladasz zle, %s. Nie moge ci pomoc.".format(player.getProperty(CONST.PROPERTIES.NAME)));'''
RO = {'Kapłanka Wiesława': ('kaplanka', 'Kaplanka Wieslawa', 58, 'Witaj w swiatyni, %s. Jesli jestes ranny, powiedz \\\\"ulecz\\\\".', [], HEAL_CASE,
                            {'swiatynia': 'To tu odradzaja sie polegli bohaterowie wyspy.', 'wyspa': 'To Wyspa Poczatku. Gdy osiagniesz 8 poziom, Kapitan Zbyszek zabierze cie na kontynent.', 'job': 'Jestem kaplanka tej swiatyni. Lecze rannych.'},
                            ['Ranni? Przyjdzcie do swiatyni!']),
      'Kowal Bogdan': ('kowal', 'Kowal Bogdan', 59, 'Witaj w kuzni, %s! Chcesz zobaczyc moja \\\\"oferte\\\\"?', [('dagger', 5), ('hand axe', 8), ('spear', 10), ('rapier', 15), ('axe', 20), ('sabre', 25), ('short sword', 30), ('mace', 90)], TRADE_CASE,
                       {'job': 'Kuje bron dla mlodych poszukiwaczy przygod.', 'bron': 'Mam sztylety, topory, szable i miecze. Zapytaj o \\\\"oferte\\\\".'}, ['Dobra bron to podstawa!']),
      'Zbrojmistrzyni Hela': ('zbrojmistrzyni', 'Zbrojmistrzyni Hela', 60, 'Witaj, %s. Potrzebujesz zbroi? Zapytaj o \\\\"oferte\\\\".', [('leather helmet', 11), ('leather armor', 22), ('leather legs', 9), ('leather boots', 10), ('studded helmet', 58), ('chain helmet', 49), ('studded armor', 90), ('wooden shield', 13), ('studded shield', 47), ('jacket', 9), ('coat', 7), ('doublet', 14)], TRADE_CASE,
                              {'job': 'Sprzedaje zbroje, helmy i tarcze.'}, ['Bez zbroi daleko nie zajdziesz!']),
      'Zielarka Jagna': ('zielarka', 'Zielarka Jagna', 61, 'Dzien dobry, %s! Mam jedzenie i narzedzia. Zapytaj o \\\\"oferte\\\\".', [('bread', 3), ('cheese', 5), ('ham', 8), ('meat', 5), ('torch', 2), ('rope', 45), ('shovel', 9), ('backpack', 9), ('bag', 4), ('fishing rod', 140), ('worm', 1)], TRADE_CASE,
                         {'job': 'Zbieram ziola i sprzedaje zapasy na wyprawy.', 'lina': 'Lina przyda ci sie w jaskiniach.'}, ['Swieze jedzenie, tanio!']),
      'Skryba Lech': ('skryba', 'Skryba Lech', 62, 'Witaj, %s. Twoj depozyt stoi obok, mozesz z niego korzystac.', [], '',
                      {'depozyt': 'Skrzynia obok mnie to twoj depozyt. Rzeczy w niej sa bezpieczne.', 'job': 'Pilnuje depozytow mieszkancow wyspy.'}, []),
      'Kapitan Zbyszek': ('kapitan', 'Kapitan Zbyszek', 63, 'Ahoj, %s! Szukasz rejsu?', [], '',
                          {'rejs': 'Zabiore cie na kontynent, gdy osiagniesz 8 poziom. Ale to jeszcze nie teraz, statek w naprawie.', 'kontynent': 'Na kontynencie czekaja wieksze przygody i grozniejsze potwory.', 'job': 'Jestem kapitanem statku.'},
                          ['Kto plynie na kontynent?'])}
npcs = []
for n in M['npc']:
    slug, name, look, hello, offers, case, kw, shouts = RO[n['name']]
    npcs.append({'slug': slug, 'name': name, 'look': look, 'pos': epos(n['x'], n['y'] + (1 if slug != 'kapitan' else 0), 7) if slug != 'kapitan' else epos(n['x'] - 1, n['y'], 7),
                 'sprzedaje': offers, 'slowa': kw, 'okrzyki': shouts, 'script': SCRIPT % {'hello': hello.replace('\\\\', '\\'), 'cases': case}})
json.dump(npcs, open(os.path.join(OUTDIR, 'npcs.json'), 'w'), indent=1, ensure_ascii=False)
for n in npcs:
    if n['slug'] != 'kapitan': places[n['slug']] = dict(n['pos'], y=n['pos']['y'] + 1)
json.dump(places, open(os.path.join(OUTDIR, 'places.json'), 'w'), indent=1)
