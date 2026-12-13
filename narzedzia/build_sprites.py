"""Buduje nowy Tibia.spr: wszystkie grafiki zastąpione wycinkami Shade'a (sprites.png z Ostępów)
albo prostymi grafikami rysowanymi w kodzie. Tibia.dat zostaje (to tylko opis budowy obiektów)."""
import json, os, struct, sys, math, random
from PIL import Image, ImageDraw, ImageOps, ImageEnhance
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import dat74
DAT, DEFS, ATLAS, META, OUT, MAPIDS = sys.argv[1:7]
ORIG_SPR = sys.argv[7] if len(sys.argv) > 7 else None
d = dat74.parse(DAT); O = d['objs']; IC, OC, EC, DC = d['counts']
D = json.load(open(DEFS)); META = json.load(open(META)); A = Image.open(ATLAS).convert('RGBA')
MAP = json.load(open(MAPIDS))  # id -> painter spec from map converter
T = 16
def cut(x, y, w=16, h=16): return A.crop((x, y, x + w, y + h))
def up(im): return im.resize((32, 32), Image.NEAREST)
def tint(im, rgb, amount=0.65):
    r, g, b, a = im.split(); gray = ImageOps.grayscale(im.convert('RGB'))
    col = Image.merge('RGB', [gray.point(lambda v, c=c: int(v * c / 255 * 1.25)) for c in rgb])
    out = Image.blend(im.convert('RGB'), col, amount).convert('RGBA'); out.putalpha(a); return out
def tile(name): x, y = META['tiles'][name]; return cut(x, y)
def icon(name): x, y = META['icons'][name]; return cut(x, y)
def blank(): return Image.new('RGBA', (16, 16), (0, 0, 0, 0))
# ---------- procedural 16px art
def px(draw_fn):
    im = blank(); dr = ImageDraw.Draw(im); draw_fn(dr); return im
def noise_tile(base, spread, seed, dots=None):
    r = random.Random(seed); im = Image.new('RGBA', (16, 16), base + (255,))
    for y in range(16):
        for x in range(16):
            v = r.randint(-spread, spread); im.putpixel((x, y), tuple(max(0, min(255, c + v)) for c in base) + (255,))
    if dots:
        for _ in range(dots[0]): im.putpixel((r.randrange(16), r.randrange(16)), dots[1] + (255,))
    return im
def stairs_down():
    im = tile('floor_cave').copy(); dr = ImageDraw.Draw(im)
    for i, c in enumerate([(70, 60, 50), (50, 42, 36), (32, 26, 22), (16, 12, 10)]): dr.rectangle([2 + i, 2 + 3 * i, 13 - i, 4 + 3 * i], fill=c)
    return im
def stairs_up():
    im = blank(); dr = ImageDraw.Draw(im)
    for i, c in enumerate([(150, 135, 110), (170, 155, 128), (190, 176, 150), (210, 198, 172)]): dr.rectangle([2, 12 - 3 * i, 13, 14 - 3 * i], fill=c, outline=(90, 80, 65))
    return im
def fence(): return px(lambda dr: (dr.rectangle([1, 3, 3, 15], fill=(120, 85, 50)), dr.rectangle([12, 3, 14, 15], fill=(120, 85, 50)), dr.rectangle([0, 6, 15, 7], fill=(150, 110, 70)), dr.rectangle([0, 11, 15, 12], fill=(150, 110, 70))))
def altar(): return px(lambda dr: (dr.rectangle([2, 6, 13, 14], fill=(235, 235, 225), outline=(150, 150, 140)), dr.rectangle([6, 2, 9, 6], fill=(240, 200, 60))))
def flowers():
    im = tile('grass1').copy(); r = random.Random(7)
    for _ in range(6):
        x, y = r.randrange(1, 15), r.randrange(1, 15); im.putpixel((x, y), r.choice([(240, 90, 90, 255), (250, 230, 80, 255), (230, 230, 250, 255)]))
    return im
