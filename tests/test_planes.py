"""Planes de foto: lista, ficha con núcleo y bloques, crear rápido, cinco modos de cuándo, bloques (añadir, mover, quitar),
plantillas, pestañas que se adaptan, ruedas y carruseles, sesiones, semáforo, modo campo, fotos a resolución completa,
copia con fotos, Google Calendar (simulado), botón Atrás y desbordes de texto."""
import json, os, pathlib, tempfile, base64, struct, zlib
from datetime import date, timedelta
from urllib.parse import urlparse, parse_qs
from playwright.sync_api import sync_playwright
APP = pathlib.Path(os.environ.get("LPD_APP", pathlib.Path(__file__).resolve().parent.parent / "index.html")).resolve().as_uri()
OUT = os.environ.get("LPD_OUT", tempfile.gettempdir())
TODAY = __import__("datetime").datetime.now(__import__("zoneinfo").ZoneInfo("Europe/Madrid")).date()  # el día de Madrid, como el navegador de las pruebas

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
            const cs=getComputedStyle(el); if(cs.position==='fixed') return; if(el.closest('.pn-phv,.steps,.bags,.tcar,.whl-s,.wxh-strip,.chips,.lz-strip,#doflens,.dof-lens,.pn-mly')) return;
            if(r.right>vw+1||r.left<-1) out.push((el.className||el.tagName)+' '+Math.round(r.left)+'-'+Math.round(r.right));
            if(['B','SPAN','SMALL','DD','DT','P','LI','BUTTON','A','LABEL','DIV','H1','H3'].includes(el.tagName)&&el.scrollWidth>el.clientWidth+2&&cs.overflow==='visible'&&cs.textOverflow!=='ellipsis'&&el.children.length===0) out.push('txt '+(el.className||el.tagName)+': '+el.textContent.slice(0,30)); });
          return out.slice(0,6); }""")
        ok("sin desbordes · " + name, not bad, bad)
    back = lambda: (pg.go_back(), W(500))
    def wheel(k, v):
        pg.evaluate("""([k,v])=>{ const sc=document.querySelector(`[data-plw="${k}"]`), W=PLW[k], i=W.vals.findIndex(x=>String(x)===String(v)); if(i<0) throw new Error('sin valor '+v); sc.scrollLeft=i*parseFloat(sc.style.getPropertyValue('--iw')); sc.dispatchEvent(new Event('scroll')); }""", [k, v]); W(450)
    def pick_cal(sel, iso):
        pg.click(sel); W(250)
        y, m = int(iso[:4]), int(iso[5:7]) - 1
        if pg.evaluate("[calState.y,calState.m]") != [y, m]:
            pg.click('#calbg [data-ca="my"]'); W(150)
            while pg.evaluate("calState.y") < y: pg.click('#calbg [data-ca="yr"][data-v="1"]'); W(80)
            while pg.evaluate("calState.y") > y: pg.click('#calbg [data-ca="yr"][data-v="-1"]'); W(80)
            pg.click(f'#calbg [data-ca="mo"][data-v="{m}"]'); W(150)
        pg.click(f'#calbg [data-ca="day"][data-v="{iso}"]'); W(450)

    # --- Portada → Viajes → Planes con el selector, y botón Atrás ---
    ok("plan de la guía precargado", pg.evaluate("S.plans.some(p=>p.id==='pl_almodovar')"))
    ok("semilla sin dirección privada", pg.evaluate("plSeed().from.sub") == "")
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
        pg.click(f'.dock [data-pa="tab"][data-k="{k}"]'); W(600); overflow("pestaña " + k)
        pg.screenshot(path=os.path.join(OUT, f"planes_{k}.png"), full_page=True)
    pg.click('.dock [data-pa="tab"][data-k="chk"]'); W(600)
    ok("7 días en Comprobar", pg.locator(".pn-day").count() == 7)
    ok("botón de refresco en Previsión", pg.locator('.sec .lz-ref[data-pa="wxre"]').count() == 1)
    ok("visibilidad < 1 km en metros y < 10 km con decimal", pg.evaluate("""(()=>{ const p=plNow(), W=plWx(p), d=todayIn(p.spot.tz), T=plTimes(p,d), hr=hourOf(T.mid,p.spot.tz), dd=new Intl.DateTimeFormat('en-CA',{timeZone:p.spot.tz,year:'numeric',month:'2-digit',day:'2-digit'}).format(new Date(T.mid)), i=W.time.indexOf(dd+'T'+plPad(hr)+':00');
      const f=m=>{ const w2={...W,vis:W.vis.slice()}; w2.vis[i]=m; return plEval(p,p.sessions[0],d,w2).items.find(x=>x.k==='vis').v; };
      return [f(460),f(2900),f(8000),f(47580)].join('|'); })()""") == "460 m|2,9 km|8 km|48 km")
    pg.click('.sec .lz-ref[data-pa="wxre"]'); W(600)
    ok("refrescar previsión vuelve a cargar los 7 días", pg.locator(".pn-day").count() == 7)
    lv = pg.evaluate("[...document.querySelectorAll('.pn-day .pn-lv')].map(x=>x.className.split(' ').pop())")
    ok("hay verde, ámbar y rojo", {"ok", "mid", "bad"} <= set(lv), lv)
    ok("nieve solo en sesión con nieve", "Nieve en cumbres" in pg.inner_text("#app"))
    pg.locator('.pn-day').nth(2).locator('[data-pa="pick"]').click(); W()
    d2 = (TODAY + timedelta(days=2)).isoformat()
    ok("día elegido guardado", pg.evaluate("plNow().sessions[0].date") == d2 and pg.evaluate("plNow().sessions[0].status") == "planificada")
    pg.click('.dock [data-pa="tab"][data-k="ses"]'); W()
    t = pg.inner_text(".pn-ses >> nth=0")
    ok("horarios calculados", "Sal de Casa" in t and "Ventana de disparo" in t, t[:200])
    leave = pg.evaluate("(()=>{ const p=plNow(), T=plTimes(p,p.sessions[0].date); return Math.round((T.anc-T.leave)/6e4); })()")
    ok("salida = luz − ventana − montar − andar (66 min)", leave == 66, leave)
    ok("dirección de la luz frontal en invierno", "Frontal" in t, t)
    # cambiar día con el calendario propio
    d3 = (TODAY + timedelta(days=3)).isoformat()
    pick_cal('.pn-ses >> nth=0 >> [data-cal="single"]', d3)
    ok("campo de fecha cambia el día", pg.evaluate("plNow().sessions[0].date") == d3 and pg.locator("#calbg.open").count() == 0)
    ok("estado visible", "Planificada" in pg.inner_text(".pn-ses >> nth=0"))
    # marcas antes de salir
    pg.click('.dock [data-pa="tab"][data-k="plan"]'); W()
    pg.locator('.pn-blk[data-k="chk"] [data-pa="tick"]').first.click(); W()
    ok("marca guardada en la sesión", pg.evaluate("plNow().sessions[0].ticks[0]") == 1)

    # --- Calendar (simulado) ---
    pg.click('.dock [data-pa="tab"][data-k="ses"]'); W()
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
    pick_cal('.pn-ses >> nth=0 >> [data-cal="single"]', d2); W(500)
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
    ok("registro: ruedas con lo previsto en el plan", pg.inner_text("#plwv-lgf") == "325 mm" and pg.inner_text("#plwv-lgn") == "f/8" and pg.inner_text("#plwv-lgs") == "1/800", pg.inner_text(".sheet")[:300])
    wheel("lgf", "350 mm"); wheel("lgs", "1/1000"); pg.fill('[data-f="notes"]', "Encuadre horizontal definitivo")
    pg.click('[data-pa="dset"][data-f2="orient"][data-v="Horizontal"]'); W()
    ok("registro: formato con botones", pg.evaluate("sheetState.draft.orient") == "Horizontal" and pg.evaluate("sheetState.draft.focal") == "350 mm")
    overflow("hoja de registro")
    pg.click('[data-pa="savelog"]'); W(800)
    ok("registro guarda y marca hecha", pg.evaluate("plNow().sessions[0].status") == "hecha" and pg.evaluate("plNow().sessions[0].log.focal") == "350 mm" and pg.evaluate("plNow().sessions[0].log.s") == "1/1000" and pg.evaluate("plNow().sessions[0].log.n") == "f/8")
    ok("tras guardar va a Registro", pg.evaluate("view.screen") == "plan" and pg.evaluate("view.ptab") == "log" and "350 mm" in pg.inner_text("#app"))

    # --- Editar plan: equipo con el carrusel y las ruedas de Óptica ---
    pg.click('.dock [data-pa="tab"][data-k="plan"]'); W()
    pg.click('[data-pa="blk"][data-k="equipo"]'); W(700)
    ok("sin desplegables de equipo", pg.locator('.sheet select[data-f^="gear"]').count() == 0 and pg.locator('.sheet [data-f="gear.focal"],.sheet [data-f="params.n"]').count() == 0)
    ok("carrusel de cámaras y objetivos", pg.locator('.pn-car [data-pa="dbody"]').count() >= 1 and pg.locator('.pn-car [data-pa="dlens"]').count() >= 3)
    ok("objetivo del plan marcado", pg.locator('[data-pa="dlens"].on').get_attribute("data-id") == "rf100400")
    ok("ruedas con los valores del plan", pg.inner_text("#plwv-plf") == "325 mm" and pg.inner_text("#plwv-pln") == "f/8" and pg.inner_text("#plwv-pls") == "1/800" and pg.inner_text("#plwv-pli") == "ISO 200")
    overflow("hoja editar · equipo"); pg.evaluate("document.querySelector('.sheet').scrollTop=document.querySelector('.pn-car').offsetTop-60"); W()
    pg.locator('.sheet').screenshot(path=os.path.join(OUT, "planes_equipo.png"))
    wheel("plf", 400); W(300)
    ok("a 400 mm el diafragma empieza en f/8 (zoom f/5,6-8)", pg.evaluate("PLW.pln.vals[0]") == 8, pg.evaluate("PLW.pln.vals.slice(0,3)"))
    st = pg.evaluate("document.querySelector('.sheet').scrollTop")
    pg.locator('[data-pa="dlens"][data-id="s30"]').click(); W(600)
    ok("al elegir objetivo la hoja no salta arriba", abs(pg.evaluate("document.querySelector('.sheet').scrollTop") - st) < 5, (st, pg.evaluate("document.querySelector('.sheet').scrollTop")))
    ok("fijo: focal fija y f/1,4 disponible", pg.locator('.whl-fx .whl-v').first.inner_text() == "30 mm" and pg.evaluate("PLW.pln.vals[0]") == 1.4 and pg.evaluate("sheetState.draft.gear.f") == 30)
    pg.locator('[data-pa="dlens"][data-id="rf100400"]').click(); W(600)
    ok("vuelve al zoom con focal en rango", pg.evaluate("sheetState.draft.gear.f") == 100, pg.evaluate("sheetState.draft.gear.f"))
    wheel("plf", 300); wheel("pli", 400); wheel("pln", 8)
    pg.locator('[data-pa="dbody"]').first.click(); W(500)
    ok("tocar la cámara elegida la quita", pg.evaluate("sheetState.draft.gear.body") == "")
    pg.locator('[data-pa="dbody"]').first.click(); W(500)
    pg.click('[data-pa="save"]'); W(700)
    g = pg.evaluate("JSON.stringify([plNow().gear,plNow().params.N,plNow().params.S,plNow().params.I])")
    ok("guardar equipo y ajustes", pg.evaluate("plNow().gear.f") == 300 and pg.evaluate("plNow().params.I") == 400 and pg.evaluate("plNow().params.N") == 8 and pg.evaluate("plNow().params.S") == "1/800" and pg.evaluate("plNow().gear.body") == "r7", g)
    tx = pg.inner_text("#app"); ok("ficha muestra los ajustes y las notas", "300 mm" in tx and "f/8" in tx and "400" in tx and "300–350 mm" in tx)
    ok("texto del evento con los ajustes", "Focal: 300 mm" in pg.evaluate("calTxt(plNow(),plNow().sessions[1]).desc") and "ISO 400" in pg.evaluate("calTxt(plNow(),plNow().sessions[1]).desc"))
    pg.click('[data-pa="blk"][data-k="equipo"]'); W(600); pg.click('[data-pa="wclr"]'); W(500)
    ok("dejar sin fijar", pg.inner_text("#plwv-pln") == "Sin fijar" and pg.inner_text("#plwv-pli") == "Sin fijar")
    back(); ok("cerrar sin guardar no cambia el plan", pg.evaluate("plNow().params.N") == 8)
    pg.click('[data-pa="dof"]'); W(600)
    ok("Ver en Óptica lleva objetivo, focal y diafragma", pg.evaluate("[luz.dof.lens,luz.dof.f,luz.dof.n].join()") == "rf100400,300,8", pg.evaluate("[luz.dof.lens,luz.dof.f,luz.dof.n].join()"))
    back(); ok("Atrás desde Óptica vuelve al plan", pg.evaluate("view.screen") == "plan")
    m = pg.evaluate("""(()=>{ const p=plFix({id:'x1',name:'Viejo',gear:{body:'r7',lens:'s1018',focal:'16-24 mm'},params:{n:'f/11',s:'1/250 aprox',iso:'Auto',ev:'0'},sessions:[]}); return JSON.stringify([p.gear.f,p.params.N,p.params.S,p.params.I,p.params.note,'focal' in p.gear]); })()""")
    ok("planes de antes pasan a ruedas y lo demás a notas", json.loads(m) == [16, 11, "1/250", "Auto", "Focal: 16-24 mm\nVelocidad: 1/250 aprox", False], m)
    # --- Núcleo del plan: el borrador se conserva al elegir lugar; carrusel de luz y ruedas ---
    pg.click('[data-pa="core"] >> nth=0'); W()
    ok("hoja del núcleo", pg.evaluate("sheetState.kind") == "plcore")
    ok("luz en carrusel con horas del día", pg.locator('.pn-lcar [data-f2="light"]').count() == 10 and pg.locator('.pn-lcar small').count() >= 9)
    ok("sin campos de minutos en el núcleo", pg.locator('.sheet input[type=number]').count() == 0 and pg.locator('[data-plw="pwa"],[data-plw="pwb"],[data-plw="prb"]').count() == 3)
    ok("ventana con su valor (10 min antes)", pg.inner_text("#plwv-pwa") == "10 min antes" and pg.inner_text("#plwv-pwb") == "75 min después", pg.inner_text("#plwv-pwa"))
    pg.fill('[data-f="name"]', "Almodóvar")
    overflow("hoja núcleo")
    pg.locator('[data-pa="pickpl"][data-field="spot"]').click(); W()
    ok("hoja de lugar desde el plan", pg.evaluate("sheetState.kind") == "place")
    pg.click('[data-act="close"]'); W()
    ok("cancelar lugar vuelve al núcleo sin perder", pg.evaluate("sheetState&&sheetState.kind") == "plcore" and pg.input_value('[data-f="name"]') == "Almodóvar")
    pg.locator('[data-pa="dset"][data-f2="light"][data-v="atardecer"]').click(); W()
    ok("elegir luz no borra lo escrito", pg.input_value('[data-f="name"]') == "Almodóvar" and pg.locator('[data-f2="light"][data-v="atardecer"].on').count() == 1)
    wheel("pwa", -20); wheel("pwb", 90); wheel("prb", 30)
    pg.click('[data-pa="save"]'); W()
    ok("núcleo guardado", pg.evaluate("plNow().name") == "Almodóvar" and pg.evaluate("plNow().light") == "atardecer" and pg.evaluate("plNow().win.join()") == "-20,90" and pg.evaluate("plNow().rem.before") == 30, pg.evaluate("JSON.stringify([plNow().name,plNow().light,plNow().win,plNow().rem])"))
    pg.click('[data-pa="core"] >> nth=0'); W(); wheel("pwa", 60); wheel("pwb", 30); pg.click('[data-pa="save"]'); W()
    ok("ventana al revés se corrige", pg.evaluate("plNow().win.join()") == "60,65", pg.evaluate("plNow().win.join()"))
    pg.click('[data-pa="core"] >> nth=0'); W(); wheel("pwa", -10); wheel("pwb", 75); pg.locator('[data-pa="dset"][data-f2="light"][data-v="amanecer"]').click(); W(); pg.click('[data-pa="save"]'); W()
    # previsión: segundo punto y límites con ruedas
    pg.click('[data-pa="blk"][data-k="prev"]'); W()
    ok("límites con ruedas, sin campos", pg.locator('.sheet input[type=number]').count() == 0 and pg.locator('[data-plw="pth_vis"]').count() == 1)
    pg.locator('[data-pa="pickpl"][data-field="ridge"]').click(); W(); pg.locator('[data-pick]').first.click(); W()
    ok("lugar elegido vuelve al bloque", pg.evaluate("sheetState.kind") == "plblk" and pg.evaluate("sheetState.k") == "prev")
    wheel("pth_vis", 40); pg.click('[data-pa="save"]'); W()
    ok("límite guardado", pg.evaluate("plNow().thr.vis") == 40)
    # cómo llegar: minutos con ruedas
    pg.click('[data-pa="blk"][data-k="llegar"]'); W()
    ok("minutos con ruedas", pg.locator('.sheet input[type=number]').count() == 0 and pg.locator('[data-plw="pwk"],[data-plw="pst"]').count() == 2)
    wheel("pwk", 45); overflow("bloque cómo llegar"); pg.click('[data-pa="save"]'); W()
    ok("minutos a pie guardados", pg.evaluate("plNow().walkMin") == 45)
    back(); ok("Atrás desde la ficha tras editar", pg.evaluate("view.screen") in ("plans", "campo", "plan"))

    # --- Sesiones: añadir con ruedas de fecha, borrar ---
    pg.evaluate("go('plan',{plan:'pl_almodovar',ptab:'ses'})"); W()
    n0 = pg.evaluate("plNow().sessions.length")
    pg.click('[data-pa="addses"]'); W(); pg.fill('[data-f="label"]', "Niebla")
    ok("ventana de sesión sin desplegables", pg.locator('.sheet select').count() == 0 and pg.locator('[data-plw="pmd_from"],[data-plw="pmd_to"]').count() == 2)
    wheel("pmd_from", "11-10"); wheel("pmd_to", "02-29")
    ok("estado con botones", pg.locator('.sheet [data-f2="status"]').count() >= 3)
    overflow("hoja sesión")
    pg.click('[data-pa="saveses"]'); W()
    s = pg.evaluate("plNow().sessions.slice(-1)[0]")
    ok("sesión añadida con ventana que cruza el año", pg.evaluate("plNow().sessions.length") == n0+1 and s["from"] == "11-10" and s["to"] == "02-29" and "_md" not in s, s)
    pg.locator(f'[data-pa="ses"][data-sid="{s["id"]}"]').click(); W()
    ok("editar sesión muestra su ventana", pg.inner_text("#plwv-pmd_from") == "10 nov", pg.inner_text("#plwv-pmd_from"))
    pg.once("dialog", lambda d: d.accept()); pg.click('[data-pa="delses"]'); W()
    ok("sesión borrada", pg.evaluate("plNow().sessions.length") == n0)

    # --- Gestos: deslizar entre pestañas y entre Viajes y Planes ---
    def swipe(dx):
        pg.evaluate("""dx=>{ const y=400, x0=dx<0?300:60; const mk=(t,x)=>{ const tt=new Touch({identifier:1,target:document.querySelector('#app .pad')||document.body,clientX:x,clientY:y}); return new TouchEvent(t,{touches:t==='touchend'?[]:[tt],changedTouches:[tt],bubbles:true,cancelable:true}); };
          (document.querySelector('#app .pad')||document.body).dispatchEvent(mk('touchstart',x0)); document.dispatchEvent(mk('touchend',x0+dx)); }""", dx); W(400)
    pg.evaluate("go('plan',{plan:'pl_almodovar',ptab:'plan'})"); W()
    ok("pestañas en el menú inferior", pg.locator('.dock [data-pa="tab"]').count() == 4 and pg.locator('.pn-tabs').count() == 0)
    ok("resumen en el menú inferior", "salida" in pg.inner_text(".dock .live") and "hechas" in pg.inner_text(".dock .live"))
    swipe(-150); ok("deslizar a la izquierda pasa a Sesiones", pg.evaluate("view.ptab") == "ses")
    swipe(-150); swipe(-150); ok("deslizar hasta Registro", pg.evaluate("view.ptab") == "log")
    swipe(-150); ok("no pasa del último", pg.evaluate("view.ptab") == "log")
    swipe(150); ok("deslizar a la derecha vuelve", pg.evaluate("view.ptab") == "chk")
    pg.evaluate("go('home')"); W(); swipe(-150); ok("deslizar de Viajes a Planes", pg.evaluate("view.screen") == "plans")
    swipe(150); ok("y de Planes a Viajes", pg.evaluate("view.screen") == "home")
    ok("Viajes/Planes con pestañas de la app", pg.locator('.lz-tabs [data-pa="seg"]').count() == 2 and pg.locator('.pn-seg').count() == 0)

    # --- Crear rápido y los cinco modos de cuándo ---
    tom = (TODAY + timedelta(days=1)).isoformat()
    pg.evaluate("go('plans')"); W(); pg.click('[data-pa="new"]'); W(700)
    ok("Nuevo plan abre la hoja rápida", pg.evaluate("sheetState&&sheetState.kind") == "plquick")
    ok("tipo y modo en carrusel", pg.locator('.sheet [data-pa="qtype"]').count() == pg.evaluate("Object.keys(PL_TYPES).length") >= 14 and pg.locator('.sheet [data-pa="qmode"]').count() == 5)
    overflow("hoja crear rápido")
    pg.click('[data-pa="qtype"][data-k="estrellas"]'); W()
    ok("el tipo propone el modo (estrellas: dime qué día)", pg.locator('[data-pa="qmode"][data-k="buscar"].on').count() == 1 and pg.locator('.sheet .pn-sg button').count() == 4)
    pg.click('[data-pa="qtype"][data-k="paisaje"]'); W()
    ok("paisaje: un día con fecha", pg.locator('[data-pa="qmode"][data-k="dia"].on').count() == 1 and pg.evaluate("sheetState.draft.when.date") == tom and pg.locator('.sheet [data-cal="single"][data-path="when.date"]').count() == 1)
    pg.click('[data-pa="qcreate"]'); W(800)
    q = pg.evaluate("JSON.stringify([view.screen,plNow().when.mode,plNow().sessions.length,plNow().sessions[0].date,plNow().blocks,plTabs(plNow()).map(x=>x[0])])")
    ok("plan rápido: un día, una sesión, bloques del tipo", json.loads(q) == ["plan", "dia", 1, tom, ["sujeto", "mapa", "luz", "prev", "equipo", "llegar"], ["plan", "chk"]], q)
    ok("menú inferior con 2 pestañas", pg.locator('.dock [data-pa="tab"]').count() == 2)
    ok("tarjeta de sujeto presente", pg.locator('.pn-blk[data-k="sujeto"]').count() == 1)
    ok("sin tiempo de camino no inventa la salida", "Sal de" not in pg.inner_text(".pn-core") and "Toca el engranaje" in pg.inner_text('.pn-blk[data-k="llegar"]'))
    overflow("plan rápido"); pg.screenshot(path=os.path.join(OUT, "planes_rapido.png"), full_page=True)
    qid = pg.evaluate("plNow().id")
    def core_mode(k):
        pg.click('[data-pa="core"] >> nth=0'); W(); pg.click(f'[data-pa="cmode"][data-k="{k}"]'); W()
    core_mode("serie"); ok("serie: elegir sesiones", pg.locator('.sheet .pn-sg button').count() == 2); overflow("núcleo · serie")
    pg.click('[data-pa="save"]'); W()
    ok("serie: 3 sesiones y pestaña Sesiones", pg.evaluate("plNow().sessions.length") == 3 and "ses" in pg.evaluate("plTabs(plNow()).map(x=>x[0])"))
    core_mode("buscar"); pg.click('.sheet .pn-sg button:has-text("6 meses")'); W(); pg.click('[data-pa="save"]'); W()
    w = pg.evaluate("JSON.stringify([plNow().when.mode,plNow().when.months,plNow().when.to,plNow().sessions.length])")
    ok("dime qué día: plazo de 6 meses", json.loads(w)[:2] == ["buscar", 6] and json.loads(w)[2] == (TODAY + timedelta(days=182)).isoformat() and json.loads(w)[3] == 1, w)
    core_mode("fija"); pick_cal('.sheet [data-cal="single"][data-path="when.date"]', "2027-08-02"); pg.fill('[data-f="fixed"]', "19:45"); overflow("núcleo · hora fija"); pg.click('[data-pa="save"]'); W()
    ok("hora fija: luz a la hora y fecha", pg.evaluate("[plNow().light,plNow().fixed,plNow().sessions[0].date].join()") == "hora,19:45,2027-08-02")
    core_mode("idea"); pg.click('[data-pa="save"]'); W()
    ok("idea: sin sesiones", pg.evaluate("plNow().when.mode") == "idea" and pg.evaluate("plNow().sessions.length") == 0)
    ok("idea: una sola pestaña sin menú de pestañas", pg.locator('.dock [data-pa="tab"]').count() <= 2)
    pg.evaluate("go('plans')"); W(); ok("la idea sale en Ideas", "Ideas" in pg.inner_text("#app")); overflow("lista con ideas")
    pg.evaluate(f"go('plan',{{plan:'{qid}',ptab:'plan'}})"); W()
    core_mode("dia"); pick_cal('.sheet [data-cal="single"][data-path="when.date"]', tom)
    pg.locator('[data-pa="dset"][data-f2="light"][data-v="atardecer"]').click(); W(); pg.click('[data-pa="save"]'); W()
    ok("vuelve a un día", pg.evaluate("[plNow().when.mode,plNow().sessions.length,plNow().sessions[0].date,plNow().light].join()") == f"dia,1,{tom},atardecer")

    # --- Bloques: añadir, mover, quitar y volver a añadir sin perder datos ---
    pg.click('[data-pa="addblk"]'); W()
    ok("hoja añadir bloque", pg.evaluate("sheetState.kind") == "pladd" and pg.locator('[data-pa="addk"][data-k="comp"]').count() == 1 and pg.locator('[data-pa="addk"][data-k="sujeto"]').count() == 0)
    ok("añadir bloque sin iconos rotos", pg.evaluate("[...document.querySelectorAll('#sheet [data-pa=\"addk\"] svg')].every(s=>s.innerHTML!==P.clip)"))
    overflow("hoja añadir bloque")
    pg.click('[data-pa="addk"][data-k="comp"]'); W(700)
    ok("añadir abre el bloque", pg.evaluate("sheetState&&sheetState.kind") == "plblk" and pg.evaluate("sheetState.k") == "comp")
    pg.fill('[data-f="comp.txt"]', "Horizonte bajo"); pg.click('[data-pa="save"]'); W()
    ok("tarjeta de composición", pg.locator('.pn-blk[data-k="comp"]').count() == 1 and "Horizonte bajo" in pg.inner_text('.pn-blk[data-k="comp"]'))
    i0 = pg.evaluate("plNow().blocks.indexOf('comp')")
    pg.click('[data-pa="blk"][data-k="comp"]'); W(); pg.click('[data-pa="mvblk"][data-d="-1"]'); W()
    ok("subir bloque", pg.evaluate("plNow().blocks.indexOf('comp')") == i0-1 and pg.evaluate("sheetState.kind") == "plblk")
    back(); ok("Atrás cierra el bloque", pg.evaluate("sheetState") is None and pg.evaluate("view.screen") == "plan")
    order = pg.evaluate("[...document.querySelectorAll('.pn-blk')].map(e=>e.dataset.k)")
    ok("tarjetas en el orden de los bloques", order == pg.evaluate("plNow().blocks"), order)
    pg.click('[data-pa="blk"][data-k="comp"]'); W(); pg.click('[data-pa="rmblk"]'); W()
    ok("quitar bloque", pg.locator('.pn-blk[data-k="comp"]').count() == 0 and "comp" not in pg.evaluate("plNow().blocks"))
    pg.click('[data-pa="addblk"]'); W(); pg.click('[data-pa="addk"][data-k="comp"]'); W(); back()
    ok("volver a añadir conserva sus datos", "Horizonte bajo" in pg.inner_text('.pn-blk[data-k="comp"]'))
    pg.click('[data-pa="blk"][data-k="prev"]'); W(); pg.click('[data-pa="rmblk"]'); W()
    ok("sin previsión no hay pestaña Previsión", pg.evaluate("plTabs(plNow()).map(x=>x[0])") == ["plan"] and pg.locator('.dock [data-pa="tab"]').count() == 0)
    pg.click('[data-pa="blk"][data-k="sujeto"]'); W()
    ok("sujeto sin punto: rumbo con rueda", pg.locator('[data-plw="paz"]').count() == 1 and pg.locator('.sheet input[type=number]').count() == 0)
    pg.fill('[data-f="subject.name"]', "Faro"); wheel("paz", 270); overflow("bloque sujeto"); pg.click('[data-pa="save"]'); W()
    ok("rumbo guardado", pg.evaluate("plNow().subject.az") == 270 and "270°" in pg.inner_text('.pn-blk[data-k="sujeto"]'))

    # --- Plantillas propias ---
    pg.click('[data-pa="core"] >> nth=0'); W(); pg.click('[data-pa="tplsave"]'); W()
    ok("hoja guardar plantilla", pg.evaluate("sheetState.kind") == "pltpl")
    pg.fill('[data-f="name"]', "Mi atardecer"); pg.click('[data-pa="tplok"]'); W()
    ok("plantilla guardada sin sesiones", pg.evaluate("S.plTpl.length") == 1 and pg.evaluate("S.plTpl[0].data.sessions") is None and "comp" in pg.evaluate("S.plTpl[0].data.blocks"))
    pg.evaluate("go('plans')"); W()
    ok("botón de plantillas en la lista", pg.locator('[data-pa="tpls"]').count() == 1)
    pg.click('[data-pa="tpls"]'); W(); ok("hoja de plantillas", pg.evaluate("sheetState.kind") == "pltpls" and "Mi atardecer" in pg.inner_text(".sheet")); overflow("hoja plantillas"); back()
    pg.click('[data-pa="new"]'); W()
    ok("plantilla en el carrusel de tipos", pg.locator('[data-pa="qtype"][data-tpl]').count() == 1)
    pg.click('[data-pa="qtype"][data-tpl]'); W(); pg.click('[data-pa="qcreate"]'); W(800)
    ok("plan desde plantilla", pg.evaluate("plNow().blocks") == pg.evaluate("S.plTpl[0].data.blocks") and pg.evaluate("plNow().comp.txt") == "Horizonte bajo" and pg.evaluate("plNow().name") == "Mi atardecer", pg.evaluate("JSON.stringify([plNow().blocks,plNow().name])"))
    pg.click('[data-pa="core"] >> nth=0'); W(); pg.once("dialog", lambda d: d.accept()); pg.click('[data-pa="del"]'); W()
    pg.click('[data-pa="tpls"]'); W(); pg.once("dialog", lambda d: d.accept()); pg.click('[data-pa="tpldel"]'); W()
    ok("plantilla borrada", pg.evaluate("S.plTpl.length") == 0)
    back()
    pg.evaluate(f"go('plan',{{plan:'{qid}',ptab:'plan'}})"); W()
    pg.click('[data-pa="core"] >> nth=0'); W(); pg.once("dialog", lambda d: d.accept()); pg.click('[data-pa="del"]'); W()
    ok("plan rápido borrado", pg.evaluate("S.plans.length") == 1)

    # --- Migración de planes de antes ---
    m = pg.evaluate("""(()=>{ const a=plFix({id:'m1',name:'Viejo',type:'serie',spot:{name:'A',lat:40.4,lon:-3.6,tz:'Europe/Madrid'},subject:{name:'Torres'},chk:['vis'],sessions:[{label:'Invierno',from:'12-21',to:'03-20'},{label:'Verano',from:'06-21',to:'09-22'}],rules:['x']});
       const b=plFix({id:'m2',name:'Uno',type:'otra',spot:{name:'A',lat:40.4,lon:-3.6,tz:'Europe/Madrid'},chk:[],sessions:[{label:'S',from:'05-01',to:'05-01',date:'2027-05-01'}]});
       return JSON.stringify([a.when.mode,a.blocks,b.when.mode,b.when.date,b.blocks]); })()""")
    ok("planes de antes: modo y bloques deducidos", json.loads(m) == ["serie", ["sujeto", "luz", "prev", "comp", "refs", "reglas"], "dia", "2027-05-01", ["luz"]], m)

    # --- Asistente paso a paso (desde la hoja rápida), con Atrás entre pasos ---
    pg.evaluate("go('plans')"); W(); pg.click('[data-pa="new"]'); W()
    pg.click('[data-pa="qtype"][data-k="estrellas"]'); W(); pg.click('[data-pa="qwiz"]'); W()
    ok("asistente abierto en Dónde", pg.evaluate("view.screen") == "plwiz" and pg.evaluate("plw.step") == 1 and pg.evaluate("plw.type") == "estrellas")
    pg.fill('[data-w="name"]', "Superlargonombredeplanquenocabeenningunapantallamovil " * 2)
    pg.locator('[data-pa="pickpl"][data-field="spot"]').click(); W(); pg.locator('[data-pick]').first.click(); W()
    ok("lugar elegido sin perder el nombre", pg.input_value('[data-w="name"]').startswith("Superlargo") and pg.locator('[data-pa="wnext"]').is_enabled())
    ok("asistente: minutos con ruedas", pg.locator('#app input[type=number]').count() == 0 and pg.locator('#app [data-plw="pwk"]').count() == 1)
    wheel("pwk", 20); overflow("asistente · dónde")
    pg.click('[data-pa="wnext"]'); W()
    ok("asistente: luz en carrusel propuesta por el tipo", pg.locator('[data-pa="wset"][data-f="light"][data-v="noche"].on').count() == 1 and pg.locator('#app .pn-lcar').count() == 1)
    ok("asistente: plazo con botones", pg.locator('#app .pn-sg [data-pa="wset"][data-f="months"]').count() == 4)
    overflow("asistente · cuándo")
    pg.go_back(); W(); ok("Atrás vuelve al paso anterior", pg.evaluate("plw.step") == 1 and pg.input_value('[data-w="name"]').startswith("Superlargo"))
    pg.click('[data-pa="wnext"]'); W(); pg.click('[data-pa="wnext"]'); W()
    ok("condiciones propuestas", pg.evaluate("plw.chk.join(',')") == "clear,moon,gust,rain")
    pg.click('[data-pa="wchk"][data-k="snow"]'); W()
    ok("pide segundo punto si hay nieve", pg.locator('[data-pa="wnext"]').is_disabled())
    pg.click('[data-pa="wchk"][data-k="snow"]'); W(); overflow("asistente · condiciones")
    pg.click('[data-pa="wnext"]'); W()
    NB = pg.evaluate("Object.keys(PL_BLK).length"); ok("último paso: bloques", pg.locator('[data-pa="wblk"]').count() == NB and NB == 25, NB)
    pg.click('[data-pa="wblk"][data-k="sujeto"]'); W()
    ok("marcar un bloque no cambia de paso", pg.locator('[data-pa="wblk"]').count() == NB and pg.locator('[data-pa="wblk"][data-k="sujeto"].on').count() == 1)
    overflow("asistente · bloques")
    pg.click('[data-pa="wnext"]'); W()
    ok("plan creado", pg.evaluate("view.screen") == "plan" and pg.evaluate("plNow().type") == "estrellas" and pg.evaluate("plNow().walkMin") == 20 and pg.evaluate("plNow().when.mode") == "buscar" and "sujeto" in pg.evaluate("plNow().blocks"))
    ok("título largo en dos líneas", pg.locator('.bar h1.pn-h1').count() == 1)
    overflow("plan nuevo nombre largo")
    for k in pg.evaluate("plTabs(plNow()).map(x=>x[0])"):
        pg.click(f'.dock [data-pa="tab"][data-k="{k}"]'); W(500); overflow("plan nuevo · " + k)
    ok("horario de noche calculado", pg.evaluate("plTimes(plNow(),todayIn('Europe/Madrid'))!=null"))
    pg.click('.dock [data-pa="tab"][data-k="chk"]'); W(700)
    t = pg.inner_text("#app")
    ok("previsión con luna y nubes", "Luna" in t and "Nubes" in t and "Visibilidad" not in t, t[:300])
    back(); ok("Atrás desde el plan creado va a la lista, no al asistente", pg.evaluate("view.screen") == "plans")
    overflow("lista con nombre largo")
    # luna saliendo: alineación con el sujeto
    x = pg.evaluate("""(()=>{ const p=plFix(plBlank({type:'luna',spot:{name:'A',lat:40.39,lon:-3.59,tz:'Europe/Madrid'},subject:{name:'Torres',lat:40.4775,lon:-3.688},chk:['fullmoon','low']})); p.light='lunasale';
       for(let i=0;i<30;i++){ const d=addDays(todayIn('Europe/Madrid'),i), T=plTimes(p,d); if(T){ const D=plDir(p,T); return D.t+' | '+D.s; } } return ''; })()""")
    ok("luna saliendo: rumbo frente al sujeto", "Luna a" in x and "sujeto a" in x and "iluminada" in x, x)
    y = pg.evaluate("""(()=>{ const p=plFix(plBlank({type:'otra',spot:{name:'A',lat:40.39,lon:-3.59,tz:'Europe/Madrid'}})); p.light='hora'; p.fixed='10:30'; const T=plTimes(p,'2027-03-10'); return hhmm(T.anc,'Europe/Madrid'); })()""")
    ok("hora fija", y == "10:30", y)
    # condición nueva añade su límite; borrar el plan nuevo
    pg.locator('.pn-pc').last.click(); W(); pg.click('[data-pa="blk"][data-k="prev"]'); W()
    pg.locator('[data-pa="dchk"][data-k="vis"]').click(); W()
    ok("activar condición añade su rueda de límite", pg.locator('[data-plw="pth_vis"]').count() == 1)
    back(); pg.click('[data-pa="core"] >> nth=0'); W()
    pg.once("dialog", lambda d: d.accept()); pg.click('[data-pa="del"]'); W()
    ok("plan borrado", pg.evaluate("S.plans.length") == 1 and pg.evaluate("view.screen") == "plans")

    # --- Todas las hojas de bloque del plan de la guía: sin desbordes y Atrás las cierra ---
    pg.evaluate("go('plan',{plan:'pl_almodovar',ptab:'plan'})"); W()
    for k in pg.evaluate("plNow().blocks"):
        pg.click(f'[data-pa="blk"][data-k="{k}"]'); W(600); overflow("bloque " + k)
        back(); ok("Atrás cierra el bloque " + k, pg.evaluate("sheetState") is None and pg.evaluate("view.screen") == "plan")
    pg.click('[data-pa="addblk"]'); W(); ok("solo ofrece los bloques que faltan", pg.locator('[data-pa="addk"]').count() == pg.evaluate("Object.keys(PL_BLK).length-plNow().blocks.length"), (pg.locator('[data-pa="addk"]').count(), pg.evaluate("plNow().blocks"))); back()
    # idea con previsión: los días no salen apagados y permiten elegir fecha
    pg.evaluate("(()=>{ const p=plFix(plBlank({type:'niebla',name:'Idea test',spot:{name:'M',lat:40.4,lon:-3.7,tz:'Europe/Madrid'},mode:'idea'})); S.plans.push(p); persist(); go('plan',{plan:p.id,ptab:'chk'}); })()"); W(700)
    ok("idea en previsión: tarjetas activas y botón elegir día", pg.locator('.pn-day.off').count() == 0 and pg.locator('[data-pa="ideapick"]').count() >= 1)
    pg.locator('[data-pa="ideapick"]').first.click(); W(500)
    ok("elegir día en idea la pasa a un día", pg.evaluate("plNow().when.mode") == "dia" and pg.evaluate("plNow().sessions.length") == 1)
    pg.evaluate("(()=>{ S.plans=S.plans.filter(x=>x.id!==plNow().id); persist(); go('plan',{plan:'pl_almodovar',ptab:'plan'}); })()"); W(400)

    # --- Enlace profundo #campo= ---
    pg.evaluate("persist()"); pg.goto(APP + "#campo=pl_almodovar~pri"); W(900)
    ok("enlace del evento abre modo campo", pg.evaluate("view.screen") == "campo" and pg.evaluate("view.ses") == "pri")
    back(); ok("Atrás desde el enlace sale del modo campo", pg.evaluate("view.screen") != "campo")
    # tema oscuro
    pg.evaluate("S.ui.night='on'; go('plan',{plan:'pl_almodovar',ptab:'ses'})"); W()
    pg.screenshot(path=os.path.join(OUT, "planes_oscuro.png"), full_page=True); overflow("modo oscuro")
    pg.evaluate("view.ptab='plan'; render()"); W(); overflow("modo oscuro · plan")
    pg.click('[data-pa="core"] >> nth=0'); W(); overflow("modo oscuro · núcleo"); back()
    pg.evaluate("S.ui.night=undefined")
    # pantalla estrecha
    pg.set_viewport_size({"width": 320, "height": 640}); W()
    for k in ["plan", "ses", "chk", "log"]: pg.evaluate(f"view.ptab='{k}'; render()"); W(300); overflow("320 px · " + k)
    pg.evaluate("view.ptab='plan'; render()"); W()
    pg.click('[data-pa="core"] >> nth=0'); W(); overflow("320 px · núcleo"); back()
    for k in ["sujeto", "luz", "prev", "equipo", "llegar"]:
        pg.click(f'[data-pa="blk"][data-k="{k}"]'); W(500); overflow("320 px · bloque " + k); back()
    pg.evaluate("go('plans')"); W(); pg.click('[data-pa="new"]'); W(); overflow("320 px · crear rápido"); back()
    pg.evaluate("go('campo',{plan:'pl_almodovar',ses:'pri'})"); W(); overflow("320 px · campo")
    ok("sin errores", not errs, errs)
    print("\n".join(r for r in R if r.startswith("OK")))
    import sys; sys.exit(1 if any(r.startswith("FAIL") for r in R) else 0)
