from pathlib import Path
p = Path("index.html")
s = p.read_text(encoding="utf-8")
changes = [
 ("r.shadowMap.enabled=S.graphics==='High';", "r.shadowMap.enabled=false;"),
 ("const sh=on('real shadows');", "const sh=false;"),
 ("if(S.bloom!=='Off'||(S.aa??'FXAA')!=='Off')bloom(r);", "/* Mobile: bypass postprocessing. */"),
 ("const body = this.driverBody = new THREE.Group();", "const body = this.driverBody = new THREE.Group();\n        body.visible = false;"),
 ("var remoteDriverHere = connected && mode === 'pass';", "var remoteDriverHere = connected && mode === 'pass' && remMode === 'drive';"),
]
for old, new in changes:
    if old not in s:
        print("Skipping absent source:", old)
        continue
    s = s.replace(old, new, 1)
p.write_text(s, encoding="utf-8")
