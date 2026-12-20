/* Firebase-backed PeerJS-compatible transport for the two-player truck simulator.
   This preserves the existing multiplayer gameplay code while replacing its signaling
   and data channel with Firebase Realtime Database. */
(function (global) {
  'use strict';

  var PREFIX = 'cabover-ats-';
  var config = {
    apiKey: 'AIzaSyCmsTKG5Pq6aglemi4ex3fsRxDcsCH0M4Y',
    authDomain: 'cash-app-a2593.firebaseapp.com',
    databaseURL: 'https://cash-app-a2593-default-rtdb.firebaseio.com',
    projectId: 'cash-app-a2593',
    storageBucket: 'cash-app-a2593.firebasestorage.app',
    messagingSenderId: '992357277985',
    appId: '1:992357277985:web:01f9bbd88ed442a4a41e60',
    measurementId: 'G-DGR3WXQ9C5'
  };
  var firebasePromise = null;
  var database = null;

  function uid() {
    return 'p_' + Date.now().toString(36) + '_' + Math.random().toString(36).slice(2, 12);
  }
  function loadScript(src) {
    return new Promise(function (resolve, reject) {
      var s = document.createElement('script');
      s.src = src;
      s.async = true;
      s.onload = resolve;
      s.onerror = function () { s.remove(); reject(new Error('Firebase SDK could not be loaded')); };
      document.head.appendChild(s);
    });
  }
  function ensureFirebase() {
    if (database) return Promise.resolve(database);
    if (firebasePromise) return firebasePromise;
    firebasePromise = Promise.resolve().then(function () {
      if (global.firebase && global.firebase.database) return;
      return loadScript('https://www.gstatic.com/firebasejs/10.14.1/firebase-app-compat.js')
        .then(function () { return loadScript('https://www.gstatic.com/firebasejs/10.14.1/firebase-database-compat.js'); });
    }).then(function () {
      if (!global.firebase.apps || !global.firebase.apps.length) global.firebase.initializeApp(config);
      database = global.firebase.database();
      return database;
    });
    return firebasePromise;
  }

  function Emitter() { this._events = Object.create(null); }
  Emitter.prototype.on = function (name, fn) {
    if (typeof fn === 'function') (this._events[name] || (this._events[name] = [])).push(fn);
    return this;
  };
  Emitter.prototype._emit = function (name, value) {
    var list = (this._events[name] || []).slice();
    list.forEach(function (fn) { try { fn(value); } catch (e) { setTimeout(function () { throw e; }, 0); } });
  };

  function DataConnection(peer, remoteUid) {
    Emitter.call(this);
    this.peer = peer;
    this.remoteUid = remoteUid;
    this.open = false;
    this._closed = false;
    this._seq = 0;
    this._seen = { state: 0, control: 0, signal: 0 };
    this._bindings = [];
    this._remoteRef = peer._playersRef && remoteUid ? peer._playersRef.child(remoteUid) : null;
    this._localRef = peer._myRef || null;
  }
  DataConnection.prototype = Object.create(Emitter.prototype);
  DataConnection.prototype.constructor = DataConnection;
  DataConnection.prototype._bind = function (ref, event, fn) {
    ref.on(event, fn);
    this._bindings.push({ ref: ref, event: event, fn: fn });
  };
  DataConnection.prototype._detach = function () {
    this._bindings.forEach(function (b) {
      try { b.ref.off(b.event, b.fn); } catch (e) {}
    });
    this._bindings = [];
  };
  DataConnection.prototype._open = function () {
    var self = this;
    if (this._closed) return;
    this._bind(this._remoteRef.child('presence'), 'value', function (snap) {
      if (!snap.exists()) self._remoteClose();
    });
    this._bind(this._remoteRef.child('state'), 'value', function (snap) {
      var d = snap.val(), seq;
      if (!d) return;
      seq = Number(d._seq) || 0;
      if (seq && seq <= self._seen.state) return;
      self._seen.state = seq;
      self._emit('data', d);
    });
    this._bind(this._remoteRef.child('control'), 'value', function (snap) {
      var d = snap.val(), seq;
      if (!d) return;
      seq = Number(d._seq) || 0;
      if (seq && seq <= self._seen.control) return;
      self._seen.control = seq;
      self._emit('data', d);
    });
    this._bind(this._remoteRef.child('signal'), 'value', function (snap) {
      var packet = snap.val(), seq;
      if (!packet || !packet.data) return;
      seq = Number(packet.id) || 0;
      if (seq && seq <= self._seen.signal) return;
      self._seen.signal = seq;
      self._emit('data', packet.data);
    });
    this._bind(this.peer._metaRef, 'value', function (snap) {
      if (!snap.exists()) self._remoteClose();
    });
    this._remoteRef.child('presence').once('value').then(function (snap) {
      if (!snap.exists()) { self._remoteClose(); return; }
      if (self._closed) return;
      self.open = true;
      self._emit('open');
    }).catch(function (err) {
      self._emit('error', { type: 'network', message: err && err.message });
      self._remoteClose();
    });
  };
  DataConnection.prototype.send = function (message) {
    if (!this.open || this._closed || !this._localRef || !message) return;
    var safe, seq = ++this._seq;
    try { safe = JSON.parse(JSON.stringify(message)); } catch (e) { return; }
    safe._seq = seq;
    var target = message.t === 's' || message.t === 'rd' ? 'state'
      : message.t === 'c' ? 'control' : 'signal';
    var value = target === 'signal' ? { id: seq, data: safe } : safe;
    try { this._localRef.child(target).set(value).catch(function () {}); } catch (e) {}
  };
  DataConnection.prototype._remoteClose = function () {
    if (this._closed) return;
    this._closed = true;
    this.open = false;
    this._detach();
    this._emit('close');
  };
  DataConnection.prototype.close = function () {
    if (this._closed) return;
    this._remoteClose();
    if (this.peer && this.peer._role === 'guest' && this.peer._myRef) {
      try { this.peer._myRef.remove(); } catch (e) {}
    }
  };

  function Peer(id) {
    Emitter.call(this);
    this.id = id || null;
    this.open = false;
    this.destroyed = false;
    this.disconnected = false;
    this._role = id ? 'host' : 'guest';
    this._db = null;
    this._roomRef = null;
    this._metaRef = null;
    this._playersRef = null;
    this._myRef = null;
    this._myUid = '';
    this._ownsRoom = false;
    this._guestHandler = null;
    this._connections = [];
    var self = this;
    ensureFirebase().then(function (db) {
      if (self.destroyed) return;
      self._db = db;
      if (self._role === 'host') self._startHost();
      else {
        self.id = uid();
        self.open = true;
        self._emit('open', self.id);
      }
    }).catch(function (err) {
      self._emit('error', { type: 'server-error', message: err && err.message });
    });
  }
  Peer.prototype = Object.create(Emitter.prototype);
  Peer.prototype.constructor = Peer;
  Peer.prototype._startHost = function () {
    var self = this, code = String(this.id || '').replace(PREFIX, '');
    if (!/^[A-Z0-9]{4}$/.test(code)) {
      this._emit('error', { type: 'invalid-id' });
      return;
    }
    this._roomRef = this._db.ref('rooms/' + code);
    this._metaRef = this._roomRef.child('meta');
    this._playersRef = this._roomRef.child('players');
    this._metaRef.once('value').then(function (snap) {
      if (snap.exists()) { self._emit('error', { type: 'unavailable-id' }); return; }
      self._myUid = uid();
      self._myRef = self._playersRef.child(self._myUid);
      return self._roomRef.onDisconnect().remove()
        .then(function () { return self._myRef.onDisconnect().remove(); })
        .then(function () {
          return self._metaRef.set({ hostUid: self._myUid, createdAt: Date.now(), status: 'waiting' });
        }).then(function () {
          return self._myRef.set({ name: 'Host', role: 'host', presence: true, joinedAt: Date.now() });
        }).then(function () {
          if (self.destroyed) return;
          self._ownsRoom = true;
          self._guestHandler = function (playerSnap) {
            if (!playerSnap || playerSnap.key === self._myUid) return;
            var active = self._connections.some(function (c) { return !c._closed; });
            if (active) {
              self._playersRef.child(playerSnap.key).child('status').set('room-full');
              return;
            }
            var connection = new DataConnection(self, playerSnap.key);
            self._connections.push(connection);
            self._emit('connection', connection);
            connection._open();
          };
          self._playersRef.on('child_added', self._guestHandler);
          self.open = true;
          self._emit('open', self.id);
        });
    }).catch(function (err) {
      self._emit('error', { type: 'server-error', message: err && err.message });
    });
  };
  Peer.prototype.connect = function (remoteId) {
    var self = this, connection = null;
    if (this.destroyed || this._role !== 'guest') return null;
    connection = new DataConnection(this, '');
    this._connections.push(connection);
    var code = String(remoteId || '').replace(PREFIX, '');
    if (!/^[A-Z0-9]{4}$/.test(code)) {
      setTimeout(function () { self._emit('error', { type: 'peer-unavailable' }); }, 0);
      return connection;
    }
    ensureFirebase().then(function (db) {
      if (self.destroyed) return;
      self._db = db;
      self._roomRef = db.ref('rooms/' + code);
      self._metaRef = self._roomRef.child('meta');
      self._playersRef = self._roomRef.child('players');
      return self._metaRef.once('value').then(function (metaSnap) {
        if (!metaSnap.exists()) throw new Error('peer-unavailable');
        var meta = metaSnap.val() || {}, hostUid = meta.hostUid;
        if (!hostUid) throw new Error('peer-unavailable');
        return self._playersRef.once('value').then(function (playersSnap) {
          var players = playersSnap.val() || {};
          if (Object.keys(players).length >= 2) throw new Error('peer-unavailable');
          self._myUid = uid();
          self._myRef = self._playersRef.child(self._myUid);
          connection.remoteUid = hostUid;
          connection._remoteRef = self._playersRef.child(hostUid);
          connection._localRef = self._myRef;
          return self._myRef.onDisconnect().remove().then(function () {
            return self._myRef.set({ name: 'Guest', role: 'guest', presence: true, joinedAt: Date.now() });
          }).then(function () {
            var statusHandler = function (snap) {
              if (snap.val() === 'room-full') {
                try { self._myRef.child('status').off('value', statusHandler); } catch (e) {}
                self._emit('error', { type: 'peer-unavailable' });
                connection._remoteClose();
                try { self._myRef.remove(); } catch (e) {}
              }
            };
            self._myRef.child('status').on('value', statusHandler);
            connection._open();
          });
        });
      });
    }).catch(function (err) {
      self._emit('error', { type: 'peer-unavailable', message: err && err.message });
      if (connection) connection._remoteClose();
    });
    return connection;
  };
  Peer.prototype.reconnect = function () {
    if (this.destroyed) return;
    this.disconnected = false;
  };
  Peer.prototype.destroy = function () {
    if (this.destroyed) return;
    this.destroyed = true;
    this.open = false;
    if (this._playersRef && this._guestHandler) {
      try { this._playersRef.off('child_added', this._guestHandler); } catch (e) {}
    }
    this._connections.forEach(function (c) { c._remoteClose(); });
    try {
      if (this._role === 'host' && this._ownsRoom && this._roomRef) this._roomRef.remove();
      else if (this._role === 'guest' && this._myRef) this._myRef.remove();
    } catch (e) {}
    this._emit('close');
  };

  global.Peer = Peer;
})(window);
