"use strict";

/*
 * Wyspa Początku - wersja dla jednego gracza w przeglądarce
 *
 * Zamiast łączyć się z serwerem logowania i serwerem gry przez sieć, klient rozmawia
 * z serwerem uruchomionym w Web Workerze (server/server-worker.js) w tej samej karcie.
 * Konta i postacie są zapisywane w localStorage tej przeglądarki.
 */

const OfflineServer = (function() {

  const STORAGE_KEY = "wyspa-poczatku-konta";

  let worker = null;
  let ready = false;
  let queue = [];
  let sockets = new Map();
  let nextId = 1;
  let pending = { "login": null, "create": null };

  function loadAccounts() {
    try {
      return JSON.parse(localStorage.getItem(STORAGE_KEY) || "{}");
    } catch(error) {
      return {};
    }
  }

  function saveAccounts(accounts) {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(accounts));
    } catch(error) {
      console.error("Nie udało się zapisać postaci w przeglądarce", error);
    }
  }

  function post(message, transfer) {
    if(!ready && message.type !== "init") {
      return queue.push([message, transfer]);
    }
    worker.postMessage(message, transfer || []);
  }

  function start() {

    worker = new Worker("server/server-worker.js");

    worker.onmessage = function(event) {

      let message = event.data;

      switch(message.type) {
        case "ready":
          ready = true;
          console.log("Serwer gry działa w przeglądarce.");
          queue.forEach(function([m, t]) { worker.postMessage(m, t || []); });
          queue = [];
          break;
        case "fatal":
          console.error(message.error);
          if(window.gameClient) {
            gameClient.interface.modalManager.open("floater-connecting", "Serwer gry nie uruchomił się: " + message.error.split("\n")[0]);
          }
          break;
        case "persist":
          saveAccounts(message.accounts);
          break;
        case "login-result":
          if(pending.login) pending.login(message);
          pending.login = null;
          break;
        case "create-result":
          if(pending.create) pending.create(message);
          pending.create = null;
          break;
        case "data": {
          let socket = sockets.get(message.id);
          if(socket) socket.__receive(message.data);
          break;
        }
        case "close": {
          let socket = sockets.get(message.id);
          if(socket) socket.__closedByServer();
          break;
        }
      }

    };

    worker.onerror = function(event) {
      console.error("Błąd serwera gry:", event.message);
    };

    worker.postMessage({ "type": "init", "accounts": loadAccounts() });

  }

  // Udaje obiekt WebSocket, którego używa klient
  function LocalSocket(id) {
    this.id = id;
    this.binaryType = "arraybuffer";
    this.readyState = 0;
    this.onopen = null;
    this.onmessage = null;
    this.onclose = null;
    this.onerror = null;
    sockets.set(id, this);
    setTimeout(function() {
      this.readyState = 1;
      if(this.onopen) this.onopen({ "type": "open" });
    }.bind(this), 0);
  }

  LocalSocket.prototype.send = function(data) {
    if(this.readyState !== 1) return;
    let bytes = data instanceof ArrayBuffer ? new Uint8Array(data) : new Uint8Array(data.buffer || data, data.byteOffset || 0, data.byteLength);
    let copy = bytes.slice().buffer;
    post({ "type": "data", "id": this.id, "data": copy }, [copy]);
  };

  LocalSocket.prototype.close = function() {
    if(this.readyState >= 2) return;
    post({ "type": "close", "id": this.id });
    this.__closedByServer();
  };

  LocalSocket.prototype.__receive = function(arrayBuffer) {
    if(this.onmessage) this.onmessage({ "data": arrayBuffer });
  };

  LocalSocket.prototype.__closedByServer = function() {
    if(this.readyState === 3) return;
    this.readyState = 3;
    sockets.delete(this.id);
    if(this.onclose) this.onclose({ "type": "close" });
  };

  return {
    "start": start,
    "save": function() { if(ready) worker.postMessage({ "type": "save" }); },
    "login": function(account, password) {
      return new Promise(function(resolve, reject) {
        let id = nextId++;
        pending.login = function(result) {
          if(!result.ok) return reject(result.error);
          resolve(new LocalSocket(result.id));
        };
        post({ "type": "login", "id": id, "account": account, "password": password });
      });
    },
    "createAccount": function(options) {
      return new Promise(function(resolve, reject) {
        pending.create = function(result) {
          result.ok ? resolve() : reject(result.error);
        };
        post({ "type": "create", "account": options.account, "password": options.password, "name": options.name, "sex": options.sex });
      });
    }
  };

})();

// Logowanie: zamiast serwera logowania i WebSocketu - serwer w przeglądarce
NetworkManager.prototype.connect = function() {

  let { account, password } = gameClient.interface.getAccountDetails();

  OfflineServer.login(account, password).then(function(socket) {

    this.socket = socket;
    this.socket.onopen = this.__handleConnection.bind(this);
    this.socket.onmessage = this.__handlePacket.bind(this);
    this.socket.onclose = this.__handleClose.bind(this);
    this.socket.onerror = this.__handleError.bind(this);

  }.bind(this)).catch(function(error) {
    gameClient.interface.modalManager.open("floater-connecting", error);
  });

};

// Zakładanie konta: zapis w tej przeglądarce
NetworkManager.prototype.createAccount = function(options) {

  OfflineServer.createAccount(options).then(function() {
    document.getElementById("user-username").value = options.account;
    document.getElementById("user-password").value = options.password;
    gameClient.interface.modalManager.open("floater-connecting", "Konto i postać zostały utworzone. Możesz wejść do gry.");
  }).catch(function(error) {
    gameClient.interface.modalManager.open("floater-connecting", error);
  });

};

OfflineServer.start();

// Zapisz postać, gdy karta przechodzi w tło albo jest zamykana
document.addEventListener("visibilitychange", function() {
  if(document.visibilityState === "hidden") OfflineServer.save();
});
window.addEventListener("pagehide", function() { OfflineServer.save(); });
