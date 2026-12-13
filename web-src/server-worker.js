"use strict";

/*
 * Wyspa Początku - serwer gry uruchomiony w przeglądarce (Web Worker)
 *
 * Ten plik uruchamia oryginalny serwer Node.js (src/, data/) bez zmian w jego kodzie:
 *  - pliki serwera są w vfs.json (wirtualny dysk tylko do odczytu),
 *  - moduły Node (fs, path, ws, http, net, crypto, sqlite3...) są zastąpione prostymi zamiennikami,
 *  - "połączenie WebSocket" to wiadomości postMessage między kartą przeglądarki a tym workerem,
 *  - konta i postacie są zapisywane w localStorage strony (przez wiadomości "persist").
 */

importScripts("buffer.js");

const VERSION_FILES = self.location.href.replace(/[^/]*$/, "");

self.global = self;

/* ------------------------------------------------------------------ wirtualny dysk */

const VFS = new Map();
const WRITES = new Map();

function normalize(p) {
  let parts = [];
  p.split("/").forEach(function(part) {
    if(part === "" || part === ".") return;
    if(part === "..") return parts.pop();
    parts.push(part);
  });
  return "/" + parts.join("/");
}

const pathShim = {
  sep: "/",
  join: function() { return normalize(Array.prototype.slice.call(arguments).join("/")); },
  resolve: function() { return normalize(Array.prototype.slice.call(arguments).join("/")); },
  dirname: function(p) { return normalize(p).replace(/\/[^/]*$/, "") || "/"; },
  basename: function(p, ext) { let b = normalize(p).split("/").pop(); return ext && b.endsWith(ext) ? b.slice(0, -ext.length) : b; },
  extname: function(p) { let m = /\.[^./]*$/.exec(p); return m ? m[0] : ""; }
};

function vfsGet(p) {
  p = normalize(p);
  if(WRITES.has(p)) return WRITES.get(p);
  if(VFS.has(p)) return VFS.get(p);
  return undefined;
}

const fsShim = {
  existsSync: function(p) { return vfsGet(p) !== undefined; },
  readFileSync: function(p, encoding) {
    let entry = vfsGet(p);
    if(entry === undefined) {
      let error = new Error("ENOENT: no such file " + p);
      error.code = "ENOENT";
      throw error;
    }
    let buffer = entry.binary ? Buffer.from(entry.data, "base64") : Buffer.from(entry.data, "utf8");
    if(encoding) return buffer.toString(typeof encoding === "string" ? encoding : encoding.encoding || "utf8");
    return buffer;
  },
  writeFileSync: function(p, data) {
    WRITES.set(normalize(p), { "binary": false, "data": String(data) });
  },
  appendFile: function() { let cb = arguments[arguments.length - 1]; if(typeof cb === "function") cb(null); },
  createWriteStream: function() { return { write: function() {}, end: function() {}, on: function() {} }; },
  readdirSync: function(p) {
    let prefix = normalize(p) + "/";
    let names = new Set();
    VFS.forEach(function(_, key) { if(key.startsWith(prefix)) names.add(key.slice(prefix.length).split("/")[0]); });
    return Array.from(names);
  }
};

/* ------------------------------------------------------------------ zdarzenia i zamienniki modułów Node */

function Emitter() { this.__listeners = {}; }
Emitter.prototype.on = function(name, cb) { (this.__listeners[name] = this.__listeners[name] || []).push(cb); return this; };
Emitter.prototype.once = function(name, cb) { let self = this; let wrap = function() { self.off(name, wrap); cb.apply(this, arguments); }; return this.on(name, wrap); };
Emitter.prototype.off = function(name, cb) { this.__listeners[name] = (this.__listeners[name] || []).filter(function(x) { return x !== cb; }); return this; };
Emitter.prototype.removeListener = Emitter.prototype.off;
Emitter.prototype.emit = function(name) { let args = Array.prototype.slice.call(arguments, 1); (this.__listeners[name] || []).slice().forEach(function(cb) { cb.apply(this, args); }, this); return true; };

