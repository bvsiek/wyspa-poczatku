module.exports = function npc() {

  // Zdarzenia rozmowy
  this.setBaseState(baseTalkState);

  this.on("focus", player => this.say("Witaj w swiatyni, %s. Jesli jestes ranny, powiedz \"ulecz\".".format(player.getProperty(CONST.PROPERTIES.NAME))));
  this.on("defocus", player => this.say("Do zobaczenia!"));
  this.on("exit", player => this.say("Hmpf, nawet sie nie pozegnal."));
  this.on("regreet", player => this.say("Tak, %s?".format(player.getProperty(CONST.PROPERTIES.NAME))));
  this.on("idle", player => this.say("No coz, nastepny prosze."));
  this.on("busy", player => this.say("Chwileczke, %s, rozmawiam juz z kims.".format(player.getProperty(CONST.PROPERTIES.NAME))));

}

function baseTalkState(state, player, message) {

  switch(message) {
    case "trade":
    case "handel":
    case "oferta":
      this.respond("Prosze, oto moj towar.");
      return this.tradeHandler.openTradeWindow(player);
    case "heal":
    case "ulecz":
    case "lecz":
      if(player.getProperty(CONST.PROPERTIES.HEALTH) < 65) {
        player.setFull(CONST.PROPERTIES.HEALTH);
        return this.respond("Niech cie bogowie strzega, %s. Twoje rany sa uleczone.".format(player.getProperty(CONST.PROPERTIES.NAME)));
      }
      return this.respond("Nie wygladasz zle, %s. Nie moge ci pomoc.".format(player.getProperty(CONST.PROPERTIES.NAME)));
  }

}
