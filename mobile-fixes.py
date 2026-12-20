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
]
for old, new in changes:
    if old not in s:
        print("Skipping absent source:", old)
        continue
    s = s.replace(old, new, 1)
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
