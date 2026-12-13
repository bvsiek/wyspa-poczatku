"use strict";

/*
 * Wyspa Początku - sterowanie jak w Tibii i poprawki interfejsu
 *
 * - lewy klik (stuknięcie) w potwora: atak
 * - prawy klik (przytrzymanie palca) w mapę lub przedmiot: "Użyj" - otwiera plecak, ciało potwora, schody itp.
 *   (stare menu kontekstowe: Ctrl + prawy klik)
 * - lista Battle: tylko potwory i NPC w zasięgu wzroku (to samo piętro, widoczny ekran), z aktualnym HP
 */

(function() {

  /* ------------------------------------------------ pomocnicze */

  function isMonster(creature) {
    return creature && creature !== gameClient.player && creature.type === CONST.TYPES.MONSTER;
  }

  function attack(creature) {
    if(gameClient.player.isInProtectionZone && gameClient.player.isInProtectionZone()) {
      return gameClient.interface.setCancelMessage("Nie możesz atakować ze strefy ochronnej.");
    }
    // Ponowne kliknięcie w ten sam cel przerywa atak
    if(gameClient.player.getTarget && gameClient.player.getTarget() === creature) {
      gameClient.player.setTarget(null);
      return gameClient.send(new TargetPacket(0));
    }
    gameClient.player.setTarget(creature);
    gameClient.send(new TargetPacket(creature.id));
  }

  function monsterOnTile(tile) {
    if(!tile || !tile.monsters) {
      return null;
    }
    return Array.from(tile.monsters).find(isMonster) || null;
  }

  /* ------------------------------------------------ lewy klik w potwora = atak */

  const originalClick = Mouse.prototype.__handleMouseClick;

  Mouse.prototype.__handleMouseClick = function() {

    let object = this.__mouseDownObject;

    if(object && object.which instanceof Tile && !gameClient.keyboard.isControlDown() && !gameClient.keyboard.isShiftDown() && this.__multiUseObject === null) {
      let monster = monsterOnTile(object.which);
      if(monster !== null) {
        return attack(monster);
      }
    }

    return originalClick.apply(this, arguments);

  };

  /* ------------------------------------------------ prawy klik = użyj */

  // "Użyj" na przedmiocie, nawet gdy na tym polu stoi potwór (atak jest pod lewym kliknięciem)
  function useItem(object) {
    let item = object.which.peekItem ? object.which.peekItem(object.index) : null;
    if(item !== null && item.isMultiUse && item.isMultiUse()) {
      return this.__setMultiUseItem(object);
    }
    gameClient.send(new ItemUsePacket(object));
  }

  const originalContextMenu = Mouse.prototype.__handleContextMenu;

  Mouse.prototype.__handleContextMenu = function(event) {

    // Ctrl + prawy klik: dawne menu kontekstowe; bez połączenia z grą: nic nie zmieniamy
    if(event.ctrlKey || !gameClient.networkManager.isConnected() || !gameClient.player) {
      return originalContextMenu.apply(this, arguments);
    }

    let target = event.target;

    // Mapa gry
    if(target.id === "screen") {
      event.preventDefault();
      gameClient.interface.menuManager.close();
      let object = this.getWorldObject(event);
      if(object === null || object.which === null) {
        return;
      }
      return useItem.call(this, object);
    }

    // Sloty ekwipunku, plecaków, ciał potworów
    if(target.classList && target.classList.contains("slot")) {
      event.preventDefault();
      gameClient.interface.menuManager.close();
      let object = this.__getSlotObject(event);
      if(object.which === null || object.which === undefined) {
        return;
      }
      let item = object.which.peekItem ? object.which.peekItem(object.index) : null;
      if(item === null) {
        return;
      }
      return useItem.call(this, object);
    }

    return originalContextMenu.apply(this, arguments);

  };

  /* ------------------------------------------------ lista Battle: tylko widoczne potwory i NPC */

  function isVisible(creature) {
    if(!creature || creature === gameClient.player || creature.type === CONST.TYPES.PLAYER) {
      return false;
    }
    let own = gameClient.player.getPosition();
    let position = creature.getPosition();
    return position.z === own.z && Math.abs(position.x - own.x) <= 7 && Math.abs(position.y - own.y) <= 5;
  }

  function refreshBattleList() {

    if(!window.gameClient || !gameClient.player || !gameClient.networkManager.isConnected()) {
      return;
    }

    let battle = gameClient.interface.windowManager.getWindow("battle-window");
    let body = battle.getBody();
    body.style.display = "flex";
    body.style.flexDirection = "column";
    let own = gameClient.player.getPosition();

    Array.from(body.children).forEach(function(node) {

      let creature = gameClient.world.getCreature(Number(node.getAttribute("id")));

      if(creature === null || !isVisible(creature)) {
        node.style.display = "none";
        return;
      }

      node.style.display = "flex";

      // Aktualne HP w liście
      let bars = node.querySelectorAll(".battle-window-bar-wrapper");
      if(bars.length > 0 && bars[0].firstElementChild) {
        bars[0].firstElementChild.innerHTML = "%s|%s".format(creature.state.health, creature.maxHealth);
      }

      // Najbliżsi na górze
      let position = creature.getPosition();
      node.style.order = Math.max(Math.abs(position.x - own.x), Math.abs(position.y - own.y));

    });

  }

  /* ------------------------------------------------ okno umiejętności: poziom i umiejętności liczone z punktów */

  // Wzory jak na serwerze (TibiaWiki): doświadczenie i próby umiejętności dla postaci bez profesji
  const SKILL_CONSTANTS = {
    "magic": [0, 1600, 3.0], "fist": [10, 50, 1.5], "club": [10, 50, 2.0], "sword": [10, 50, 2.0],
    "axe": [10, 50, 2.0], "distance": [10, 25, 2.0], "shielding": [10, 100, 1.5], "fishing": [10, 20, 1.1]
  };
  const PROPERTY_NAMES = { 18: "magic", 19: "fist", 20: "club", 21: "sword", 22: "axe", 23: "distance", 24: "shielding", 25: "fishing", 26: "experience" };

  function experienceFor(level) {
    return Math.round((50 / 3) * (Math.pow(level, 3) - 6 * Math.pow(level, 2) + 17 * level - 12));
  }

  function levelFromExperience(experience) {
    let level = 1;
    while(level < 2000 && experienceFor(level + 1) <= experience) level++;
    return level;
  }

  function skillPointsFor(name, level) {
    let [offset, A, B] = SKILL_CONSTANTS[name];
    return A * ((Math.pow(B, level - offset) - 1) / (B - 1));
  }

  function skillLevel(name, points) {
    let [offset, A, B] = SKILL_CONSTANTS[name];
    return Math.max(offset, Math.floor(offset + Math.log(points * ((B - 1) / A) + 1) / Math.log(B)));
  }

  function refreshSkills() {

    if(!window.gameClient || !gameClient.player || !gameClient.player.skills || !gameClient.player.skills.__skills) {
      return;
    }

    let window_ = gameClient.interface.windowManager.getWindow("skill-window");
    let points = gameClient.player.skills.__skills;

    let experience = Number(points.experience) || 0;
    let level = levelFromExperience(experience);
    let low = experienceFor(level), high = experienceFor(level + 1);

    window_.setSkillValue("level", level);
    window_.setSkillValue("experience", experience, 100 * (experience - low) / Math.max(1, high - low));

    Object.keys(SKILL_CONSTANTS).forEach(function(name) {
      let value = Number(points[name]) || 0;
      let lvl = skillLevel(name, value);
      let from = skillPointsFor(name, lvl), to = skillPointsFor(name, lvl + 1);
      window_.setSkillValue(name, lvl, Math.max(0, Math.min(100, 100 * (value - from) / Math.max(1, to - from))));
    });

    if(gameClient.player.state && gameClient.player.state.speed !== undefined) {
      window_.setSkillValue("speed", gameClient.player.state.speed);
    }

  }

  // Zmiany punktów doświadczenia i umiejętności przychodzą z serwera jako zmiany właściwości
  const originalPropertyChange = PacketHandler.prototype.handlePropertyChange;

  PacketHandler.prototype.handlePropertyChange = function(packet) {
    if(window.gameClient && gameClient.player && packet.guid === gameClient.player.id) {
      if(PROPERTY_NAMES.hasOwnProperty(packet.property) && gameClient.player.skills && gameClient.player.skills.__skills) {
        gameClient.player.skills.__skills[PROPERTY_NAMES[packet.property]] = packet.value;
        refreshSkills();
      }
      if(packet.property === CONST.PROPERTIES.SPEED && gameClient.player.state) {
        gameClient.player.state.speed = packet.value;
      }
    }
    return originalPropertyChange.apply(this, arguments);
  };

  /* ------------------------------------------------ zapis minimapy */

  // Oryginalnie minimapa zapisywała się tylko przy zamykaniu karty (zdarzenie "unload",
  // które nowe przeglądarki blokują). Teraz zapis co 10 s i przy chowaniu/zamykaniu karty.
  function saveMinimap() {
    if(!window.gameClient || !gameClient.database || !gameClient.database.__loadedMinimapChunks) {
      return;
    }
    let database = gameClient.database;
    Object.keys(database.__loadedMinimapChunks).forEach(function(id) {
      let chunk = database.__loadedMinimapChunks[id];
      if(!chunk || !chunk.imageData) {
        return;
      }
      try {
        database.transaction("minimap", "readwrite").put({ "chunk": id, "data": chunk.imageData });
      } catch(error) {
        console.error("Nie udało się zapisać minimapy", error);
      }
    });
    try {
      gameClient.interface.settings.saveState();
    } catch(error) {}
  }

  window.addEventListener("load", function() {
    setInterval(refreshBattleList, 250);
    setInterval(refreshSkills, 1000);
    setInterval(saveMinimap, 10000);
  });

  document.addEventListener("visibilitychange", function() {
    if(document.visibilityState === "hidden") {
      saveMinimap();
    }
  });

  window.addEventListener("pagehide", saveMinimap);

})();
