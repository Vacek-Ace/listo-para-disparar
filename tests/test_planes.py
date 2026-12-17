"""Planes de foto: lista, ficha, sesiones, semáforo, modo campo, fotos a resolución completa,
copia con fotos, Google Calendar (simulado), botón Atrás y desbordes de texto."""
import json, os, pathlib, tempfile, base64, struct, zlib
from datetime import date, timedelta
from urllib.parse import urlparse, parse_qs
from playwright.sync_api import sync_playwright
APP = pathlib.Path(os.environ.get("LPD_APP", pathlib.Path(__file__).resolve().parent.parent / "index.html")).resolve().as_uri()
OUT = os.environ.get("LPD_OUT", tempfile.gettempdir())
TODAY = date.today()

def wx(route):
    q = parse_qs(urlparse(route.request.url).query); hv = q.get("hourly", [""])[0].split(",")
    d0 = TODAY - timedelta(days=1); times = [f"{(d0+timedelta(days=d)).isoformat()}T{h:02d}:00" for d in range(8) for h in range(24)]
    n = len(times); H = {"time": times}
    pick = lambda vals: [vals[(i//24) % 3] for i in range(n)]   # ayer y hoy: verde/ámbar/rojo cíclico
    for k in hv:
        if k == "visibility": H[k] = pick([60000, 30000, 8000])
        elif k == "cloud_cover_low": H[k] = pick([5, 35, 80])
        elif k == "snow_depth": H[k] = [0.25]*n
        elif k == "wind_direction_10m": H[k] = [180]*n
        elif k == "precipitation": H[k] = [0.0]*n
        else: H[k] = pick([10, 20, 40])
    route.fulfill(status=200, content_type="application/json", body=json.dumps({"hourly": H}))

def png(w, h):
    import random; rnd = random.Random(7); blk = [[bytes([rnd.randrange(256) for _ in range(3)])*64 for _ in range(w//64)] for _ in range(h//64)]
    raw = b"".join(b"\x00" + b"".join(blk[y//64]) for y in range(h))
    c = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t+d) & 0xffffffff)
    return b"\x89PNG\r\n\x1a\n" + c(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + c(b"IDAT", zlib.compress(raw)) + c(b"IEND", b"")

GOOGLE = """window.google={accounts:{oauth2:{initTokenClient:(o)=>{ const c={callback:o.callback,requestAccessToken(){ window.__scopes=(window.__scopes||[]).concat(o.scope); setTimeout(()=>c.callback({access_token:'tk',expires_in:3600}),10); }}; return c; },revoke(){}}}};"""

R = []
def ok(n, c, x=""):
    R.append(("OK " if c else "FAIL") + " " + n + (" · " + str(x) if not c else ""))
    if not c: print(R[-1], flush=True)

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 360, "height": 780}, locale="es-ES", timezone_id="Europe/Madrid",
                        permissions=["geolocation"], geolocation={"latitude": 40.39612, "longitude": -3.59544, "accuracy": 6})
    ctx.add_init_script(GOOGLE)
    pg = ctx.new_page(); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    ctx.route("**/api.open-meteo.com/**", wx)
    for u in ["geocoding-api", "archive-api", "marine-api"]: ctx.route(f"**/{u}.open-meteo.com/**", lambda r: r.abort())
    CAL = []
    def cal(route):
        r = route.request; u = urlparse(r.url).path; CAL.append((r.method, u, r.post_data))
        if r.method == "POST" and u.endswith("/calendars"): return route.fulfill(status=200, content_type="application/json", body='{"id":"cal1"}')
        if r.method == "GET": return route.fulfill(status=200, content_type="application/json", body='{"id":"cal1"}')
        if r.method == "POST": return route.fulfill(status=200, content_type="application/json", body='{"id":"ev1"}')
        if r.method == "PATCH": return route.fulfill(status=200, content_type="application/json", body='{"id":"ev1"}')
        if r.method == "DELETE": return route.fulfill(status=204, body="")
    ctx.route("**/www.googleapis.com/calendar/v3/**", cal)
    DRV = []
    def drv(route):
        r = route.request; DRV.append((r.method, r.url))
        if "/upload/drive/v3/files" in r.url: return route.fulfill(status=200, content_type="application/json", body='{"id":"drv1"}')
        if "/drive/v3/files" in r.url and r.method == "GET": return route.fulfill(status=200, content_type="application/json", body='{"files":[{"id":"fold1","modifiedTime":"2000-01-01T00:00:00Z"}]}')
        return route.fulfill(status=200, content_type="application/json", body='{"id":"x"}')
    ctx.route("**/www.googleapis.com/drive/**", drv); ctx.route("**/www.googleapis.com/upload/drive/**", drv)
    ctx.route("**/www.googleapis.com/oauth2/**", lambda r: r.fulfill(status=200, content_type="application/json", body='{"email":"a@b.c"}'))

    pg.goto(APP); pg.wait_for_timeout(700)
    W = lambda ms=450: pg.wait_for_timeout(ms)
    def overflow(name):
        bad = pg.evaluate("""()=>{ const vw=document.documentElement.clientWidth, out=[];
          if(document.documentElement.scrollWidth>vw+1) out.push('page '+document.documentElement.scrollWidth);
          document.querySelectorAll('#app *, #sheet *').forEach(el=>{ const r=el.getBoundingClientRect(); if(!r.width||!r.height) return;
            const cs=getComputedStyle(el); if(cs.position==='fixed') return; if(el.closest('.pn-phv,.steps,.bags,.tcar,.whl-s,.wxh-strip,.chips,.lz-strip,#doflens')) return;
            if(r.right>vw+1||r.left<-1) out.push((el.className||el.tagName)+' '+Math.round(r.left)+'-'+Math.round(r.right));
            if(['B','SPAN','SMALL','DD','DT','P','LI','BUTTON','A','LABEL','DIV','H1','H3'].includes(el.tagName)&&el.scrollWidth>el.clientWidth+2&&cs.overflow==='visible'&&cs.textOverflow!=='ellipsis'&&el.children.length===0) out.push('txt '+(el.className||el.tagName)+': '+el.textContent.slice(0,30)); });
          return out.slice(0,6); }""")
        ok("sin desbordes · " + name, not bad, bad)
    back = lambda: (pg.go_back(), W(500))

    # --- Portada → Viajes → Planes con el selector, y botón Atrás ---
    ok("plan de la guía precargado", pg.evaluate("S.plans.some(p=>p.id==='pl_almodovar')"))
    pg.click('[data-nav="home"]'); W()
    ok("selector Viajes/Planes en Viajes", pg.locator('[data-pa="seg"][data-k="plans"]').count() == 1)
    pg.click('[data-pa="seg"][data-k="plans"]'); W(800)
    ok("pantalla de planes", pg.evaluate("view.screen") == "plans" and pg.locator(".pn-pc").count() >= 1)
    ok("puntos del semáforo en la tarjeta", pg.locator(".pn-pc .pn-dot").count() == 7)
    overflow("lista"); pg.screenshot(path=os.path.join(OUT, "planes_lista.png"), full_page=True)
    pg.click('[data-pa="open"]'); W()
    ok("ficha abierta", pg.evaluate("view.screen") == "plan" and "Cuatro Torres" in pg.inner_text("#app"))
    ok("rumbo calculado ~320°", any(f"{a}°" in pg.inner_text("#app") for a in range(312, 328)))
    overflow("ficha · plan")
    back(); ok("Atrás vuelve a planes", pg.evaluate("view.screen") == "plans")
    back(); ok("Atrás desde Planes (pestaña de Viajes) vuelve a portada", pg.evaluate("view.screen") == "portada")

    # --- Pestañas y semáforo ---
    pg.evaluate("go('plans')"); W(); pg.click('[data-pa="open"]'); W()
    for k in ["ses", "chk", "log", "plan"]:
        pg.click(f'[data-pa="tab"][data-k="{k}"]'); W(600); overflow("pestaña " + k)
        pg.screenshot(path=os.path.join(OUT, f"planes_{k}.png"), full_page=True)
    pg.click('[data-pa="tab"][data-k="chk"]'); W(600)
    ok("7 días en Comprobar", pg.locator(".pn-day").count() == 7)
    lv = pg.evaluate("[...document.querySelectorAll('.pn-day .pn-lv')].map(x=>x.className.split(' ').pop())")
    ok("hay verde, ámbar y rojo", {"ok", "mid", "bad"} <= set(lv), lv)
    ok("nieve solo en sesión con nieve", "Nieve en cumbres" in pg.inner_text("#app"))
    pg.locator('.pn-day').nth(2).locator('[data-pa="pick"]').click(); W()
    d2 = (TODAY + timedelta(days=2)).isoformat()
    ok("día elegido guardado", pg.evaluate("plNow().sessions[0].date") == d2 and pg.evaluate("plNow().sessions[0].status") == "planificada")
    pg.click('[data-pa="tab"][data-k="ses"]'); W()
    t = pg.inner_text(".pn-ses >> nth=0")
    ok("horarios calculados", "Sal de Casa" in t and "Ventana de disparo" in t, t[:200])
    leave = pg.evaluate("(()=>{ const p=plNow(), T=plTimes(p,p.sessions[0].date); return Math.round((T.anc-T.leave)/6e4); })()")
    ok("salida = luz − ventana − montar − andar (66 min)", leave == 66, leave)
    ok("dirección de la luz frontal en invierno", "Frontal" in t, t)
    # cambiar día con el campo de fecha
    d3 = (TODAY + timedelta(days=3)).isoformat()
    pg.fill('.pn-ses >> nth=0 >> input[type=date]', d3); pg.dispatch_event('.pn-ses >> nth=0 >> input[type=date]', "change"); W()
    ok("campo de fecha cambia el día", pg.evaluate("plNow().sessions[0].date") == d3)
    ok("estado visible", "Planificada" in pg.inner_text(".pn-ses >> nth=0"))
    # marcas antes de salir
    pg.click('[data-pa="tab"][data-k="chk"]'); W()
    pg.locator('[data-pa="tick"]').first.click(); W()
    ok("marca guardada en la sesión", pg.evaluate("plNow().sessions[0].ticks[0]") == 1)

    # --- Calendar (simulado) ---
    pg.click('[data-pa="tab"][data-k="ses"]'); W()
    href = pg.get_attribute('.pn-ses >> nth=0 >> a[data-pa="callink"]', "href")
    ok("enlace prellenado de Calendar", href.startswith("https://calendar.google.com/calendar/render?action=TEMPLATE") and "dates=" in href)
    pg.locator('.pn-ses >> nth=0 >> [data-pa="calsync"]').click(); W(900)
    meth = [(m, u.split("/v3")[1]) for m, u, _ in CAL]
    ok("crea calendario propio y evento", ("POST", "/calendars") in meth and any(m == "POST" and "/events" in u for m, u in meth), meth)
    ok("permiso mínimo calendar.app.created", any("calendar.app.created" in s for s in pg.evaluate("window.__scopes||[]")))
    ev = json.loads([d for m, u, d in CAL if m == "POST" and u.endswith("/events")][0])
    mins = sorted(o["minutes"] for o in ev["reminders"]["overrides"])
    ok("avisos: noche antes y 15 min", 15 in mins and len(mins) == 2 and mins[1] > 400, mins)
    ok("evento enlaza al modo campo", "#campo=pl_almodovar~inv" in ev["description"])
    ok("evento guardado en la sesión", pg.evaluate("plNow().sessions[0].cal") == "ev1" and "En Calendar" in pg.inner_text(".pn-ses >> nth=0"))
    pg.fill('.pn-ses >> nth=0 >> input[type=date]', d2); pg.dispatch_event('.pn-ses >> nth=0 >> input[type=date]', "change"); W(900)
    ok("cambiar el día mueve el evento", any(m == "PATCH" for m, _, _ in CAL))
    overflow("sesiones con Calendar")

    # --- Portada: próxima foto y enlace profundo ---
    pg.evaluate("go('portada')"); W(800)
    ok("tarjeta Próxima foto en portada", pg.locator(".pn-port").count() == 1)
    overflow("portada")
    pg.click(".pn-port"); W()
    ok("portada abre sesiones del plan", pg.evaluate("view.screen") == "plan" and pg.evaluate("view.ptab") == "ses")

    # --- Modo campo, GPS y fotos a resolución completa ---
    pg.locator('.pn-ses >> nth=0 >> [data-pa="campo"]').click(); W()
    ok("modo campo", pg.evaluate("view.screen") == "campo" and pg.locator(".pn-cd").count() == 1)
    pg.locator('[data-pa="rtick"]').first.click(); W()
    ok("regla marcada", pg.evaluate("plNow().sessions[0].ticks.r0") == 1)
    pg.click('[data-pa="fix"]'); W(900)
    ok("posición fijada", abs(pg.evaluate("plNow().ref.fix.lat") - 40.39612) < 1e-6 and pg.evaluate("plNow().spot.lat") == 40.39612)
    pg.evaluate("localStorage.setItem('equipoR7gd',JSON.stringify({email:'a@b.c',sv:2}))")
    big = png(1600, 1280); pth = os.path.join(OUT, "ref_horizonte.png"); open(pth, "wb").write(big)
    pg.click('[data-pa="phadd"][data-k="horizonte"]'); pg.set_input_files("#phfile", pth); W(1800)
    ph = pg.evaluate("plNow().ref.photos[0]")
    ok("foto añadida con miniatura", ph and ph["kind"] == "horizonte" and ph["thumb"].startswith("data:image/jpeg") and ph["w"] == 1600)
    ok("miniatura ligera (<60 KB)", len(ph["thumb"]) < 80000, len(ph["thumb"]))
    size = pg.evaluate(f"phGet('{ph['id']}').then(b=>b&&b.size)")
    ok("original guardado a resolución completa", size == len(big), (size, len(big)))
    ok("subida a Drive como archivo", pg.evaluate("plNow().ref.photos[0].drive") == "drv1" and any("/upload/drive/v3/files" in u for _, u in DRV))
    ok("la copia normal no lleva la foto completa", "data:image/png" not in pg.evaluate("backupJSON()"))
    overflow("modo campo"); pg.screenshot(path=os.path.join(OUT, "planes_campo.png"), full_page=True)
    pg.click(".pn-ph"); W(900)
    ok("visor a resolución completa", pg.evaluate("sheetState&&sheetState.kind") == "phview" and pg.evaluate("document.getElementById('phimg').src").startswith("blob:"))
    nat = pg.evaluate("document.getElementById('phimg').naturalWidth")
    ok("imagen completa en el visor", nat == 1600, nat)
    pg.click('[data-pa="phreal"]'); W()
    ok("tamaño real desplazable", pg.evaluate("document.getElementById('phv').scrollWidth>document.getElementById('phv').clientWidth"))
    back(); ok("Atrás cierra el visor", pg.evaluate("sheetState") is None and pg.evaluate("view.screen") == "campo")
    # exportar con fotos e importar
    dl_txt = pg.evaluate("""(async()=>{ let txt=null; const o=URL.createObjectURL; URL.createObjectURL=b=>{ b.text().then(t=>txt=t); return o.call(URL,b); };
       const ck=HTMLAnchorElement.prototype.click; HTMLAnchorElement.prototype.click=function(){}; await plExportPhotos(); await new Promise(r=>setTimeout(r,300));
       URL.createObjectURL=o; HTMLAnchorElement.prototype.click=ck; return txt; })()""")
    j = json.loads(dl_txt)
    ok("copia con fotos incluye la foto", ph["id"] in j.get("fotos", {}) and j["fotos"][ph["id"]].startswith("data:image/png"))
    pg.evaluate(f"phDel('{ph['id']}')"); W(200)
    pg.evaluate("importText(arguments[0])", dl_txt) if False else pg.evaluate("t=>importText(t)", dl_txt); W(1200)
    ok("importar restaura plan y foto", pg.evaluate(f"phGet('{ph['id']}').then(b=>b&&b.size)") == len(big) and pg.evaluate("S.plans.length") >= 1)
    # registro
    pg.evaluate("go('campo',{plan:'pl_almodovar',ses:'inv'})"); W()
    pg.click('button.big[data-pa="log"]'); W()
    pg.fill('[data-f="focal"]', "350 mm"); pg.fill('[data-f="n"]', "f/8"); pg.fill('[data-f="notes"]', "Encuadre horizontal definitivo")
    overflow("hoja de registro")
    pg.click('[data-pa="savelog"]'); W(800)
    ok("registro guarda y marca hecha", pg.evaluate("plNow().sessions[0].status") == "hecha" and pg.evaluate("plNow().sessions[0].log.focal") == "350 mm")
    ok("tras guardar va a Registro", pg.evaluate("view.screen") == "plan" and pg.evaluate("view.ptab") == "log" and "350 mm" in pg.inner_text("#app"))

    # --- Editar plan: borrador se conserva al elegir lugar ---
    pg.click('[data-pa="edit"]'); W()
    pg.fill('[data-f="name"]', "Almodóvar"); pg.fill('[data-f="walkMin"]', "45")
    overflow("hoja editar")
    pg.locator('[data-pa="pickpl"][data-field="ridge"]').click(); W()
    ok("hoja de lugar desde el plan", pg.evaluate("sheetState.kind") == "place")
    pg.click('[data-act="close"]'); W()
    ok("cancelar lugar vuelve a editar sin perder", pg.evaluate("sheetState&&sheetState.kind") == "pledit" and pg.input_value('[data-f="name"]') == "Almodóvar")
    pg.locator('[data-pa="pickpl"][data-field="ridge"]').click(); W()
    pg.locator('[data-pick]').first.click(); W()
    ok("lugar elegido vuelve al borrador", pg.evaluate("sheetState.kind") == "pledit" and pg.input_value('[data-f="walkMin"]') == "45")
    pg.locator('[data-pa="dset"][data-f2="light"][data-v="atardecer"]').click(); W()
    ok("chips no borran lo escrito", pg.input_value('[data-f="name"]') == "Almodóvar")
    pg.click('[data-pa="save"]'); W()
    ok("plan guardado", pg.evaluate("plNow().name") == "Almodóvar" and pg.evaluate("plNow().walkMin") == 45 and pg.evaluate("plNow().light") == "atardecer")
    back(); ok("Atrás desde la ficha tras editar", pg.evaluate("view.screen") in ("plans", "campo"))

    # --- Sesiones: añadir, editar ventana, borrar ---
    pg.evaluate("go('plan',{plan:'pl_almodovar',ptab:'ses'})"); W()
    n0 = pg.evaluate("plNow().sessions.length")
    pg.click('[data-pa="addses"]'); W(); pg.fill('[data-f="label"]', "Niebla")
    pg.select_option('[data-md="from"][data-part="d"]', "10"); pg.select_option('[data-md="from"][data-part="m"]', "11")
    pg.select_option('[data-md="to"][data-part="d"]', "31"); pg.select_option('[data-md="to"][data-part="m"]', "2")
    pg.click('[data-pa="saveses"]'); W()
    s = pg.evaluate("plNow().sessions.slice(-1)[0]")
    ok("sesión añadida con ventana que cruza el año", pg.evaluate("plNow().sessions.length") == n0+1 and s["from"] == "11-10" and s["to"] == "02-29", s)
    pg.locator(f'[data-pa="ses"][data-sid="{s["id"]}"]').click(); W()
    pg.once("dialog", lambda d: d.accept()); pg.click('[data-pa="delses"]'); W()
    ok("sesión borrada", pg.evaluate("plNow().sessions.length") == n0)

    # --- Nuevo plan con nombre muy largo ---
    pg.evaluate("go('plans')"); W(); pg.click('[data-pa="new"]'); W()
    pg.fill('[data-f="name"]', "Superlargonombredeplanquenocabeenningunapantallamovil " * 2)
    pg.locator('[data-pa="dset"][data-f2="kind"][data-v="unica"]').click(); W(); pg.click('[data-pa="create"]'); W()
    ok("plan nuevo creado", pg.evaluate("view.screen") == "plan" and pg.evaluate("plNow().sessions.length") == 1)
    ok("aviso para completarlo", pg.locator(".pn-hint").count() == 1)
    overflow("plan nuevo nombre largo")
    for k in ["ses", "chk", "log"]: pg.click(f'[data-pa="tab"][data-k="{k}"]'); W(500); overflow("plan nuevo · " + k)
    back(); W(); overflow("lista con nombre largo")
    # borrar plan nuevo con su evento
    pg.locator('.pn-pc').last.click(); W(); pg.click('[data-pa="edit"]'); W()
    pg.once("dialog", lambda d: d.accept()); pg.click('[data-pa="del"]'); W()
    ok("plan borrado", pg.evaluate("S.plans.length") == 1 and pg.evaluate("view.screen") == "plans")

    # --- Enlace profundo #campo= ---
    pg.evaluate("persist()"); pg.goto(APP + "#campo=pl_almodovar~pri"); W(900)
    ok("enlace del evento abre modo campo", pg.evaluate("view.screen") == "campo" and pg.evaluate("view.ses") == "pri")
    back(); ok("Atrás desde el enlace", pg.evaluate("view.screen") in ("plan", "portada"))
    # tema oscuro
    pg.evaluate("S.ui.night='on'; go('plan',{plan:'pl_almodovar',ptab:'ses'})"); W()
    pg.screenshot(path=os.path.join(OUT, "planes_oscuro.png"), full_page=True); overflow("modo oscuro")
    pg.evaluate("S.ui.night=undefined")
    # pantalla estrecha
    pg.set_viewport_size({"width": 320, "height": 640}); W()
    for k in ["plan", "ses", "chk", "log"]: pg.evaluate(f"view.ptab='{k}'; render()"); W(300); overflow("320 px · " + k)
    pg.evaluate("go('campo',{plan:'pl_almodovar',ses:'pri'})"); W(); overflow("320 px · campo")
    ok("sin errores", not errs, errs)
    print("\n".join(r for r in R if r.startswith("OK")))
    import sys; sys.exit(1 if any(r.startswith("FAIL") for r in R) else 0)
