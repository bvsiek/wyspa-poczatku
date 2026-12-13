"""Buduje wersję przeglądarkową (dla jednego gracza) w folderze web/ - gotową do Netlify.
Użycie (z głównego folderu repozytorium):  python3 narzedzia/build_web.py"""
import os, json, shutil, base64, re
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'web')
J = lambda *p: os.path.join(ROOT, *p)
if os.path.isdir(OUT): shutil.rmtree(OUT)
# 1. klient (strona gry)
shutil.copytree(J('client'), OUT)
# 2. serwer w przeglądarce
os.makedirs(os.path.join(OUT, 'server'))
for f in ('server-worker.js', 'buffer.js'): shutil.copy(J('web-src', f), os.path.join(OUT, 'server', f))
shutil.copy(J('web-src', 'offline.js'), os.path.join(OUT, 'src', 'offline.js'))
vfs = {}
def add(path):
    rel = '/' + os.path.relpath(path, ROOT).replace(os.sep, '/')
    if path.endswith(('.js', '.json', '.xml', '.txt', '.md')):
        vfs[rel] = {'binary': False, 'data': open(path, encoding='utf-8').read()}
    else:
        vfs[rel] = {'binary': True, 'data': base64.b64encode(open(path, 'rb').read()).decode()}
add(J('config.json'))
add(J('client', 'data', '740', 'constants.json'))
for base in ('src', 'data'):
    for root, dirs, files in os.walk(J(base)):
        for f in files:
            if f.endswith(('.js', '.json', '.otbm')): add(os.path.join(root, f))
json.dump(vfs, open(os.path.join(OUT, 'server', 'vfs.json'), 'w'), separators=(',', ':'))
# 3. strona: skrypt trybu offline, pole "host" zbędne
html = open(os.path.join(OUT, 'index.html'), encoding='utf-8').read()
html = html.replace('  <script src="src/index.js"></script>', '  <script src="src/offline.js"></script>\n  <script src="src/index.js"></script>', 1)
html = html.replace('<title>', '<title>Wyspa Początku - ', 1) if '<title>' in html else html
open(os.path.join(OUT, 'index.html'), 'w', encoding='utf-8').write(html)
# ścieżki bezwzględne "/png/..." i "/data/..." działają na Netlify (strona w katalogu głównym domeny)
print('web/ gotowe: %d plików serwera w vfs.json (%.1f MB)' % (len(vfs), os.path.getsize(os.path.join(OUT, 'server', 'vfs.json')) / 1e6))
