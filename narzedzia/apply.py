"""Instaluje Wyspę Początku i grafiki Shade'a w czystej kopii Tibia74-JS-Engine.
Użycie: python3 apply.py <folder_silnika> <folder_gen>"""
import json, os, re, shutil, sys, glob
E, GEN = sys.argv[1:3]
J = lambda *p: os.path.join(E, *p)
info = json.load(open(os.path.join(GEN, 'info.json'))); T = info['temple']
DEF = json.load(open(J('data/740/items/definitions.json')))
NAME2ID = {}
for k, v in sorted(DEF.items(), key=lambda kv: int(kv[0])):
    n = ((v.get('properties') or {}).get('name') or '').lower()
    NAME2ID.setdefault(n, int(k))
def sub(path, old, new, count=1):
    s = open(J(path)).read()
    if old not in s: raise SystemExit('nie znaleziono w %s: %r' % (path, old[:60]))
    open(J(path), 'w').write(s.replace(old, new, count))
# 1. grafiki
shutil.copy(os.path.join(GEN, 'Tibia.spr'), J('client/data/740/Tibia.spr'))
# 2. świat: usuń oryginalną mapę CipSoftu, dodaj wyspę
for f in glob.glob(J('data/740/world/Tibia74*')): os.remove(f)
shutil.copy(os.path.join(GEN, 'wyspa.otbm'), J('data/740/world/wyspa.otbm'))
json.dump({}, open(J('data/740/houses/definitions.json'), 'w'))
for f in glob.glob(J('data/740/houses/definitions/*.json')): os.remove(f)
cfg = json.load(open(J('config.json')))
cfg['WORLD']['WORLD_FILE'] = 'wyspa.otbm'; cfg['WORLD']['SPAWNS']['ENABLED'] = True; cfg['WORLD']['NPCS']['ENABLED'] = True
json.dump(cfg, open(J('config.json'), 'w'), indent=2)
# 3. potwory
for f in glob.glob(J('data/740/monsters/definitions/*.json')): os.remove(f)
for f in glob.glob(os.path.join(GEN, 'monsters', '*.json')): shutil.copy(f, J('data/740/monsters/definitions'))
shutil.copy(os.path.join(GEN, 'monsters.json'), J('data/740/monsters/definitions.json'))
shutil.copy(os.path.join(GEN, 'spawns.json'), J('data/740/spawns/definitions.json'))
# 4. spawny i odradzanie (w wersji V1 silnika ta funkcja była pusta)
sub('src/database.js', '''Database.prototype.__loadSpawnDefinitions = function(definition) {

  /*
   * Function Database.__loadSpawnDefinitions
   * Loads all the configured spawns and associated monsters
   */

}''', '''Database.prototype.__loadSpawnDefinitions = function(definition) {

  /*
   * Function Database.__loadSpawnDefinitions
   * Loads all the configured spawns and associated monsters
   * Entry: { mid, position, radius, amount, respawnTime (seconds) }
   */

  let spawns = this.readDataDefinition(definition);
  let count = 0;

  spawns.forEach(function(spawn) {
    for(let i = 0; i < (spawn.amount || 1); i++) {
      if(this.spawnFromEntry(spawn)) {
        count++;
      }
    }
  }, this);

  console.log("Spawned [[ %s ]] monsters from %s spawn points.".format(count, spawns.length));

}

Database.prototype.spawnFromEntry = function(spawn) {

  /*
   * Function Database.spawnFromEntry
   * Spawns a single monster from a spawn entry at a random position within its radius
   */

  const Monster = requireModule("monster");
  const Position = requireModule("position");

  let data = this.getMonster(Number(spawn.mid));

  if(data === null) {
    console.log("Unknown monster identifier in spawn: %s".format(spawn.mid));
    return false;
  }

  let radius = spawn.radius || 0;
  let center = Position.prototype.fromLiteral(spawn.position);
  let target = new Position(center.x + Number.prototype.random(-radius, radius), center.y + Number.prototype.random(-radius, radius), center.z);

  let monster = new Monster(Number(spawn.mid), data);
  monster.spawnEntry = spawn;

  let tile = gameServer.world.findAvailableTile(monster, target) || gameServer.world.findAvailableTile(monster, center);

  if(tile === null) {
    return false;
  }

  gameServer.world.creatureHandler.addCreaturePosition(monster, tile.position);

  return true;

}''')
sub('src/world-creature-handler.js', '''  // Remove the creature from the world
  this.removeCreature(creature);

}''', '''  // Remove the creature from the world
  this.removeCreature(creature);

  // Monsters that came from a spawn come back after their respawn time
  if(creature.spawnEntry) {
    let entry = creature.spawnEntry;
    gameServer.world.eventQueue.addEventMs(function() {
      gameServer.database.spawnFromEntry(entry);
    }, 1000 * (entry.respawnTime || 60));
  }

}''')
# 5. pozycja startowa, prędkość i strój nowej postaci
pos = 'new Position(%d, %d, %d)' % (T['x'], T['y'], T['z'])
sub('src/character-creator.js', '"position": new Position(32097, 32215, 8),', '"position": %s,' % pos)
sub('src/character-creator.js', '"templePosition": new Position(32097, 32215, 8),', '"templePosition": %s,' % pos)
sub('src/character-creator.js', '"speed": 1020', '"speed": 110')
sub('src/character-creator.js', '"id": 0,\n        "details"', '"id": 128,\n        "details"')
t = json.load(open(J('data/740/characters/account-template.json')))
t['characterStatistics']['position'] = dict(T); t['characterStatistics']['templePosition'] = dict(T)
t['creatureStatistics']['speed'] = 110; t['creatureStatistics']['outfit']['id'] = 128
json.dump(t, open(J('data/740/characters/account-template.json'), 'w'), indent=2)
# 6. /waypoint
P = {k: v for k, v in json.load(open(os.path.join(GEN, 'places.json'))).items()}
wp = ',\n'.join('  "%s": new Position(%d, %d, %d)' % (k, v['x'], v['y'], v['z']) for k, v in P.items())
s = open(J('src/command-handler.js')).read()
s = re.sub(r'CommandHandler\.prototype\.WAYPOINTS = new Object\(\{.*?\}\);', 'CommandHandler.prototype.WAYPOINTS = new Object({\n%s\n});' % wp, s, flags=re.S)
open(J('src/command-handler.js'), 'w').write(s)
# 7. handel z NPC (poprawka: lista ofert to trade.items)
sub('src/npc-trade-handler.js', 'return this.trade[index];', 'return this.trade.items[index];')
# 8. NPC
for f in glob.glob(J('data/740/npcs/definitions/*.json')): os.remove(f)
for f in glob.glob(J('data/740/npcs/definitions/script/*.js')): os.remove(f)
NPCS = json.load(open(os.path.join(GEN, 'npcs.json')))
reg = {}
for n in NPCS:
    offers = []
    for name, price in n.get('sprzedaje', []):
        iid = NAME2ID.get(name.lower())
        if iid: offers.append({'name': name.title(), 'id': iid, 'price': price, 'sell': True})
    d = {'creatureStatistics': {'name': n['name'], 'health': 50, 'maxHealth': 50, 'mana': 0, 'maxMana': 0, 'attack': 1, 'attackSlowness': 40, 'defense': 5, 'speed': 60,
                                'outfit': {'id': n['look'], 'details': {'head': 0, 'body': 0, 'legs': 0, 'feet': 0}}},
         'behaviour': {'wanderRange': 2, 'openDoors': False, 'ignoreCharacters': True},
         'conversation': {'hearingRange': 4, 'keywords': n.get('slowa', {}), 'trade': {'items': offers}, 'farewells': ['bye', 'pa', 'do widzenia'],
                          'greetings': ['hello', 'hi', 'witaj', 'czesc', 'dzien dobry'], 'sayings': {'texts': n.get('okrzyki', []), 'rate': 300, 'chance': 0.5}, 'script': n['slug'] + '.js'}}
    json.dump(d, open(J('data/740/npcs/definitions/%s.json' % n['slug']), 'w'), indent=2, ensure_ascii=False)
    open(J('data/740/npcs/definitions/script/%s.js' % n['slug']), 'w').write(n['script'])
    reg[n['slug']] = {'position': n['pos'], 'enabled': True, 'definition': n['slug'] + '.json'}
