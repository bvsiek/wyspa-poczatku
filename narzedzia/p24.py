# (plik, stary tekst, nowy tekst) - udźwig (Cap) i HP > 255 przy logowaniu
P24 = [
 ('src/skills.js', '''  this.__player.properties.add(CONST.PROPERTIES.CAPACITY_MAX, capacity);''',
  '''  // Udźwig w setnych częściach uncji (tak jak wagi przedmiotów); wolny udźwig zmniejsza ekwipunek
  this.__player.properties.add(CONST.PROPERTIES.CAPACITY_MAX, 100 * capacity);
  this.__player.properties.add(CONST.PROPERTIES.CAPACITY, 100 * capacity);'''),
 ('src/player.js', '''  this.setProperty(CONST.PROPERTIES.CAPACITY_MAX, after.capacity);''',
  '''  this.setProperty(CONST.PROPERTIES.CAPACITY_MAX, 100 * after.capacity);
  this.setProperty(CONST.PROPERTIES.CAPACITY, this.getProperty(CONST.PROPERTIES.CAPACITY) + 100 * (after.capacity - before.capacity));'''),
 ('src/protocol.js', '''  this.writeUInt32(player.getProperty(CONST.PROPERTIES.CAPACITY_MAX));

  // Write the number of available mounts''', '''  this.writeUInt32(player.getProperty(CONST.PROPERTIES.CAPACITY_MAX));
  this.writeUInt32(player.getProperty(CONST.PROPERTIES.CAPACITY));

  // Write the number of available mounts'''),
 ('src/protocol.js', '''  this.writeUInt8(player.getProperty(CONST.PROPERTIES.HEALTH));
  this.writeUInt8(player.getProperty(CONST.PROPERTIES.HEALTH_MAX));''', '''  this.writeUInt32(player.getProperty(CONST.PROPERTIES.HEALTH));
  this.writeUInt32(player.getProperty(CONST.PROPERTIES.HEALTH_MAX));'''),
 ('client/src/packetreader.js', '''    "maxCapacity": this.readUInt32(),
    "mounts": this.readOutfits(),''', '''    "maxCapacity": this.readUInt32(),
    "capacity": this.readUInt32(),
    "mounts": this.readOutfits(),'''),
 ('client/src/packetreader.js', '''    "health": this.readUInt8(),
    "maxHealth": this.readUInt8(),''', '''    "health": this.readUInt32(),
    "maxHealth": this.readUInt32(),'''),
 ('client/src/packet-handler.js', '''    case CONST.PROPERTIES.HEALTH_MAX: 
      return creature.maxHealth = packet.value;''', '''    case CONST.PROPERTIES.HEALTH_MAX: 
      return creature.maxHealth = packet.value;
    case CONST.PROPERTIES.CAPACITY:
      if(creature === gameClient.player) {
        return gameClient.player.state.capacity = packet.value;
      }
      return;'''),
 ('src/player.js', '''  this.setProperty(CONST.PROPERTIES.CAPACITY, this.getProperty(CONST.PROPERTIES.CAPACITY) + value);

  if(!this.containerManager) {''', '''  let capacity = this.getProperty(CONST.PROPERTIES.CAPACITY) + value;

  // Podczas wczytywania postaci (jeszcze nie w świecie gry) ustaw bez wysyłania pakietu
  if(!this.position || !gameServer.world.creatureHandler.isPlayerOnline(this)) {
    this.properties.__properties.get(CONST.PROPERTIES.CAPACITY).set(capacity);
  } else {
    this.setProperty(CONST.PROPERTIES.CAPACITY, capacity);
  }

  if(!this.containerManager) {'''),
]
def run(root):
    import os
    for f, old, new in P24:
        p = os.path.join(root, f); s = open(p).read()
        if old in s:
            open(p, 'w').write(s.replace(old, new, 1))
        else:
            assert new in s, (f, old[:50])
    print('ok: capacity + health packets')
if __name__ == '__main__':
    import sys; run(sys.argv[1])
