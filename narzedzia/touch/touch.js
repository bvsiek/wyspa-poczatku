"use strict";

/*
 * Sterowanie dotykowe dla klienta Forby / Wyspa Początku
 *
 * - krzyżak (8 kierunków): przytrzymaj, żeby iść; działa jak strzałki na klawiaturze
 * - stuknięcie w mapę: idź w to miejsce (jak kliknięcie myszą)
 * - przytrzymanie palca na mapie lub przedmiocie (0,5 s): menu jak pod prawym przyciskiem myszy
 * - przeciąganie palcem: przenoszenie przedmiotów (jak przeciąganie myszą)
 * - przyciski: CEL (atakuj najbliższego potwora / następnego), STOP (przestań atakować), CZAT (klawiatura ekranowa)
 */

const TouchControls = function() {

  this.LONG_PRESS_MS = 500;
  this.MOVE_TOLERANCE = 12;

  this.__press = null;
  this.__dpadKeys = new Map();

  this.__createOverlay();
  this.__bindPointerTranslation();

  // Pokaż sterowanie tylko na urządzeniach dotykowych (albo po dopisaniu ?dotyk do adresu)
  if(this.isTouchDevice() || /[?&]dotyk/.test(window.location.search)) {
    document.body.classList.add("touch-enabled");
  }

  // Krzyżak i przyciski pokazują się dopiero po wejściu do gry (nie zasłaniają ekranu logowania)
  setInterval(function() {
    document.body.classList.toggle("touch-ingame", Boolean(this.__inGame()));
  }.bind(this), 500);

}

TouchControls.prototype.isTouchDevice = function() {

  return ("ontouchstart" in window) || (navigator.maxTouchPoints > 0) || window.matchMedia("(pointer: coarse)").matches;

}

TouchControls.prototype.__inGame = function() {

  return window.gameClient && gameClient.networkManager && gameClient.networkManager.isConnected() && gameClient.player;

}

/* ---------------------------------------------------------------- krzyżak i przyciski */

TouchControls.prototype.__createOverlay = function() {

  let K = Keyboard.prototype.KEYS;

  // [etykieta, kod klawisza] w układzie 3x3 (środek pusty)
  let layout = [
    ["↖", K.KEYPAD_7], ["▲", K.UP_ARROW], ["↗", K.KEYPAD_9],
    ["◀", K.LEFT_ARROW], null, ["▶", K.RIGHT_ARROW],
    ["↙", K.KEYPAD_1], ["▼", K.DOWN_ARROW], ["↘", K.KEYPAD_3]
  ];

  let dpad = document.createElement("div");
  dpad.id = "touch-dpad";

  layout.forEach(function(entry) {

    let cell = document.createElement("div");

    if(entry === null) {
      cell.className = "touch-dpad-center";
      dpad.appendChild(cell);
      return;
    }

    cell.className = "touch-dpad-button";
    cell.textContent = entry[0];
    this.__bindHoldKey(cell, entry[1]);
    dpad.appendChild(cell);

  }, this);

  let actions = document.createElement("div");
  actions.id = "touch-actions";

  actions.appendChild(this.__actionButton("CEL", "touch-target", this.targetNextCreature.bind(this)));
  actions.appendChild(this.__actionButton("STOP", "touch-stop", this.clearTarget.bind(this)));
  actions.appendChild(this.__actionButton("CZAT", "touch-chat", this.openChat.bind(this)));

  document.body.appendChild(dpad);
  document.body.appendChild(actions);

}

TouchControls.prototype.__actionButton = function(label, id, callback) {

  let button = document.createElement("div");
  button.id = id;
  button.className = "touch-action-button";
  button.textContent = label;

  button.addEventListener("pointerdown", function(event) {
    event.preventDefault();
    event.stopPropagation();
    button.classList.add("pressed");
    callback();
  });

  ["pointerup", "pointercancel", "pointerleave"].forEach(function(type) {
    button.addEventListener(type, function() { button.classList.remove("pressed"); });
  });

  return button;

}

TouchControls.prototype.__bindHoldKey = function(element, keyCode) {

  // Przytrzymanie = klawisz wciśnięty; klawiatura gry odczytuje to w każdej klatce
  let release = function(event) {
    if(this.__dpadKeys.get(event.pointerId) !== keyCode) {
      return;
    }
    this.__dpadKeys.delete(event.pointerId);
    element.classList.remove("pressed");
    if(window.gameClient) {
      gameClient.keyboard.__activeKeys.delete(keyCode);
    }
  }.bind(this);

  element.addEventListener("pointerdown", function(event) {
    event.preventDefault();
    event.stopPropagation();
    if(!this.__inGame()) {
      return;
    }
    element.setPointerCapture(event.pointerId);
    this.__dpadKeys.set(event.pointerId, keyCode);
    element.classList.add("pressed");
    gameClient.keyboard.__activeKeys.add(keyCode);
  }.bind(this));

  element.addEventListener("pointerup", release);
  element.addEventListener("pointercancel", release);
  element.addEventListener("lostpointercapture", release);

}