json.dump(reg, open(J('data/740/npcs/definitions.json'), 'w'), indent=2)
print('ok: engine patched', E)
# 9. poprawka: potwory bez okrzyków wywracały serwer
sub('src/monster-behaviour.js', '''  // Say a random thing
  if(Math.random() > 0.15) {''', '''  // Monsters without configured sayings stay silent
  if(!this.sayings || !this.sayings.texts || this.sayings.texts.length === 0) {
    return;
  }

  // Say a random thing
  if(Math.random() > 0.15) {''')
print('ok: monster sayings fix')
# 10. wyłącz debugowe efekty ścieżek potworów (białe/niebieskie kółka na mapie)
sub('src/pathfinder.js', '      gameServer.world.sendMagicEffect(neighbourTile.getPosition(), CONST.EFFECT.MAGIC.SOUND_WHITE);', '      // gameServer.world.sendMagicEffect(neighbourTile.getPosition(), CONST.EFFECT.MAGIC.SOUND_WHITE);')
sub('src/pathfinder.js', '    gameServer.world.sendMagicEffect(tile.getPosition(), CONST.EFFECT.MAGIC.SOUND_BLUE);', '    // gameServer.world.sendMagicEffect(tile.getPosition(), CONST.EFFECT.MAGIC.SOUND_BLUE);')
print('ok: pathfinder debug off')
# 11. poprawka: NPC nie słyszały graczy (przekazywano gracza zamiast pozycji)
sub('src/channel-default.js', 'let chunks = gameServer.world.getSpectatingChunks(player);', 'let chunks = gameServer.world.getSpectatingChunks(player.getPosition());')
print('ok: NPC hearing fix')
# 12. poprawka: NPC nie mogły odpowiadać (brak metody internalCreatureSay na NPC)
sub('src/npc-conversation-handler.js', '  this.npc.internalCreatureSay(message, color);', '  this.npc.speechHandler.internalCreatureSay(message, color);')
sub('src/npc-scene-handler.js', 'this.npc.internalCreatureSay(action.message)', 'this.npc.speechHandler.internalCreatureSay(action.message)')
print('ok: NPC speech fix')
# 13. poprawka: okno handlu NPC (zły kod pakietu po stronie serwera)
sub('src/protocol.js', 'PacketWriter.call(this, CONST.PROTOCOL.TRADE_OFFER, this.MAX_PACKET_SIZE);', 'PacketWriter.call(this, CONST.PROTOCOL.SERVER.TRADE_OFFER, this.MAX_PACKET_SIZE);')
# 14. NPC mówią na żółto (wcześniej tekst był czarny i nieczytelny)
sub('src/npc-conversation-handler.js', '  this.npc.speechHandler.internalCreatureSay(message, color);', '  this.npc.speechHandler.internalCreatureSay(message, color ?? CONST.COLOR.YELLOW);')
sub('src/npc.js', 'this.speechHandler.internalCreatureSay(sayings.texts.random());', 'this.speechHandler.internalCreatureSay(sayings.texts.random(), CONST.COLOR.YELLOW);')
print('ok: trade packet + NPC colors')
# 15. poprawka: okno handlu dostawało zły identyfikator NPC
sub('src/npc-trade-handler.js', 'new NPCTradePacket(this.npc.guid, this.trade.items)', 'new NPCTradePacket(this.npc.getId(), this.trade.items)')
print('ok: trade npc id')
# 16. grafiki interfejsu (ekran logowania, sloty, ikony, tekstury) zamiast oryginalnych
ui = os.path.join(GEN, 'ui')
for root, dirs, files in os.walk(ui):
    for f in files:
        rel = os.path.relpath(os.path.join(root, f), ui)
        shutil.copy(os.path.join(root, f), J('client/png', rel))
