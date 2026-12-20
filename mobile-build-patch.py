from pathlib import Path
p = Path("index.html")
s = p.read_text(encoding="utf-8")
# Skip legacy patch when uploaded HTML is already optimized.
if "r.shadowMap.enabled = false;" in s and "seatVisuals(remote.rig, occupied && remMode === 'drive', occupied && remMode === 'pass', null);" in s:
    print("Mobile HTML already patched; keeping uploaded source")
    raise SystemExit(0)
def replace(old, new):
    global s
    if old not in s:
        print("Skipping already changed or absent anchor:", old)
        return
    s = s.replace(old, new, 1)
replace("renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.35));", "renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.25));")
replace("if(S.bloom!=='Off'||(S.aa??'FXAA')!=='Off')bloom(r);", "/* Mobile: no bloom or postprocessing AA. */")
replace("const sh=on('real shadows');", "const sh=false;")
replace("var doorRadius = 2.6 * ((game.cab && game.cab.size) || 1.35);", "var doorRadius = 3.5;")
# Keep the mobile renderer lightweight and seat visuals tied to occupancy.
replace("r.shadowMap.enabled=S.graphics==='High';", "r.shadowMap.enabled=false;")
replace("seatVisuals(remote.rig, occupied && remMode === 'drive', false, null);", "seatVisuals(remote.rig, occupied && remMode === 'drive', occupied && remMode === 'pass', null);")
replace("if (cab.driverHead) cab.driverHead.visible = !(fp && localMode === 'drive');", "if (cab.driverHead) cab.driverHead.visible = !!driver && !(fp && localMode === 'drive');")

# Mobile dashboard: limit expensive canvas redraws and GPU texture uploads to 20 Hz.
replace("if (this.dashTimer >= 0.040) {", "if (this.dashTimer >= 0.050) {")
# Both local and remote door prompts use the same reach.
replace("var doorRadius = 2.6 * ((game.cab && game.cab.size) || 1.35);", "var doorRadius = 3.5;")
# Keep empty-seat upper body parts hidden even when the camera changes.
replace("cab.driverUpper[i].visible = !(fp && localMode === 'drive' && i === cab.driverUpper.length - 1);", "cab.driverUpper[i].visible = !!driver && !(fp && localMode === 'drive' && i === cab.driverUpper.length - 1);")
replace("if (cab.passengerHead) cab.passengerHead.visible = !(fp && localMode === 'pass');", "if (cab.passengerHead) cab.passengerHead.visible = !!passenger && !(fp && localMode === 'pass');")
replace("if (cab.passengerNeck) cab.passengerNeck.visible = !(fp && localMode === 'pass');", "if (cab.passengerNeck) cab.passengerNeck.visible = !!passenger && !(fp && localMode === 'pass');")

p.write_text(s, encoding="utf-8")

# Build trigger after mobile-fixes compatibility update.

# Firebase multiplayer build trigger.