function DummyServer() { Emitter.call(this); }
DummyServer.prototype = Object.create(Emitter.prototype);
DummyServer.prototype.listen = function() { let self = this; setTimeout(function() { self.emit("listening"); }, 0); return this; };
DummyServer.prototype.close = function() {};
DummyServer.prototype.closeAllConnections = function() {};

// Serwerowa strona "połączenia WebSocket"
function WorkerSocket(id) {
  Emitter.call(this);
  this.id = id;
  this.destroyed = false;
  this.readyState = 1;
  let socket = this;
  this._socket = {
    id: id,
    bytesWritten: 0,
    bytesRead: 0,
    address: function() { return { "address": "przegladarka", "family": "local", "port": 0 }; }
  };
}
WorkerSocket.prototype = Object.create(Emitter.prototype);
WorkerSocket.prototype.send = function(buffer) {
  if(this.destroyed) return;
  let bytes = buffer instanceof Uint8Array ? buffer : new Uint8Array(buffer);
  let copy = bytes.slice().buffer;
  this._socket.bytesWritten += bytes.length;
  self.postMessage({ "type": "data", "id": this.id, "data": copy }, [copy]);
};
WorkerSocket.prototype.ping = function() { let s = this; setTimeout(function() { s.emit("pong"); }, 0); };
WorkerSocket.prototype.terminate = function() { this.close(); };
WorkerSocket.prototype.close = function() {
  if(this.destroyed) return;
  this.destroyed = true;
  this.readyState = 3;
  self.postMessage({ "type": "close", "id": this.id });
  this.emit("close");
};
WorkerSocket.prototype.__receive = function(arrayBuffer) {
  this._socket.bytesRead += arrayBuffer.byteLength;
  this.emit("message", Buffer.from(arrayBuffer));
};

function WSServer() { Emitter.call(this); }
WSServer.prototype = Object.create(Emitter.prototype);
WSServer.prototype.handleUpgrade = function() {};
WSServer.prototype.close = function() {};

// Konta przechowywane w pamięci workera i zapisywane przez stronę w localStorage
const ACCOUNTS = { "data": {} };

function persistAccounts() {
  self.postMessage({ "type": "persist", "accounts": ACCOUNTS.data });
}

const sqliteShim = {
  OPEN_READWRITE: 2,
  Database: function(file, mode, callback) {
    if(typeof mode === "function") callback = mode;
    setTimeout(function() { callback && callback(null); }, 0);
    this.run = function(sql, values, cb) {
      values = values || [];
      if(/^\s*INSERT INTO accounts/i.test(sql)) {
        let [account, hash, name, character] = values;
        let taken = Object.values(ACCOUNTS.data).some(function(a) { return a.name.toLowerCase() === String(name).toLowerCase(); });
        if(ACCOUNTS.data[account] || taken) return cb && cb.call({}, { "code": "SQLITE_CONSTRAINT" });
        ACCOUNTS.data[account] = { "hash": hash, "name": name, "character": character };
        persistAccounts();
        return cb && cb.call({}, null);
      }
      if(/^\s*UPDATE accounts SET character/i.test(sql)) {
        let [character, account] = values;
        if(ACCOUNTS.data[account]) {
          ACCOUNTS.data[account].character = character;
          persistAccounts();
        }
        return cb && cb.call({}, null);
      }
      return cb && cb.call({}, null);
    };
    this.get = function(sql, values, cb) {
      let account = ACCOUNTS.data[values[0]];
      if(account === undefined) return cb(null, undefined);
      if(/SELECT character/i.test(sql)) return cb(null, { "character": account.character });
      if(/SELECT hash/i.test(sql)) return cb(null, { "hash": account.hash });
      return cb(null, account);
    };
    this.serialize = function(fn) { fn && fn(); };
    this.exec = function(sql, cb) { cb && cb(null); };
    this.close = function(cb) { cb && cb(null); };
  }
};

// Hasła: prosta (niekryptograficzna) suma - gra jest lokalna, dane i tak są w tej przeglądarce
function simpleHash(text) {
  let h1 = 0xdeadbeef, h2 = 0x41c6ce57;
  for(let i = 0; i < text.length; i++) {
    let c = text.charCodeAt(i);
    h1 = Math.imul(h1 ^ c, 2654435761);
    h2 = Math.imul(h2 ^ c, 1597334677);
  }
  h1 = Math.imul(h1 ^ (h1 >>> 16), 2246822507) ^ Math.imul(h2 ^ (h2 >>> 13), 3266489909);
  h2 = Math.imul(h2 ^ (h2 >>> 16), 2246822507) ^ Math.imul(h1 ^ (h1 >>> 13), 3266489909);
  return "h$" + (h2 >>> 0).toString(16) + (h1 >>> 0).toString(16);
}