def swamp(): return tint(tile('grass2'), (90, 110, 60), 0.6)
def snake(f=0): return px(lambda dr: [dr.rectangle([2 + i * 2, 8 + int(2 * math.sin(i + f)), 3 + i * 2, 10 + int(2 * math.sin(i + f))], fill=(90, 170, 60)) for i in range(6)] + [dr.rectangle([13, 6 + int(2 * math.sin(6 + f)), 15, 9 + int(2 * math.sin(6 + f))], fill=(60, 130, 40))])
def worm(f=0): return px(lambda dr: [dr.ellipse([1 + i * 3, 8 + (i + f) % 2, 5 + i * 3, 12 + (i + f) % 2], fill=(205, 130, 140), outline=(150, 80, 95)) for i in range(4)])
def armor_icon(kind, col):
    def f(dr):
        o = tuple(max(0, c - 60) for c in col)
        if kind == 'head': dr.pieslice([3, 3, 12, 14], 180, 360, fill=col, outline=o); dr.rectangle([3, 8, 12, 10], fill=col, outline=o)
        elif kind == 'body': dr.polygon([(3, 3), (12, 3), (14, 6), (12, 7), (12, 14), (3, 14), (3, 7), (1, 6)], fill=col, outline=o)
        elif kind == 'legs': dr.rectangle([4, 2, 11, 6], fill=col, outline=o); dr.rectangle([4, 6, 7, 14], fill=col, outline=o); dr.rectangle([8, 6, 11, 14], fill=col, outline=o)
        elif kind == 'feet': dr.rectangle([3, 6, 6, 12], fill=col, outline=o); dr.rectangle([3, 11, 8, 14], fill=col, outline=o); dr.rectangle([9, 6, 12, 12], fill=col, outline=o); dr.rectangle([9, 11, 14, 14], fill=col, outline=o)
        elif kind == 'ring': dr.ellipse([4, 5, 11, 12], outline=col, width=2)
        elif kind == 'amulet': dr.arc([3, 1, 12, 10], 0, 180, fill=(200, 200, 200)); dr.ellipse([6, 9, 10, 13], fill=col)
        elif kind == 'rune': dr.rectangle([3, 3, 12, 12], fill=(120, 120, 120), outline=(70, 70, 70)); dr.line([5, 10, 7, 5, 10, 10], fill=col, width=2)
        elif kind == 'missile': dr.line([4, 12, 12, 4], fill=col, width=2)
        elif kind == 'key': dr.ellipse([2, 5, 7, 10], outline=col, width=2); dr.line([7, 8, 14, 8], fill=col, width=2); dr.line([12, 8, 12, 11], fill=col)
        elif kind == 'thing': dr.rectangle([4, 5, 11, 13], fill=col, outline=o)
        elif kind == 'splash': dr.ellipse([3, 7, 13, 13], fill=col); dr.ellipse([10, 4, 13, 7], fill=col)
        elif kind == 'field': dr.ellipse([1, 4, 14, 15], fill=col + (170,))
    return px(f)
MAT = [('golden', (230, 190, 60)), ('gold', (230, 190, 60)), ('crown', (230, 190, 60)), ('brass', (200, 160, 70)), ('copper', (190, 110, 60)), ('leather', (150, 100, 60)), ('studded', (130, 95, 65)),
       ('chain', (170, 170, 175)), ('scale', (150, 160, 150)), ('plate', (200, 200, 210)), ('steel', (190, 195, 205)), ('iron', (160, 160, 165)), ('dragon', (80, 150, 80)), ('blue', (80, 110, 200)),
       ('dwarven', (170, 140, 90)), ('viking', (180, 170, 150)), ('legion', (175, 175, 180)), ('crusader', (210, 210, 220)), ('knight', (190, 190, 200)), ('jacket', (110, 130, 170)), ('coat', (120, 90, 140)), ('doublet', (170, 60, 60))]
def mat(name):
    for k, c in MAT:
        if k in name: return c
    return (160, 140, 120)
FOOD = ('meat', 'ham', 'cheese', 'bread', 'fish', 'apple', 'banana', 'carrot', 'egg', 'roll', 'cookie', 'pear', 'melon', 'pumpkin', 'grape', 'mushroom', 'cherry', 'orange', 'corncob', 'cake', 'salmon', 'dragon ham')
# ---------- characters
def char_frame(name, row, f, mirror=False, tint_rgb=None, amount=0.65):
    c = META['chars'][name]; frames = c['frames'][row]; f = f % frames
    im = cut(c['x'] + 16 * f, c['y'] + 16 * row)
    if tint_rgb: im = tint(im, tint_rgb, amount)
    return ImageOps.mirror(im) if mirror else im
def char_painter(name, tint_rgb=None, amount=0.65, proc=None):
    # dir: 0 N, 1 E, 2 S, 3 W ; frame 0 idle
    def paint(frame, dirn):
        if proc: return proc(frame)
        c = META['chars'][name]; w = c['walk']; side_mirror = c['side_faces'] != 'right'
        row = {0: w['up'], 2: w['down'], 1: w['side'], 3: w['side']}[dirn]
        mirror = (dirn == 3) != side_mirror
        return char_frame(name, row, frame, mirror, tint_rgb, amount)
    return paint
