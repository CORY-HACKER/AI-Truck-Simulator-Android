from pathlib import Path
p = Path("index.html")
s = p.read_text(encoding="utf-8")
def replace(old, new):
    global s
    if old not in s:
        raise RuntimeError("Missing patch anchor: " + old)
    s = s.replace(old, new, 1)
replace("renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.35));", "renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.25));")
replace("if(S.bloom!=='Off'||(S.aa??'FXAA')!=='Off')bloom(r);", "/* Mobile: no bloom or postprocessing AA. */")
replace("const sh=on('real shadows');", "const sh=false;")
replace("var doorRadius = 2.6 * ((game.cab && game.cab.size) || 1.35);", "var doorRadius = 3.5;")
# Keep the mobile renderer lightweight and seat visuals tied to occupancy.
replace("r.shadowMap.enabled=S.graphics==='High';", "r.shadowMap.enabled=false;")
replace("seatVisuals(remote.rig, occupied && remMode === 'drive', false, null);", "seatVisuals(remote.rig, occupied && remMode === 'drive', occupied && remMode === 'pass', null);")
replace("if (cab.driverHead) cab.driverHead.visible = !(fp && localMode === 'drive');", "if (cab.driverHead) cab.driverHead.visible = !!driver && !(fp && localMode === 'drive');")
p.write_text(s, encoding="utf-8")
