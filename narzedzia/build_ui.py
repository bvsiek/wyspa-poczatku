"""Tworzy zamienniki grafik interfejsu klienta (ekran logowania, ikony, sloty, tekstury)."""
import json, sys, os, random, math
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps
ATLAS, META, MAPPNG, OUT = sys.argv[1:5]
A = Image.open(ATLAS).convert('RGBA'); M = json.load(open(META)); os.makedirs(os.path.join(OUT, 'status'), exist_ok=True)
def cut(x, y, w=16, h=16): return A.crop((x, y, x + w, y + h))
def char(name, row=0, f=0): c = M['chars'][name]; return cut(c['x'] + 16 * f, c['y'] + 16 * row)
def icon(n): x, y = M['icons'][n]; return cut(x, y)
def up(im, k): return im.resize((im.width * k, im.height * k), Image.NEAREST)
F = lambda s, b=True: ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf' if b else '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', s)
# --- login background (1920x1080) built from the island map + Shade characters
mp = Image.open(MAPPNG).convert('RGB'); mp = mp.crop((0, 0, mp.width // 2 - 90, mp.height))
bg = mp.resize((1920, int(1920 * mp.height / mp.width)), Image.NEAREST).crop((0, 0, 1920, 1080)).filter(ImageFilter.GaussianBlur(3))
bg = Image.blend(bg, Image.new('RGB', bg.size, (10, 20, 30)), 0.45).convert('RGBA')
for name, x, row in (('player', 820, 0), ('orc', 1200, 0), ('troll', 1420, 0), ('wolf', 560, 2), ('rat', 380, 2), ('healer', 1650, 0)):
    im = up(char(name, row), 12 if name not in ('rat', 'wolf') else 9)
    if name in ('wolf', 'rat'): im = ImageOps.mirror(im)
    bg.alpha_composite(im, (x, 1080 - im.height - 60))
d = ImageDraw.Draw(bg)
for dx, dy in ((4, 4), (0, 0)):
    d.text((960 + dx, 170 + dy), 'Wyspa Początku', font=F(120), fill=(20, 15, 5) if dx else (245, 215, 120), anchor='mm')
d.text((960, 270), 'gra w stylu Tibii 7.4', font=F(40, False), fill=(235, 235, 225), anchor='mm')
bg.convert('RGB').save(os.path.join(OUT, 'background.png'))
bg.convert('RGB').resize((640, 360)).save(os.path.join(OUT, 'background1.png'))
# --- favicon / small logo
up(char('outfit_knight_cyan'), 4).crop((0, 0, 64, 64)).resize((68, 68), Image.NEAREST).save(os.path.join(OUT, 'forby.png'))
im = Image.new('RGBA', (183, 177), (0, 0, 0, 0)); im.alpha_composite(up(char('outfit_knight_cyan'), 10).crop((0, 0, 160, 160)), (11, 8)); im.save(os.path.join(OUT, 'icon.png'))
icon('coin').resize((9, 9), Image.LANCZOS).save(os.path.join(OUT, 'gc.png'))
# --- textures
def tex(size, base, spread, seed, blur=1.2):
    r = random.Random(seed); im = Image.new('RGB', (size, size))
    px = im.load()
    for y in range(size):
        for x in range(size):
            v = r.randint(-spread, spread); px[x, y] = tuple(max(0, min(255, c + v)) for c in base)
    return im.filter(ImageFilter.GaussianBlur(blur))
tex(256, (78, 76, 72), 18, 1).save(os.path.join(OUT, 'bg.png'))
tex(256, (30, 30, 32), 10, 2).convert('RGBA').save(os.path.join(OUT, 'bg2.png'))
tex(256, (22, 22, 24), 8, 3).save(os.path.join(OUT, 'bg3.png'))
tex(256, (14, 14, 15), 6, 4).save(os.path.join(OUT, 'bg4.png'))
cl = tex(120, (128, 128, 128), 120, 5, 6).resize((480, 352), Image.BICUBIC).convert('L')
cloud = Image.new('RGBA', (480, 352), (255, 255, 255, 0)); cloud.putalpha(cl.point(lambda v: max(0, v - 110) * 2)); cloud.save(os.path.join(OUT, 'cloud.png'))
# --- equipment slot silhouettes (32x32)
def slot(draw_fn):
    im = Image.new('RGBA', (32, 32), (40, 40, 42, 255)); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 31, 31], outline=(70, 70, 74)); draw_fn(d); return im