const bcryptShim = {
  hash: function(password, rounds, cb) { setTimeout(function() { cb(null, simpleHash(String(password))); }, 0); },
  compare: function(password, hash, cb) { setTimeout(function() { cb(null, simpleHash(String(password)) === hash); }, 0); }
};

const cryptoShim = {
  createHmac: function() { return { update: function() { return this; }, digest: function() { return ""; } }; },
  randomBytes: function(n) { let b = Buffer.alloc(n); for(let i = 0; i < n; i++) b[i] = Math.floor(Math.random() * 256); return b; },
  timingSafeEqual: function(a, b) { return a.toString() === b.toString(); }
};

const BUILTINS = {
  "fs": fsShim,
  "path": pathShim,
  "http": { createServer: function() { return new DummyServer(); } },
  "net": { createServer: function() { return new DummyServer(); }, Socket: function() { DummyServer.call(this); this.connect = function() {}; this.write = function() {}; } },
  "url": { parse: function(u) { return { query: {}, pathname: u }; }, URL: self.URL },
  "crypto": cryptoShim,
  "bcryptjs": bcryptShim,
  "sqlite3": sqliteShim,
  "ws": { Server: WSServer },
  "jsonschema": { Validator: function() { this.validate = function() { return { valid: true, errors: [] }; }; } },
  "events": Emitter
};

/* ------------------------------------------------------------------ minimalny CommonJS */

const MODULES = new Map();

function resolve(request, fromDir) {
  let base = request.startsWith("/") ? normalize(request) : normalize(fromDir + "/" + request);
  let candidates = [base, base + ".js", base + ".json", base + "/index.js"];
  for(let c of candidates) {
    if(VFS.has(c) || WRITES.has(c)) return c;
  }
  // Pliki o innej wielkości liter (np. IPCSocket -> ipcsocket.js)
  let lower = base.toLowerCase();
  for(let key of VFS.keys()) {
    if(key.toLowerCase() === lower || key.toLowerCase() === lower + ".js") return key;
  }
  throw new Error("Nie znaleziono modułu " + request + " (z " + fromDir + ")");
}

function makeRequire(fromDir) {
  let req = function(request) {
    if(BUILTINS.hasOwnProperty(request)) return BUILTINS[request];
    let file = resolve(request, fromDir);
    if(MODULES.has(file)) return MODULES.get(file).exports;
    let module = { "exports": {}, "id": file, "filename": file };
    MODULES.set(file, module);
    let source = fsShim.readFileSync(file, "utf8");
    if(file.endsWith(".json")) {
      module.exports = JSON.parse(source);
      return module.exports;
    }
    let fn = new Function("exports", "require", "module", "__filename", "__dirname", source + "\n//# sourceURL=wyspa://" + file);
    fn.call(module.exports, module.exports, makeRequire(pathShim.dirname(file)), module, file, pathShim.dirname(file));
    return module.exports;
  };
  req.main = null;
  return req;
}

self.process = {
  "env": {},
  "argv": [],
  "platform": "browser",
  "versions": { "node": "22.0.0" },
  "on": function() {},
  "exit": function() {},
  "memoryUsage": function() { return { "heapUsed": 0, "heapTotal": 0, "rss": 0, "external": 0 }; },
  "hrtime": Object.assign(function() { let t = performance.now(); return [Math.floor(t / 1000), Math.floor((t % 1000) * 1e6)]; }, { bigint: function() { return BigInt(Math.floor(performance.now() * 1e6)); } }),
  "cwd": function() { return "/"; },
  "cpuUsage": function() { return { "user": 0, "system": 0 }; },
  "uptime": function() { return performance.now() / 1000; },
  "stdout": { "write": function() {}, "isTTY": false, "clearLine": function() {}, "cursorTo": function() {} }
};