sub('client/src/player.js', 'bar.lastElementChild.innerHTML = percentage + "%";', 'bar.lastElementChild.innerHTML = Math.round(percentage) + "%";')
print('ok: UI graphics')
# 17. nazwa modułu zgodna z nazwą pliku (działa też na dyskach rozróżniających wielkość liter)
sub('src/gameserver.js', 'requireModule("IPCSocket")', 'requireModule("ipcsocket")')
print('ok: module name case')
# 18. awans postaci: przyrost HP/many/udźwigu i prędkości (TibiaWiki: prędkość = 109 + poziom), komunikat o awansie
sub('src/damage-map.js', '''      attacker.incrementProperty(CONST.PROPERTIES.EXPERIENCE, sharedExperience);''', '''      let levelBefore = attacker.getLevel();
      attacker.incrementProperty(CONST.PROPERTIES.EXPERIENCE, sharedExperience);
      let levelAfter = attacker.getLevel();
      if(levelAfter !== levelBefore) {
        attacker.handleLevelChange(levelBefore, levelAfter);
      }''')
sub('src/player.js', '''Player.prototype.getExperiencePoints = function() {''', '''Player.prototype.getBaseSpeed = function(level) {

  /*
   * Function Player.getBaseSpeed
   * Base speed of a player by level (TibiaWiki: level 1 = 110)
   */

  return 109 + level;

}

Player.prototype.handleLevelChange = function(oldLevel, newLevel) {

  /*
   * Function Player.handleLevelChange
   * Updates maximum hitpoints, mana, capacity and speed after advancing (or losing) a level
   */

  const { ServerMessagePacket } = requireModule("protocol");

  let vocation = this.getProperty(CONST.PROPERTIES.VOCATION);
  let before = this.skills.__setMaximumPropertiesConsants(vocation, oldLevel);
  let after = this.skills.__setMaximumPropertiesConsants(vocation, newLevel);

  this.setProperty(CONST.PROPERTIES.HEALTH_MAX, after.health);
  this.setProperty(CONST.PROPERTIES.MANA_MAX, after.mana);
  this.setProperty(CONST.PROPERTIES.CAPACITY_MAX, after.capacity);

  // Advancing adds the gained hitpoints and mana to the current values
  if(newLevel > oldLevel) {
    this.setProperty(CONST.PROPERTIES.HEALTH, this.getProperty(CONST.PROPERTIES.HEALTH) + (after.health - before.health));
    this.setProperty(CONST.PROPERTIES.MANA, this.getProperty(CONST.PROPERTIES.MANA) + (after.mana - before.mana));
  }

  this.setProperty(CONST.PROPERTIES.SPEED, this.getBaseSpeed(newLevel));

  let text = newLevel > oldLevel ? "You advanced from Level %s to Level %s." : "You were downgraded from Level %s to Level %s.";
  this.write(new ServerMessagePacket(text.format(oldLevel, newLevel)));

}

Player.prototype.getExperiencePoints = function() {''')
sub('src/player.js', '''  // The player skills and experience
  this.skills = new Skills(this, data.skills);
''', '''  // The player skills and experience
  this.skills = new Skills(this, data.skills);

  // Speed always follows the level (set silently before the player enters the world)
  this.properties.__properties.get(CONST.PROPERTIES.SPEED).set(this.getBaseSpeed(this.getLevel()));
''')
print('ok: level progression')
# 19. komenda testowa /exp <ilość> (dodaje doświadczenie i przelicza poziom)
sub('src/command-handler.js', '''  if(message[0] === "/waypoint") {''', '''  if(message[0] === "/exp") {
    let levelBefore = player.getLevel();
    player.incrementProperty(CONST.PROPERTIES.EXPERIENCE, Number(message[1]) || 0);
    let levelAfter = player.getLevel();
    if(levelAfter !== levelBefore) {
      player.handleLevelChange(levelBefore, levelAfter);
    }
    return;
  }

  if(message[0] === "/waypoint") {''')