MON = {  # looktype -> painter
    21: char_painter('rat'), 56: char_painter('rat', (120, 90, 60), 0.55), 74: char_painter('rat', (250, 250, 250), 0.85), 31: char_painter('wolf', (190, 140, 80), 0.7),
    27: char_painter('wolf'), 16: char_painter('wolf', (110, 70, 40), 0.8), 28: char_painter(None, proc=lambda f: snake(f)), 26: char_painter(None, proc=lambda f: worm(f)),
    30: char_painter('spider'), 36: char_painter('spider', (120, 220, 60), 0.75), 45: char_painter('spider', (210, 130, 40), 0.75), 15: char_painter('troll'),
    5: char_painter('orc'), 33: char_painter('goblin', (235, 230, 210), 0.9), 25: char_painter('orc', (150, 70, 50), 0.75), 57: char_painter('healer'),
}
PLAYER = {128: 'player', 129: 'outfit_assassin_cyan', 130: 'outfit_knight_purple', 131: 'outfit_knight_cyan', 132: 'merchant', 133: 'outfit_assassin_red', 134: 'outfit_knight_red'}
for k, v in list(PLAYER.items()): PLAYER[k + 8] = v
NPCLOOK = {58: 'healer', 59: 'weaponsmith', 60: 'armorer', 61: 'merchant', 62: 'innkeeper', 63: 'merchant'}
DEFAULT_CHAR = char_painter('goblin')
def outfit_painter(look):
    if look in MON: return MON[look]
    if look in PLAYER: return char_painter(PLAYER[look])
    if look in NPCLOOK: return char_painter(NPCLOOK[look])
    if look == 75: return char_painter('outfit_knight_red')
    return DEFAULT_CHAR
# ---------- items
CORPSE_OF = {}  # corpse id -> looktype (first stage)
for cid, look in MAP.get('corpses', {}).items(): CORPSE_OF[int(cid)] = look
def corpse_img(look):
    im = outfit_painter(look)(0, 2).rotate(90, expand=False); return tint(im, (120, 60, 60), 0.35)
def item_image(i):
    spec = MAP['items'].get(str(i))
    if spec: return spec
    pr = (D.get(str(i)) or {}).get('properties') or {}; nm = pr.get('name', '').lower(); fl = O[i]['flags']
    t = pr.get('type'); wt = pr.get('weaponType'); slot = pr.get('slotType')
    if i in CORPSE_OF: return ('corpse', CORPSE_OF[i])
    if t == 'corpse' or nm.startswith('dead ') or nm.startswith('slain ') or 'remains' in nm or nm.startswith('a dead'): return ('icon', 'skull')
    if i == 2148 or 'coin' in nm: return ('icon', 'coin')
    if wt == 'sword': return ('icon', 'sword')
    if wt == 'axe': return ('icon', 'axe')
    if wt == 'club': return ('icon', 'club')
    if wt in ('distance', 'ammunition'): return ('proc', 'missile', (150, 110, 70))
    if wt == 'shield': return ('icon', 'shield')
    if wt == 'wand': return ('proc', 'missile', (120, 80, 200))
    if slot in ('head', 'body', 'legs', 'feet'): return ('proc', slot, mat(nm))
    if slot == 'ring' or 'ring' in nm.split(): return ('proc', 'ring', mat(nm) if mat(nm) != (160, 140, 120) else (200, 200, 210))
    if slot == 'necklace' or 'amulet' in nm or 'necklace' in nm: return ('proc', 'amulet', (90, 160, 220))
    if t == 'rune' or nm.endswith(' rune') or 'rune' in nm: return ('proc', 'rune', (240, 240, 240))
    if t == 'key' or nm.endswith('key'): return ('proc', 'key', (220, 190, 80))
    if t in ('container',) and 18 not in fl and 'ground' not in fl: return ('icon', 'chest')
    if t == 'fluidContainer' or 'potion' in nm or 'flask' in nm or 'vial' in nm: return ('icon', 'potion')
    if any(f in nm for f in FOOD): return ('icon', 'wheat' if ('bread' in nm or 'roll' in nm or 'cookie' in nm or 'cake' in nm) else 'heart')
    if any(g in nm for g in ('gem', 'ruby', 'sapphire', 'emerald', 'diamond', 'amethyst', 'pearl', 'crystal', 'topaz')): return ('icon', 'gem')
    if 'splash' in nm or 'blood' in nm or 'pool' in nm or 'puddle' in nm: return ('proc', 'splash', (170, 30, 30))
    if 'field' in nm or 'fire' in nm: return ('proc', 'field', (240, 120, 40) if 'fire' in nm else (120, 200, 60) if 'poison' in nm else (120, 160, 240))
    if 'ground' in fl:
        if 'grass' in nm: return ('tile', 'grass0')
        if 'water' in nm or 'sea' in nm: return ('tile', 'water')
        if 'sand' in nm: return ('sand',)
        if any(k in nm for k in ('dirt', 'gravel', 'mud', 'earth', 'swamp')): return ('tile', 'sand')
        if 'wood' in nm or 'plank' in nm or 'roof' in nm: return ('tile', 'planks')
        if 'marble' in nm: return ('tile', 'floor_temple')
        return ('tile', 'floor_stone')
    if 'tree' in nm: return ('tile', 'tree1')
    if 'wall' in nm: return ('tile', 'wall')
    if 'stone' in nm or 'rock' in nm or 'boulder' in nm: return ('tile', 'rock1')
    if 'torch' in nm: return ('anim', 'torch')
    if pr.get('weight') or 32 & (D.get(str(i)) or {}).get('flags', 0): return ('proc', 'thing', mat(nm))
    return None