/* ------------------------------------------------------------------ start serwera */

let connections = new Map();

function bootServer() {

  const require = makeRequire("/");

  // Odpowiednik require.js z silnika
  self.CONFIG = require("/config.json");
  self.getDataFile = function() { return pathShim.join("/data", CONFIG.SERVER.CLIENT_VERSION, ...arguments); };
  self.requireData = function() { return require(getDataFile(...arguments)); };
  self.requireModule = function() { return require(pathShim.join("/src", ...arguments)); };
  requireModule("__proto__");
  self.CONST = require("/client/data/" + CONFIG.SERVER.CLIENT_VERSION + "/constants.json");

  const GameServer = requireModule("gameserver");
  self.gameServer = process.gameServer = new GameServer();
  gameServer.initialize();

  // Autozapis postaci co 15 s (karta przeglądarki może zostać zamknięta bez wylogowania)
  setInterval(saveAllPlayers, 15000);

  self.postMessage({ "type": "ready" });

}

function saveAllPlayers() {

  let server = gameServer.HTTPServer.websocketServer;

  server.socketHandler.getConnectedSockets().forEach(function(gameSocket) {
    if(gameSocket.player) {
      server.accountDatabase.saveCharacter(gameSocket, function() {});
    }
  });

}

function handleLogin(message) {

  let db = gameServer.HTTPServer.websocketServer.accountDatabase;
  let account = String(message.account || "").toLowerCase();

  db.getAccountCredentials(account, function(error, result) {

    if(error || result === undefined) {
      return self.postMessage({ "type": "login-result", "ok": false, "error": "Nie ma takiego konta albo hasło jest złe." });
    }

    bcryptShim.compare(message.password, result.hash, function(_, same) {

      if(!same) {
        return self.postMessage({ "type": "login-result", "ok": false, "error": "Nie ma takiego konta albo hasło jest złe." });
      }

      let id = message.id;
      let socket = new WorkerSocket(id);
      connections.set(id, socket);
      socket.on("close", function() { connections.delete(id); });

      self.postMessage({ "type": "login-result", "ok": true, "id": id });

      // Tak samo, jak po udanym "upgrade" połączenia HTTP -> WebSocket
      gameServer.HTTPServer.websocketServer.websocket.emit("connection", socket, null, account);

    });

  });

}

function handleCreateAccount(message) {

  let db = gameServer.HTTPServer.websocketServer.accountDatabase;

  let query = {
    "account": String(message.account || ""),
    "password": String(message.password || ""),
    "name": String(message.name || ""),
    "sex": message.sex || "male"
  };

  if(!/^[a-zA-Z0-9]{1,32}$/.test(query.account) || query.password.length < 1 || !/^[a-zA-Z ]{2,20}$/.test(query.name)) {
    return self.postMessage({ "type": "create-result", "ok": false, "error": "Podaj konto (litery/cyfry), hasło i imię postaci (same litery)." });
  }

  db.createAccount(query, function(error) {
    if(error) {
      return self.postMessage({ "type": "create-result", "ok": false, "error": error === 409 ? "Takie konto albo imię postaci już istnieje." : "Błąd przy tworzeniu konta." });
    }
    self.postMessage({ "type": "create-result", "ok": true });
  });

}

self.onmessage = function(event) {

  let message = event.data;

  switch(message.type) {
    case "init":
      fetch(VERSION_FILES + "vfs.json").then(function(r) { return r.json(); }).then(function(files) {
        Object.keys(files).forEach(function(key) { VFS.set(key, files[key]); });
        ACCOUNTS.data = message.accounts || {};
        try {
          bootServer();
        } catch(error) {
          console.error(error);
          self.postMessage({ "type": "fatal", "error": String(error && error.stack || error) });
        }
      });
      break;
    case "save": return saveAllPlayers();
    case "login": return handleLogin(message);
    case "create": return handleCreateAccount(message);
    case "data": {
      let socket = connections.get(message.id);
      if(socket) socket.__receive(message.data);
      break;
    }
    case "close": {
      let socket = connections.get(message.id);
      if(socket && !socket.destroyed) {
        socket.destroyed = true;
        socket.emit("close");
      }
      break;
    }
  }

};