print('ok: /exp command')
# 20. poprawka: doświadczenie i umiejętności są obiektami Skill - dodawanie punktów psuło je (exp zapisywał się jako null)
sub('src/creature-properties.js', '''  // Update the property
  this.setProperty(type, value + amount);''', '''  // Skills (experience, sword, ...) are objects that keep their own points
  if(value !== null && typeof value === "object" && typeof value.increment === "function") {
    value.increment(amount);
    let packet = this.__getCreaturePropertyPacket(type, value.get());
    if(packet !== null && this.__creature.write) {
      this.__creature.write(packet);
    }
    return;
  }

  // Update the property
  this.setProperty(type, value + amount);''')
print('ok: skill increment fix')
# 21. sterowanie dotykowe (krzyżak, CEL/STOP/CZAT, stuknięcie = kliknięcie, przytrzymanie = prawy przycisk)
TOUCH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'touch')
if not os.path.isdir(TOUCH):
    TOUCH = os.path.join(GEN, 'touch')
shutil.copy(os.path.join(TOUCH, 'touch.js'), J('client/src/touch.js'))
shutil.copy(os.path.join(TOUCH, 'touch.css'), J('client/css/touch.css'))
sub('client/index.html', '<meta name="viewport" content="width=device-width, initial-scale=1.0">', '<meta name="viewport" content="width=1400, user-scalable=no">')
sub('client/index.html', '<link rel="stylesheet" type="text/css" href="./css/achievement.css">', '<link rel="stylesheet" type="text/css" href="./css/achievement.css">\n  <link rel="stylesheet" type="text/css" href="./css/touch.css">')
sub('client/index.html', '  <script src="src/index.js"></script>', '  <script src="src/touch.js"></script>\n  <script src="src/index.js"></script>')
print('ok: touch controls')
# 22. sterowanie jak w Tibii: lewy klik w potwora = atak, prawy klik = użyj; lista Battle tylko z widocznymi stworzeniami
shutil.copy(os.path.join(TOUCH, 'wyspa-controls.js'), J('client/src/wyspa-controls.js'))
sub('client/index.html', '  <script src="src/touch.js"></script>', '  <script src="src/touch.js"></script>\n  <script src="src/wyspa-controls.js"></script>')
print('ok: controls')
# 23. loot: gdy lista lootu jest dłuższa niż pojemność ciała, dawniej potwór nie zostawiał NIC - teraz wypełnia ciało do pełna
sub('src/monster-loot-handler.js', '''  if(this.loots.length > corpse.getSize()) {
    return console.warn("Corpse loot exceeds the corpse size");
  }''', '''  let added = 0;''')
sub('src/monster-loot-handler.js', '''    // Check the probability
    if(!loot.roll()) {''', '''    // Corpse is full
    if(added >= corpse.getSize()) {
      return;
    }

    // Check the probability
    if(!loot.roll()) {''')
sub('src/monster-loot-handler.js', '''    corpse.addFirstEmpty(item);''', '''    corpse.addFirstEmpty(item);
    added++;''')
print('ok: loot fill')
# 24. udźwig (Cap: NaN blokował podnoszenie przedmiotów) i HP > 255 w pakiecie logowania
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import p24; p24.run(E)
# 25. przenoszenie między pojemnikami (ciało potwora -> plecak) i rozmiar pakietu ruchu
import p25; p25.run(E)