def render_spec(spec, frame=0, xx=0, yy=0, layer=0):
    if spec is None or layer > 0 or xx > 0 or yy > 0: return None
    k = spec[0]
    if k == 'tile': return tile(spec[1])
    if k == 'tiles': return tile(spec[1][frame % len(spec[1])]) if isinstance(frame, int) else tile(spec[1][0])
    if k == 'icon': return icon(spec[1])
    if k == 'proc': return armor_icon(spec[1], tuple(spec[2]))
    if k == 'corpse': return corpse_img(spec[1])
    if k == 'anim': a = META['anims'][spec[1]]; return cut(a['x'] + 16 * (frame % a['frames']), a['y'])
    if k == 'sand': return tint(tile('sand'), (235, 215, 160), 0.75)
    if k == 'named': return NAMED[spec[1]]()
    return None
NAMED = {'stairs_down': stairs_down, 'stairs_up': stairs_up, 'fence': fence, 'altar': altar, 'flowers': flowers, 'swamp': swamp,
         'cave_wall': lambda: tint(tile('rock2'), (90, 80, 70), 0.6), 'cave_floor': lambda: tile('floor_cave'), 'door': lambda: ImageEnhance.Brightness(tile('planks')).enhance(0.6),
         'shallow': lambda: tile('shallow'), 'deep': lambda: tile('water_deep'), 'water': lambda: tile('water')}
# ---------- assign sprites
assigned = {}
def put(sid, im):
    if sid == 0 or sid in assigned: return
    assigned[sid] = im
def index(o, frame, px_, py_, layer, x, y): return ((((frame * o['py'] + py_) * o['px'] + px_) * o['layers'] + layer) * o['h'] + y) * o['w'] + x
KEYLOOKS = list(MON) + list(PLAYER) + list(NPCLOOK) + [75]
order = [int(k) for k in MAP['items']] + [IC + l for l in KEYLOOKS] + [int(c) for c in MAP.get('corpses', {})] + list(range(IC + 1, IC + OC + 1)) + list(range(100, IC + 1)) + list(range(IC + OC + 1, IC + OC + EC + DC + 1))
EFFCOL = [(200, 30, 30), (60, 120, 240), (180, 180, 180), (250, 230, 80), (250, 140, 40), (250, 120, 40), (250, 90, 30), (250, 230, 80), (90, 220, 90), (220, 220, 220), (120, 200, 250), (120, 160, 250),
          (80, 120, 250), (240, 60, 60), (80, 220, 80), (250, 120, 40), (120, 220, 60), (60, 40, 70), (90, 220, 90), (240, 60, 60), (120, 220, 60), (250, 230, 80), (180, 90, 220), (80, 120, 250), (240, 240, 240)]
if ORIG_SPR:
    order = [int(k) for k in MAP['items']] + [IC + l for l in KEYLOOKS] + [int(c) for c in MAP.get('corpses', {})]