/* ---------------------------------------------------------------- akcje */

TouchControls.prototype.__getMonsters = function() {

  let player = gameClient.player;
  let own = player.getPosition();

  return Object.values(gameClient.world.activeCreatures).filter(function(creature) {
    if(creature === player || creature.type !== CONST.TYPES.MONSTER) {
      return false;
    }
    let position = creature.getPosition();
    return position.z === own.z && Math.abs(position.x - own.x) <= 7 && Math.abs(position.y - own.y) <= 5;
  }).sort(function(a, b) {
    let pa = a.getPosition(), pb = b.getPosition();
    return (Math.max(Math.abs(pa.x - own.x), Math.abs(pa.y - own.y)) - Math.max(Math.abs(pb.x - own.x), Math.abs(pb.y - own.y)));
  });

}

TouchControls.prototype.targetNextCreature = function() {

  if(!this.__inGame()) {
    return;
  }

  let monsters = this.__getMonsters();

  if(monsters.length === 0) {
    return gameClient.interface.setCancelMessage("Brak potworów w pobliżu.");
  }

  // Kolejne stuknięcia przełączają na następnego potwora
  let current = gameClient.player.getTarget ? gameClient.player.getTarget() : null;
  let index = monsters.indexOf(current);
  let next = monsters[(index + 1) % monsters.length];

  gameClient.player.setTarget(next);
  gameClient.send(new TargetPacket(next.id));

}

TouchControls.prototype.clearTarget = function() {

  if(!this.__inGame()) {
    return;
  }

  gameClient.player.setTarget(null);
  gameClient.send(new TargetPacket(0));

}

TouchControls.prototype.openChat = function() {

  if(!this.__inGame()) {
    return;
  }

  let manager = gameClient.interface.channelManager;

  if(manager.__disabled) {
    manager.toggleInputLock();
  }

  // Fokus otwiera klawiaturę ekranową telefonu
  manager.__inputElement.focus();

}

/* ---------------------------------------------------------------- dotyk -> zdarzenia myszy */

TouchControls.prototype.__isGameSurface = function(target) {

  // Mapa gry i sloty z przedmiotami (ekwipunek, plecaki, okno handlu)
  return target && (target.tagName === "CANVAS" || (target.closest && target.closest(".slot, .body")));

}

TouchControls.prototype.__mouse = function(type, source, target, buttons) {

  let event = new MouseEvent(type, {
    "bubbles": true,
    "cancelable": true,
    "view": window,
    "clientX": source.clientX,
    "clientY": source.clientY,
    "screenX": source.screenX,
    "screenY": source.screenY,
    "button": type === "contextmenu" ? 2 : 0,
    "buttons": buttons
  });

  (target || document.body).dispatchEvent(event);

}

TouchControls.prototype.__bindPointerTranslation = function() {

  document.addEventListener("pointerdown", function(event) {

    if(event.pointerType !== "touch" || !this.__isGameSurface(event.target)) {
      return;
    }

    // Zablokuj przewijanie/zoom i domyślne zdarzenia myszy przeglądarki
    event.preventDefault();

    let press = {
      "id": event.pointerId,
      "target": event.target,
      "startX": event.clientX,
      "startY": event.clientY,
      "moved": false,
      "long": false,
      "timer": null
    };

    press.timer = setTimeout(function() {
      if(press.moved) {
        return;
      }
      press.long = true;
      // Przytrzymanie = prawy przycisk myszy (menu kontekstowe); zwolnij "wciśniętą" lewą
      this.__mouse("mouseup", event, document.body, 0);
      this.__mouse("contextmenu", event, press.target, 2);
      if(navigator.vibrate) {
        navigator.vibrate(20);
      }
    }.bind(this), this.LONG_PRESS_MS);

    this.__press = press;
    this.__mouse("mousedown", event, press.target, 1);

  }.bind(this), { "passive": false });

  document.addEventListener("pointermove", function(event) {

    let press = this.__press;

    if(press === null || event.pointerId !== press.id) {
      return;
    }

    event.preventDefault();

    if(Math.abs(event.clientX - press.startX) + Math.abs(event.clientY - press.startY) > this.MOVE_TOLERANCE) {
      press.moved = true;
    }

    if(!press.long) {
      this.__mouse("mousemove", event, document.elementFromPoint(event.clientX, event.clientY), 1);
    }

  }.bind(this), { "passive": false });

  let finish = function(event) {

    let press = this.__press;

    if(press === null || event.pointerId !== press.id) {
      return;
    }

    clearTimeout(press.timer);
    this.__press = null;

    if(press.long) {
      return;
    }

    // Puść "przycisk myszy" nad elementem pod palcem (stuknięcie albo upuszczenie przeciąganego przedmiotu)
    let target = event.type === "pointercancel" ? document.body : (document.elementFromPoint(event.clientX, event.clientY) || press.target);
    this.__mouse("mouseup", event, target, 0);

  }.bind(this);

  document.addEventListener("pointerup", finish);
  document.addEventListener("pointercancel", finish);

}

window.addEventListener("load", function() {
  window.touchControls = new TouchControls();
});