G = (95, 95, 100)
SLOTS = {
    'head': lambda d: (d.pieslice([8, 7, 24, 27], 180, 360, fill=G), d.rectangle([8, 16, 24, 19], fill=G)),
    'armor': lambda d: d.polygon([(9, 7), (23, 7), (27, 12), (23, 14), (23, 26), (9, 26), (9, 14), (5, 12)], fill=G),
    'legs': lambda d: (d.rectangle([10, 5, 22, 11], fill=G), d.rectangle([10, 11, 15, 27], fill=G), d.rectangle([17, 11, 22, 27], fill=G)),
    'boots': lambda d: (d.rectangle([7, 11, 12, 22], fill=G), d.rectangle([7, 21, 15, 26], fill=G), d.rectangle([18, 11, 23, 22], fill=G), d.rectangle([18, 21, 26, 26], fill=G)),
    'backpack': lambda d: (d.rounded_rectangle([9, 9, 23, 27], 3, fill=G), d.arc([11, 4, 21, 14], 180, 360, fill=G, width=2)),
    'left': lambda d: (d.line([10, 25, 22, 7], fill=G, width=3), d.line([8, 21, 14, 25], fill=G, width=3)),
    'right': lambda d: d.ellipse([7, 7, 25, 25], outline=G, width=4),
    'quiver': lambda d: (d.rectangle([12, 10, 20, 27], fill=G), d.line([13, 10, 11, 4], fill=G, width=2), d.line([19, 10, 21, 4], fill=G, width=2)),
    'ring': lambda d: d.ellipse([10, 10, 22, 22], outline=G, width=3),
    'shoulder': lambda d: (d.arc([6, 4, 26, 24], 0, 180, fill=G, width=3), d.ellipse([12, 20, 20, 28], fill=G)),
}
for k, fn in SLOTS.items(): slot(fn).save(os.path.join(OUT, k + '.png'))
slot(lambda d: None).convert('RGB').save(os.path.join(OUT, 'item.png'))
# --- skulls (5 x 11px): white, red, green, yellow, orange
sk = Image.new('RGBA', (55, 11), (0, 0, 0, 0))
for i, c in enumerate([(240, 240, 240), (220, 40, 40), (60, 200, 60), (240, 220, 60), (240, 140, 40)]):
    s = icon('skull').resize((11, 11), Image.LANCZOS); r, g, b, a = s.split(); col = Image.new('RGBA', (11, 11), c + (255,)); col.putalpha(a)
    sk.alpha_composite(Image.blend(s, col, 0.5), (11 * i, 0))
sk.save(os.path.join(OUT, 'skulls.png'))
# --- status icons (18x18)
ST = {'haste': ((80, 200, 80), '»'), 'bleeding': ((180, 30, 30), '♦'), 'invisible': ((150, 150, 220), '?'), 'drunk': ((200, 120, 200), '~'), 'burning': ((240, 120, 30), '▲'),
      'protection-zone': ((60, 160, 240), '■'), 'magic-shield': ((80, 120, 240), 'O'), 'poisoned': ((90, 200, 60), '☠'), 'hungry': ((200, 160, 80), 'H'), 'combat': ((220, 60, 60), '×'), 'electrified': ((240, 230, 80), 'ϟ')}
for k, (c, ch) in ST.items():
    im = Image.new('RGBA', (18, 18), (0, 0, 0, 0)); d = ImageDraw.Draw(im); d.rounded_rectangle([0, 0, 17, 17], 3, fill=(25, 25, 25, 255), outline=c)
    d.text((9, 9), ch, font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 12), fill=c, anchor='mm'); im.save(os.path.join(OUT, 'status', 'status-%s.png' % k))
# --- hotbar / spell icons sheet (384x352 = 12 x 11 cells of 32px)
names = list(M['icons'])
sheet = Image.new('RGBA', (384, 352), (0, 0, 0, 0)); r = random.Random(9)
for cy in range(11):
    for cx in range(12):
        hue = [(70, 130, 210), (210, 90, 50), (80, 170, 80), (160, 90, 200), (210, 180, 60), (60, 170, 170)][(cx + cy) % 6]
        cell = Image.new('RGBA', (32, 32), (0, 0, 0, 255)); d = ImageDraw.Draw(cell)
        for i in range(16): d.rectangle([i, i, 31 - i, 31 - i], outline=tuple(int(v * (0.35 + i / 24)) for v in hue))
        cell.alpha_composite(up(icon(names[(cx * 7 + cy * 3) % len(names)]), 1).resize((24, 24), Image.NEAREST), (4, 4))
        sheet.alpha_composite(cell, (cx * 32, cy * 32))
sheet.save(os.path.join(OUT, 'icons.png'))
print('ui ok')
# --- key icon
ks = tuple(int(v) for v in os.environ.get('KEYSIZE', '32x32').split('x'))
k = Image.new('RGBA', (16, 16), (0, 0, 0, 0)); d = ImageDraw.Draw(k)
d.ellipse([1, 4, 7, 10], outline=(220, 190, 80), width=2); d.line([7, 7, 14, 7], fill=(220, 190, 80), width=2); d.line([12, 7, 12, 11], fill=(220, 190, 80), width=1); d.line([14, 7, 14, 10], fill=(220, 190, 80), width=1)
k.resize(ks, Image.NEAREST).save(os.path.join(OUT, 'icon-key.png'))
