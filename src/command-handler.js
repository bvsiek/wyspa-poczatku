"use strict";

const Position = requireModule("position");
const { ServerMessagePacket } = requireModule("protocol");

const CommandHandler = function() {

}

CommandHandler.prototype.WAYPOINTS = new Object({
  "wioska": new Position(171, 163, 8),
  "las": new Position(179, 121, 8),
  "jaskinia-trolli": new Position(230, 170, 8),
  "bagno": new Position(184, 218, 8),
  "krypta": new Position(122, 181, 8),
  "nora-szczurow": new Position(212, 136, 8),
  "wyjscie-minotaury": new Position(134, 130, 8),
  "przystan": new Position(240, 174, 8),
  "krata-kanalu": new Position(185, 173, 8),
  "kaplanka": new Position(171, 165, 8),
  "kowal": new Position(190, 165, 8),
  "zielarka": new Position(171, 178, 8),
  "zbrojmistrzyni": new Position(190, 178, 8),
  "skryba": new Position(181, 177, 8)
});

CommandHandler.prototype.handleCommandWaypoint = function(player, waypoint) {

  /*
   * CommandHandler.handleCommandWaypoint
   * Executes the waypoint command
   */

  if(!this.WAYPOINTS.hasOwnProperty(waypoint)) {
    return player.sendCancelMessage("This waypoint does not exist.");
  }

  return gameServer.world.creatureHandler.teleportCreature(player, this.WAYPOINTS[waypoint]);

}

CommandHandler.prototype.handle = function(player, message) {

  //if(player.getProperty(CONST.PROPERTIES.ROLE) !== CONST.ROLES.ADMIN) {
  //  return;
  //}

  message = message.split(" ");

  if(message[0] === "/property") {
    return player.setProperty(Number(message[1]), Number(message[2]));
  }

  if(message[0] === "/exp") {
    let levelBefore = player.getLevel();
    player.incrementProperty(CONST.PROPERTIES.EXPERIENCE, Number(message[1]) || 0);
    let levelAfter = player.getLevel();
    if(levelAfter !== levelBefore) {
      player.handleLevelChange(levelBefore, levelAfter);
    }
    return;
  }

  if(message[0] === "/waypoint") {
    return this.handleCommandWaypoint(player, message[1]);
  }

  if(message[0] === "/teleport") {
    return gameServer.world.creatureHandler.teleportCreature(player, new Position(Number(message[1]), Number(message[2]), Number(message[3])));
  }

  if(message[0] === "/broadcast") {
    return gameServer.world.broadcastPacket(new ServerMessagePacket(message[1]));
  }

  if(message[0] === "/spawn") {
    let id = Number(message[1]);
    return gameServer.world.creatureHandler.spawnCreature(id, player.getPosition());
  }

  if(message[0] === "/path") {
    let a = player.getPosition();
    let b = a.add(new Position(Number(message[1]), Number(message[2]), 0));
    let p = gameServer.world.findPath(player, a, b, 1);
    p.forEach(function(tile) {
      gameServer.world.sendMagicEffect(tile.getPosition(), CONST.EFFECT.MAGIC.TELEPORT);
    });
  }

}

module.exports = CommandHandler;
