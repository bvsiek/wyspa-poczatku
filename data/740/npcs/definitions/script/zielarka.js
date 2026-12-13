module.exports = function npc() {

  // Zdarzenia rozmowy
  this.setBaseState(baseTalkState);

  this.on("focus", player => this.say("Dzien dobry, %s! Mam jedzenie i narzedzia. Zapytaj o \"oferte\".".format(player.getProperty(CONST.PROPERTIES.NAME))));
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
  }

}