seen = set()
for oid in order:
    if oid in seen: continue
    seen.add(oid); o = O[oid]
    for fr in range(o['anim']):
        for py_ in range(o['py']):
            for px_ in range(o['px']):
                for layer in range(o['layers']):
                    for y in range(o['h']):
                        for x in range(o['w']):
                            sid = o['sprites'][index(o, fr, px_, py_, layer, x, y)]
                            if sid in assigned or sid == 0: continue
                            im = None
                            if oid <= IC:
                                spec = item_image(oid)
                                if spec and spec[0] == 'tiles' and o['px'] * o['py'] > 1: im = None if (layer or x or y) else tile(spec[1][(px_ * 7 + py_ * 3) % len(spec[1])])
                                elif spec and spec[0] == 'named' and spec[1] in ('shallow', 'water', 'deep'): im = None if (layer or x or y) else NAMED[spec[1]]()
                                else: im = render_spec(spec, fr, x, y, layer)
                            elif oid <= IC + OC:
                                if layer == 0 and x == 0 and y == 0: im = outfit_painter(oid - IC)(fr, px_)
                            elif oid <= IC + OC + EC:
                                e = oid - IC - OC; c = EFFCOL[(e - 1) % len(EFFCOL)]
                                if layer == 0 and x == 0 and y == 0:
                                    rr = 2 + int(6 * (fr + 1) / o['anim']); im = blank(); dr = ImageDraw.Draw(im)
                                    dr.ellipse([8 - rr, 8 - rr, 7 + rr, 7 + rr], outline=c, width=2 if fr < o['anim'] - 1 else 1)
                                    if fr == 0: dr.ellipse([6, 6, 9, 9], fill=c)
                            else:
                                if layer == 0 and x == 0 and y == 0:
                                    im = blank(); dr = ImageDraw.Draw(im); dr.ellipse([5, 5, 10, 10], fill=(240, 230, 200), outline=(120, 100, 70))
                            if im is not None: put(sid, up(im))
                            elif ORIG_SPR: put(sid, Image.new('RGBA', (32, 32), (0, 0, 0, 0)))  # własne obiekty: bez resztek oryginału
# ---------- write Tibia.spr (7.40 format)
count = max(max(o['sprites']) for o in O.values()) + 1
def encode(im):
    px_ = im.load(); out = bytearray(); i = 0; n = 32 * 32
    while i < n:
        t = 0
        while i < n and px_[i % 32, i // 32][3] < 128: t += 1; i += 1
        if i >= n: break
        cols = bytearray()
        while i < n and px_[i % 32, i // 32][3] >= 128: r, g, b, a = px_[i % 32, i // 32]; cols += bytes((r, g, b)); i += 1
        out += struct.pack('<HH', t, len(cols) // 3) + cols
    return bytes(out)
header = struct.pack('<IH', 0x41B9EA86, count)
table_len = 4 * (count - 1)
data = bytearray(); addr = {}
base = len(header) + table_len
blank_addr = base; data += b'\xff\x00\xff' + struct.pack('<H', 0)
cache = {}
orig = None
if ORIG_SPR:
    ob = open(ORIG_SPR, 'rb').read(); ocount = struct.unpack_from('<H', ob, 4)[0]
    orig = (ob, ocount)
def original_record(sid):
    ob, ocount = orig
    if sid >= ocount: return None
    a = struct.unpack_from('<I', ob, 6 + 4 * (sid - 1))[0]
    if a == 0: return None
    n = struct.unpack_from('<H', ob, a + 3)[0]
    return ob[a:a + 5 + n]
for sid in range(1, count):
    im = assigned.get(sid)
    if im is None and orig is not None:
        rec = original_record(sid)
        if rec is not None:
            addr[sid] = base + len(data); data += rec; continue
    if im is None: addr[sid] = blank_addr; continue
    enc = encode(im)
    if enc in cache: addr[sid] = cache[enc]; continue
    a = base + len(data); data += b'\xff\x00\xff' + struct.pack('<H', len(enc)) + enc; cache[enc] = a; addr[sid] = a
with open(OUT, 'wb') as f:
    f.write(header); f.write(b''.join(struct.pack('<I', addr[s]) for s in range(1, count))); f.write(data)
print('sprites', count - 1, 'painted', len(assigned), 'unique', len(cache), 'bytes', base + len(data))
# preview sheet of map items + outfits
prev = Image.new('RGBA', (32 * 16, 32 * 8), (30, 30, 30, 255)); k = 0
for oid in [int(i) for i in MAP['items']][:64] + [IC + l for l in (21, 56, 74, 31, 27, 16, 28, 26, 30, 36, 45, 15, 5, 33, 25, 57, 128, 130, 131, 134)] + [2148, 2376, 2386, 2398, 2467, 2461, 2649, 2643, 2512, 1988, 2666, 2311, 2160, 2813]:
    o = O[oid]; sid = o['sprites'][0]
    if sid in assigned: prev.alpha_composite(assigned[sid], ((k % 16) * 32, (k // 16) * 32))
    k += 1
prev.save(OUT + '.preview.png')
