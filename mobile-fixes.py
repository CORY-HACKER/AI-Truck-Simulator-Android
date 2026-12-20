from pathlib import Path
p = Path("index.html")
s = p.read_text(encoding="utf-8")
changes = [
 ("r.shadowMap.enabled=S.graphics==='High';", "r.shadowMap.enabled=false;"),
 ("const sh=on('real shadows');", "const sh=false;"),
 ("if(S.bloom!=='Off'||(S.aa??'FXAA')!=='Off')bloom(r);", "/* Mobile: bypass postprocessing. */"),
 ("const body = this.driverBody = new THREE.Group();", "const body = this.driverBody = new THREE.Group();\n        body.visible = false;"),
 ("var remoteDriverHere = connected && mode === 'pass';", "var remoteDriverHere = connected && mode === 'pass' && remMode === 'drive';"),
 ("if (now - lastSend >= 50) {        /* 20 updates per second */", "if (now - lastSend >= 80) {        /* 12.5 updates per second over Firebase */"),
 ("P.worldX = tgt.pos.x + Math.sin(h) * 14;", "P.worldX = tgt.pos.x + Math.sin(h) * 18;"),
 ("P.worldZ = tgt.pos.z + Math.cos(h) * 14;", "P.worldZ = tgt.pos.z + Math.cos(h) * 18;"),
 ("/* Truck 2 parked 14 m behind Truck 1, same shoulder */", "/* Truck 2 parked 18 m behind Truck 1, same shoulder */"),
]
for old, new in changes:
    if old not in s:
        print("Skipping absent source:", old)
        continue
    s = s.replace(old, new, 1)
# Keep both players in a waiting state until the host starts the shared session.
connected_old = """  function connected() {
    setBusy(false);
    firstState = true;
    lastRecv = performance.now();
    toast('Player connected');
    closeUI();
    if (onStart) {
      var f = onStart; onStart = null;
      setTimeout(function () { try { f(); } catch (e) {} }, 150);
    }
  }"""
connected_new = """  function clearMpStartButton() {
    var b = document.getElementById('mp-start-game');
    if (b && b.parentNode) b.parentNode.removeChild(b);
  }
  function startMpGame() {
    clearMpStartButton();
    if (!onStart) { closeUI(); return; }
    var f = onStart; onStart = null;
    closeUI();
    setTimeout(function () { try { f(); } catch (e) {} }, 150);
  }
  function connected() {
    setBusy(false);
    firstState = true;
    lastRecv = performance.now();
    toast('Player connected');
    closeUI();
    if (role === 'host' && onStart) {
      clearMpStartButton();
      var b = document.createElement('button');
      b.id = 'mp-start-game';
      b.textContent = 'START GAME';
      b.style.cssText = 'position:fixed;left:50%;bottom:24px;transform:translateX(-50%);z-index:14000;min-height:52px;padding:0 30px;border:2px solid #ffd78f;border-radius:12px;background:linear-gradient(#f3c96e,#a86a12);color:#1d1306;font:900 16px system-ui,sans-serif;letter-spacing:1px;box-shadow:0 6px 24px #000a';
      b.onclick = function () { send({ t: 'start' }); startMpGame(); };
      document.body.appendChild(b);
    } else if (role === 'guest') {
      toast('Connected. Waiting for the host to start.');
    }
  }"""
if connected_old not in s:
    raise SystemExit("Connected function patch anchor not found")
s = s.replace(connected_old, connected_new, 1)
hi_old = "      case 'hi': remoteName = String(d.n || '').slice(0, 14); return;"
if hi_old not in s:
    raise SystemExit("onData hi patch anchor not found")
s = s.replace(hi_old, hi_old + "\n      case 'start': startMpGame(); return;", 1)
s = s.replace("  function lost(msg) {\n    conn = null;", "  function lost(msg) {\n    clearMpStartButton();\n    conn = null;", 1)
s = s.replace("  function disconnect() {\n    destroyPeer();", "  function disconnect() {\n    clearMpStartButton();\n    destroyPeer();", 1)

# Load the Firebase-backed PeerJS-compatible transport before the multiplayer lobby script.
peer_tag = '<script async src="https://unpkg.com/peerjs@1.5.4/dist/peerjs.min.js"></script>'
firebase_tag = '<script src="./firebase-peer-shim.js"></script>'
if firebase_tag not in s:
    if peer_tag in s:
        s = s.replace(peer_tag, firebase_tag, 1)
    else:
        head_end = s.lower().find('</head>')
        if head_end >= 0:
            s = s[:head_end] + firebase_tag + '\n' + s[head_end:]

p.write_text(s, encoding="utf-8")
