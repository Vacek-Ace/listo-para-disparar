"""Planes de foto, fase 4: eclipses y lluvias de estrellas, mapa de luz, calendario de oportunidades, ruta con paradas,
calculadoras (timelapse, estelas, sombras), auroras, KMZ, compartir plan, encuadre con la cámara, Atrás y desbordes."""
import ast, base64, io, json, os, pathlib, re, tempfile, zipfile
from datetime import date, timedelta, datetime, timezone
from urllib.parse import urlparse, parse_qs
from playwright.sync_api import sync_playwright
HERE = pathlib.Path(__file__).resolve().parent
APP = pathlib.Path(os.environ.get("LPD_APP", HERE.parent / "index.html")).resolve().as_uri()
OUT = os.environ.get("LPD_OUT", tempfile.gettempdir())
TODAY = __import__("datetime").datetime.now(__import__("zoneinfo").ZoneInfo("Europe/Madrid")).date()  # el día de Madrid, como el navegador de las pruebas
FOTOS = ast.literal_eval(re.search(r"^FOTOS = (\{.*?\})\n", (HERE / "test_planes3.py").read_text(encoding="utf-8"), re.M | re.S).group(1))
TMP = tempfile.mkdtemp()
def foto(n):
    p = os.path.join(TMP, n + ".jpg"); open(p, "wb").write(base64.b64decode(FOTOS[n])); return p
PNG = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==")
TILES = {"osm": 0, "topo": 0}
def tile(kind):
    def f(route):
        TILES[kind] += 1; route.fulfill(status=200, content_type="image/png", body=PNG)
    return f

def wx(route):
    q = parse_qs(urlparse(route.request.url).query)
    if "daily" in q and "hourly" not in q:
        return route.fulfill(status=200, content_type="application/json", body=json.dumps({"timezone": "Europe/Madrid"}))
    hv = q.get("hourly", [""])[0].split(",")
    d0 = TODAY - timedelta(days=1); times = [f"{(d0+timedelta(days=d)).isoformat()}T{h:02d}:00" for d in range(8) for h in range(24)]
    n = len(times); H = {"time": times}
    for k in hv:
        if k == "visibility": H[k] = [60000]*n
        elif k == "weather_code": H[k] = [1]*n
        elif k == "cape": H[k] = [20]*n
        else: H[k] = [5]*n
    route.fulfill(status=200, content_type="application/json", body=json.dumps({"hourly": H}))

KP = {"fail": False}
def kp(route):
    if KP["fail"]: return route.fulfill(status=503, body="no")
    t0 = datetime(TODAY.year, TODAY.month, TODAY.day, tzinfo=timezone.utc) - timedelta(days=1)
    rows = [{"time_tag": (t0 + timedelta(hours=3*i)).strftime("%Y-%m-%dT%H:%M:%S"), "kp": [2, 3, 4.33, 5.67, 6.33, 3][i % 6], "observed": "observed" if i < 9 else "predicted", "noaa_scale": None} for i in range(32)]
    route.fulfill(status=200, content_type="application/json", body=json.dumps(rows))

R = []
def ok(n, c, x=""):
    R.append(("OK " if c else "FAIL") + " " + n + (" · " + str(x) if not c else ""))
    if not c: print(R[-1], flush=True)

with sync_playwright() as p:
    b = p.chromium.launch(args=["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"])
    ctx = b.new_context(viewport={"width": 360, "height": 780}, locale="es-ES", timezone_id="Europe/Madrid", permissions=["camera"], accept_downloads=True)
    pg = ctx.new_page(); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.on("dialog", lambda d: d.accept())
    ctx.route("**/api.open-meteo.com/v1/forecast**", wx)
    ctx.route("**/api.open-meteo.com/v1/elevation**", lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps({"elevation": [690, 700]})))
    for u in ["geocoding-api", "archive-api", "marine-api"]: ctx.route(f"**/{u}.open-meteo.com/**", lambda r: r.abort())
    ctx.route("**/tile.openstreetmap.org/**", tile("osm"))
    ctx.route("**/*.tile.opentopomap.org/**", tile("topo"))
    ctx.route("**/services.swpc.noaa.gov/**", kp)
    pg.goto(APP); pg.wait_for_timeout(700)
    W = lambda ms=450: pg.wait_for_timeout(ms)
    def overflow(name):
        bad = pg.evaluate("""()=>{ const vw=document.documentElement.clientWidth, out=[];
          if(document.documentElement.scrollWidth>vw+1) out.push('page '+document.documentElement.scrollWidth);
          document.querySelectorAll('#app *, #sheet *').forEach(el=>{ const r=el.getBoundingClientRect(); if(!r.width||!r.height) return;
            const cs=getComputedStyle(el); if(cs.position==='fixed') return; if(el.closest('.whl-s,.chips,.dof-lens,svg,.pn-mly')) return;
            if(r.right>vw+1||r.left<-1) out.push((el.className&&el.className.baseVal!==undefined?el.className.baseVal:el.className||el.tagName)+' '+Math.round(r.left)+'-'+Math.round(r.right));
            if(['B','SPAN','SMALL','DD','DT','P','LI','BUTTON','A','LABEL','DIV','H1','H3'].includes(el.tagName)&&el.scrollWidth>el.clientWidth+2&&cs.overflow==='visible'&&cs.textOverflow!=='ellipsis'&&el.children.length===0) out.push('txt '+(el.className||el.tagName)+' '+el.textContent.slice(0,30));
            if(el.tagName==='BUTTON'&&cs.textOverflow==='ellipsis'&&el.scrollWidth>el.clientWidth+1) out.push('corta '+el.textContent.slice(0,30)); });
          return out.slice(0,6); }""")
        ok("sin desbordes · " + name, not bad, bad)
    back = lambda: (pg.go_back(), W(600))
    def wheel(k, v):
        pg.evaluate("""([k,v])=>{ const sc=document.querySelector(`[data-plw="${k}"]`), W=PLW[k], i=W.vals.findIndex(x=>String(x)===String(v)); if(i<0) throw new Error('sin valor '+v); sc.scrollLeft=i*parseFloat(sc.style.getPropertyValue('--iw')); sc.dispatchEvent(new Event('scroll')); }""", [k, v]); W(450)
    def blk(k): pg.click(f'[data-pa="blk"][data-k="{k}"]'); W(600)
    def save(): pg.click('[data-pa="save"]'); W(600)
    def addb(k): pg.click('[data-pa="addblk"]'); W(); pg.click(f'[data-pa="addk"][data-k="{k}"]'); W(700)
    def quick(k, spot):
        pg.evaluate("go('plans')"); W(); pg.click('[data-pa="new"]'); W(600)
        pg.click(f'[data-pa="qtype"][data-k="{k}"]'); W(); pg.click('[data-pa="qcreate"]'); W(800)
        if spot: pg.evaluate(f"(()=>{{ const p=plNow(); p.spot={spot}; plFix(p); persist(); render(); }})()"); W(700)
        return pg.evaluate("plNow().id")
    SP = "{name:'Cerro de prueba',sub:'Madrid',lat:40.40,lon:-3.60,tz:'Europe/Madrid'}"
    CEST = lambda hms: int(datetime.fromisoformat(f"2027-08-02T{hms}+02:00").timestamp() * 1000)

    # --- Eclipses de sol: contactos contra NASA (Cádiz total, Madrid parcial) ---
    c = pg.evaluate("plSolEcl(PL_SECL.find(e=>e.id==='2027-08-02'),36.529,-6.292,0)")
    ok("Cádiz: eclipse total el 2 ago 2027", c and c["type"] == "total", c and c["type"])
    for k, ref in [("c1", "09:40:45"), ("c2", "10:45:25"), ("max", "10:46:52"), ("c3", "10:48:19"), ("c4", "11:59:36")]:
        ok(f"Cádiz {k} a menos de 12 s de NASA", abs(c[k] - CEST(ref)) <= 12000, (c[k] - CEST(ref)) / 1000)
    ok("Cádiz: totalidad de unos 2 min 54 s", 168 <= c["dur"] <= 178, c["dur"])
    ok("Cádiz: magnitud 1,007 y sol a 37,5°", abs(c["mag"] - 1.007) < 0.003 and abs(c["maxA"]["alt"] - 37.5) < 0.6, (c["mag"], c["maxA"]["alt"]))
    m = pg.evaluate("plSolEcl(PL_SECL.find(e=>e.id==='2027-08-02'),40.4168,-3.7038,0)")
    ok("Madrid: parcial con magnitud 0,879", m["type"] == "parcial" and abs(m["mag"] - 0.879) < 0.004, (m["type"], m["mag"]))
    ok("Madrid: oscurecimiento del 86 %", abs(m["obs"] - 0.863) < 0.01, m["obs"])
    for k, ref in [("c1", "09:45:29"), ("max", "10:51:16"), ("c4", "12:02:45")]:
        ok(f"Madrid {k} a menos de 12 s de NASA", abs(m[k] - CEST(ref)) <= 12000, (m[k] - CEST(ref)) / 1000)
    ok("Madrid: sol a 39,8° en el máximo", abs(m["maxA"]["alt"] - 39.8) < 0.6, m["maxA"]["alt"])
    ok("anular de 2028 desde Madrid, al ponerse el sol", pg.evaluate("(()=>{ const r=plSolEcl(PL_SECL.find(e=>e.id==='2028-01-26'),40.4168,-3.7038,0); return r.type==='parcial'&&r.vmag>0.85&&r.maxA.alt>0&&r.maxA.alt<8; })()"))
    ok("eclipse que no se ve desde Madrid", pg.evaluate("plSolEcl(PL_SECL.find(e=>e.id==='2027-02-06'),40.4168,-3.7038,0)") is None)
    le = pg.evaluate("plLunEcl(PL_LECL.find(e=>e.id==='2028-12-31'),40.4168,-3.7038)")
    ok("eclipse total de luna de 2028: sale eclipsada en Madrid", le["vis"] and le["c"]["U3"]["alt"] > 0 and le["c"]["U1"]["alt"] < 0, le["c"])
    # --- Lluvias de estrellas por longitud solar ---
    pk = lambda sid, y: pg.evaluate(f"plMetPeak(PL_MET.find(s=>s.id==='{sid}'),{y})")
    ut = lambda s: int(datetime.fromisoformat(s + "+00:00").timestamp() * 1000)
    ok("Perseidas 2027: 13 ago hacia las 8–10 UT", abs(pk("per", 2027) - ut("2027-08-13T09:00")) < 2 * 3600e3, datetime.fromtimestamp(pk("per", 2027) / 1000, timezone.utc))
    ok("Gemínidas 2027: 14 dic hacia las 20 UT", abs(pk("gem", 2027) - ut("2027-12-14T20:00")) < 3600e3)
    ok("Cuadrántidas 2027: 4 ene a las 03:25 UT", abs(pk("qua", 2027) - ut("2027-01-04T03:25")) < 1800e3)
    ok("Líridas 2027: 23 abr a las 01:40 UT", abs(pk("lyr", 2027) - ut("2027-04-23T01:40")) < 1800e3)
    ev = pg.evaluate(f"plSkyEvents({{name:'Madrid',lat:40.4168,lon:-3.7038,tz:'Europe/Madrid'}},todayIn('Europe/Madrid'),addDays(todayIn('Europe/Madrid'),800)).map(x=>x.id)")
    ok("eventos del cielo desde Madrid en dos años", all(x in ev for x in ["sol:2027-08-02", "sol:2028-01-26", "luna:2028-12-31"]) and any(x.startswith("lluvia:per:") for x in ev), ev)
    ok("eventos ordenados por fecha", pg.evaluate(f"(()=>{{ const L=plSkyEvents({{lat:40.4,lon:-3.7,tz:'Europe/Madrid'}},todayIn('Europe/Madrid'),addDays(todayIn('Europe/Madrid'),730)); return L.every((x,i)=>!i||L[i-1].t<=x.t); }})()"))
    nt = pg.evaluate("(()=>{ const x=plSkyOne('lluvia:per:2027',{lat:40.4,lon:-3.7,tz:'Europe/Madrid'}); return {d:x.d,alt:x.r.N.best.alt,hr:x.r.N.best.hr,h:+hhmm(x.t,'Europe/Madrid').slice(0,2)}; })()")
    ok("Perseidas: la noche del 12 al 13 y de madrugada", nt["d"] == "2027-08-12" and nt["alt"] > 40 and 1 <= nt["h"] <= 6, nt)

    # --- Kp: los dos formatos de NOAA y latitud geomagnética ---
    ok("Kp formato antiguo con cabecera", pg.evaluate("plKpParse([['time_tag','kp','observed','noaa_scale'],['2026-12-17 00:00:00','4.33','observed',null]])[0].kp") == 4.33)
    ok("Kp formato nuevo con objetos", pg.evaluate("(()=>{ const r=plKpParse([{time_tag:'2026-12-17T03:00:00',kp:5.67,observed:'predicted'}]); return r[0].t===Date.UTC(2026,11,17,3)&&r[0].kp===5.67; })()"))
    ok("notación de Kp con tercios", pg.evaluate("[plKpTxt(4.33),plKpTxt(4.67),plKpTxt(5)].join()") == "4+,5−,5")
    mg = pg.evaluate("plKpNeed({lat:40.4168,lon:-3.7038})")
    ok("Madrid: latitud geomagnética de unos 43° y Kp 9 al límite", 41 < mg["m"] < 45.5 and mg["hor"] > 8.5, mg)
    ok("Tromsø: aurora con Kp bajo", pg.evaluate("plKpNeed({lat:69.65,lon:18.96}).hor") < 1)
    # --- Cálculos sueltos ---
    ok("NPF con la R7 a 14 mm f/2,8 ≈ 14 s", abs(pg.evaluate("plNpf(14,2.8,22.5/6960*1000)") - 13.9) < 0.4)
    ok("CRC32 estándar", pg.evaluate("plCrc32(new TextEncoder().encode('123456789'))") == 0xCBF43926)

    # --- La semilla trae el mapa de luz ---
    pg.evaluate("go('plan',{plan:'pl_almodovar',ptab:'plan'})"); W(900)
    ok("la serie del Almodóvar lleva Mapa de luz tras el sujeto", pg.evaluate("S.plans.find(p=>p.id==='pl_almodovar').blocks.slice(0,2).join()") == "sujeto,mapa")
    ok("la migración no se repite", pg.evaluate("S.planM4") == 1)
    card = pg.locator('.pn-blk[data-k="mapa"]')
    ok("la ficha dibuja el mapa con el punto y el sujeto", card.locator(".spm").count() == 1 and card.locator(".sjm").count() == 1 and card.locator(".fan").count() == 1)
    ok("la ficha pide teselas de OpenStreetMap", TILES["osm"] > 0 and card.locator(".pn-mly img").count() > 0)
    ok("atribución de OpenStreetMap visible", "OpenStreetMap" in card.inner_text() and card.locator('.pn-mat a[href="https://www.openstreetmap.org/copyright"]').count() == 1)
    ok("encuadre de 325 mm en la R7 (unos 4°)", abs(pg.evaluate("plFovOf(plNow()).deg") - 3.96) < 0.1)
    overflow("semilla con mapa")
    card.locator('.pn-acts [data-pa="map"]').click(); W(1200)
    ok("abre el mapa de luz", pg.evaluate("view.screen") == "plmap" and pg.locator(".pn-map.pn-mlive").count() == 1)
    ok("el mapa encaja punto y sujeto", pg.evaluate("(()=>{ const el=document.querySelector('.pn-map.pn-mlive'), r=el.getBoundingClientRect(); return [...el.querySelectorAll('.spm,.sjm')].every(g=>{ const b=g.getBoundingClientRect(); return b.left>=r.left&&b.right<=r.right&&b.top>=r.top&&b.bottom<=r.bottom; }); })()"))
    ok("líneas de salida y puesta del sol y la luna", pg.locator(".pn-map.pn-mlive line.rs.sun").count() == 2 and pg.locator(".pn-map.pn-mlive line.rs.moon").count() >= 1)
    leg = pg.inner_text(".pn-mleg")
    ok("leyenda con horas y rumbos", "Sol: sale" in leg and "Luna: sale" in leg and "Sujeto: rumbo 320°" in leg, leg[:200])
    overflow("mapa de luz")
    # cursor de la línea del día mueve las líneas del sol
    d0 = pg.evaluate("view.mdate||plDayRef(plNow())")
    pg.evaluate(f"(()=>{{ const p=plNow(), m0=plM0('{d0}',p.spot.tz); plCurT[p.id+'|{d0}']=m0+13*36e5; }})()")
    box = pg.evaluate("(()=>{ const e=document.querySelector('.pn-tlcard .pn-tls'); e.scrollIntoView({block:'center'}); const r=e.getBoundingClientRect(); return {x:r.left,y:r.top,width:r.width,height:r.height}; })()"); W(200)
    pg.mouse.click(box["x"] + box["width"] * (6 + 288 * 13 / 24) / 300, box["y"] + box["height"] / 2); W(300)
    ok("a mediodía la línea continua del sol aparece", pg.locator(".pn-mcur line.sun.cur").count() == 1 and "Sol " in pg.text_content(".pn-mcur"))
    az = pg.evaluate(f"(()=>{{ const p=plNow(), t=plCurT[p.id+'|{d0}']; return Math.round(plSunApp(t,p.spot.lat,p.spot.lon).az); }})()")
    ok("la línea del sol sale hacia el sur", 150 < az < 215, az)
    pg.click('[data-pa="mday"][data-v="1"]'); W(700)
    ok("el día siguiente cambia la fecha del mapa", pg.evaluate("view.mdate") == pg.evaluate(f"addDays('{d0}',1)"))
    # zoom y capas
    z0 = pg.evaluate("document.querySelector('.pn-map.pn-mlive')._m.z")
    pg.click('[data-pa="mz"][data-v="1"]'); W(400)
    ok("el botón + acerca y se guarda", pg.evaluate("document.querySelector('.pn-map.pn-mlive')._m.z") == z0 + 1 and pg.evaluate("plNow().map.z") == z0 + 1)
    pg.click('[data-pa="mlayer"][data-k="topo"]'); W(900)
    ok("capa de relieve con OpenTopoMap y su atribución", TILES["topo"] > 0 and "OpenTopoMap" in pg.inner_text(".pn-mat") and pg.evaluate("plNow().map.layer") == "topo")
    pg.click('[data-pa="mlayer"][data-k="osm"]'); W(700)
    # arrastrar mueve el mapa
    la0 = pg.evaluate("plNow().map.lat")
    mb = pg.locator(".pn-map.pn-mlive").bounding_box(); cx, cy = mb["x"] + mb["width"] / 2, mb["y"] + mb["height"] / 2
    pg.mouse.move(cx, cy); pg.mouse.down(); pg.mouse.move(cx + 20, cy + 60, steps=6); pg.mouse.up(); W(400)
    ok("arrastrar mueve el mapa hacia el sur", pg.evaluate("plNow().map.lat") > la0)
    zz = pg.evaluate("plNow().map.z"); pg.mouse.move(cx, cy); pg.mouse.wheel(0, -300); W(400)
    ok("la rueda acerca", pg.evaluate("plNow().map.z") == zz + 1)
    pg.click('[data-pa="mfit"]'); W(400)
    # poner el sujeto tocando el mapa
    sj0 = pg.evaluate("[plNow().subject.lat,plNow().subject.lon]")
    pg.click('[data-pa="mmode"][data-k="subj"]'); W(500)
    mb = pg.locator(".pn-map.pn-mlive").bounding_box(); pg.mouse.click(mb["x"] + mb["width"] * 0.3, mb["y"] + mb["height"] * 0.3); W(800)
    sj1 = pg.evaluate("[plNow().subject.lat,plNow().subject.lon]")
    ok("tocar en modo Sujeto lo coloca allí", sj1 != sj0 and sj1[0] > pg.evaluate("plNow().spot.lat"), (sj0, sj1))
    ok("el nombre del sujeto se conserva", pg.evaluate("plNow().subject.name") == "Cuatro Torres + Caleido")
    pg.evaluate(f"(()=>{{ const p=plNow(); p.subject={{...p.subject,lat:{sj0[0]},lon:{sj0[1]},pname:null}}; persist(); render(); }})()"); W(600)
    pg.click('[data-pa="mmode"][data-k="pan"]'); W(400)
    sp0 = pg.evaluate("plNow().spot.lat"); pg.mouse.click(mb["x"] + mb["width"] * 0.5, mb["y"] + mb["height"] * 0.7); W(500)
    ok("en modo Explorar tocar no cambia nada", pg.evaluate("plNow().spot.lat") == sp0)
    ok("en Explorar no hay aviso ni anillo", pg.locator(".pn-mhint").count() == 0 and pg.locator("circle.ring").count() == 0)
    pg.click('[data-pa="mmode"][data-k="spot"]'); W(500)
    ok("Disparo enseña el aviso sobre el mapa y el anillo en la cámara", pg.locator(".pn-mhint").count() == 1 and "trípode" in pg.inner_text(".pn-mhint") and pg.locator(".spm circle.ring").count() == 1)
    hb = pg.evaluate("(()=>{ const e=document.querySelector('.pn-mhint'), cs=getComputedStyle(e); return [cs.backgroundColor, cs.textAlign]; })()")
    ok("el aviso tiene fondo propio", "0.1)" not in hb[0] and hb[0] != "rgba(0, 0, 0, 0)" and hb[1] != "center", hb)
    xy = pg.evaluate("(()=>{ const el=document.querySelector('.pn-map.pn-mlive'), p=plNow(); return plMapPx(el._m,el.clientWidth,el.clientHeight,+p.spot.lat,+p.spot.lon); })()")
    mb = pg.locator(".pn-map.pn-mlive").bounding_box(); X, Y = mb["x"] + xy[0], mb["y"] + xy[1]
    s0 = pg.evaluate("[plNow().spot.lat,plNow().spot.lon]")
    pg.mouse.move(X, Y); pg.mouse.down(); pg.mouse.move(X - 40, Y - 30, steps=8); pg.mouse.up(); W(800)
    s1 = pg.evaluate("[plNow().spot.lat,plNow().spot.lon]")
    ok("arrastrar la cámara en modo Disparo la mueve", s1[0] > s0[0] and s1[1] < s0[1] and pg.evaluate("plNow().spot.name") == "Cerro Almodóvar", (s0, s1))
    ok("mover el punto ofrece Deshacer", "Deshacer" in pg.inner_text("#toast"))
    pg.click("#toast button"); W(800)
    ok("Deshacer devuelve la cámara a su sitio", pg.evaluate("[plNow().spot.lat,plNow().spot.lon]") == s0)
    pg.click('[data-pa="mmode"][data-k="pan"]'); W(400)
    # focal del abanico
    wheel("pmf", 100); W(700)
    ok("la rueda de focal cambia el abanico sin tocar el equipo", pg.evaluate("plNow().map.f") == 100 and pg.evaluate("plNow().gear.f") == 325 and abs(pg.evaluate("plFovOf(plNow()).deg") - 12.8) < 0.2)
    pg.click('[data-pa="mor"][data-v="Vertical"]'); W(600)
    ok("formato vertical estrecha el abanico", pg.evaluate("plFovOf(plNow()).vert") and pg.evaluate("plFovOf(plNow()).deg") < 9, pg.evaluate("[plNow().map.or,JSON.stringify(plFovOf(plNow()))]"))
    pg.evaluate("(()=>{ const p=plNow(); p.map.f=null; p.map.or=''; persist(); render(); })()"); W(600)
    # KMZ
    with pg.expect_download() as dl:
        pg.click('.bar [data-pa="kmz"], header [data-pa="kmz"], [data-pa="kmz"]')
    path = dl.value.path(); zf = zipfile.ZipFile(path)
    kml = zf.read("doc.kml").decode("utf-8")
    ok("KMZ válido con doc.kml", zf.testzip() is None and dl.value.suggested_filename.endswith(".kmz"), dl.value.suggested_filename)
    ok("el KML trae punto, sujeto, líneas de luz y encuadre", "Cerro Almodóvar" in kml and "Cuatro Torres" in kml and "Salida del sol" in kml and "<Polygon>" in kml and kml.count("<Placemark>") >= 6)
    back()
    ok("Atrás vuelve del mapa al plan", pg.evaluate("view.screen") == "plan" and pg.evaluate("view.plan") == "pl_almodovar")

    # --- Encuadre con la cámara ---
    pg.locator('.pn-blk[data-k="refs"] [data-pa="cam"]').click(); W(1800)
    ok("abre el encuadre con la cámara trasera", pg.evaluate("view.screen") == "plcam" and pg.evaluate("!!plCamS"))
    pg.wait_for_function("(()=>{ const v=document.querySelector('.pn-camv video'); return v&&v.srcObject&&v.readyState>=2; })()", timeout=8000)
    ok("el vídeo de la cámara se ve", pg.evaluate("document.querySelector('.pn-camv video').videoWidth") > 0)
    ok("sin referencias no ofrece superponer", pg.locator('[data-pa="cop"]').count() == 0 and "Sin fotos de referencia" in pg.inner_text("#app"))
    ok("dice hacia dónde queda el sujeto", "Sujeto al NO (320°)" in pg.inner_text(".pn-camhud"))
    ok("el visor muestra la capa AR de Sol/Luna y encuadre", pg.locator(".pn-camar *").count() >= 2 and pg.locator(".pn-camar polyline").count() == 1)
    pg.click('[data-pa="car"][data-v="0"]'); W(400)
    ok("apagar la capa AR del visor la limpia", pg.locator(".pn-camar *").count() == 0)
    pg.click('[data-pa="car"][data-v="1"]'); W(400)
    ok("encenderla de nuevo la restaura y calcula la inclinación",
       pg.locator(".pn-camar *").count() >= 2 and pg.evaluate("(()=>{ plCamOrient({alpha:320,beta:80,gamma:0,webkitCompassHeading:320}); return plCamPitch!=null&&Math.abs(plCamPitch+10)<1; })()"))
    pg.click('[data-pa="cgrid"][data-v="cruz"]'); W(500)
    ok("cambiar la guía mantiene la cámara", pg.locator(".pn-camg").count() == 1 and pg.evaluate("document.querySelector('.pn-camv video').srcObject===plCamS"))
    overflow("encuadre")
    trk = pg.evaluate("(()=>{ window._trk=plCamS.getTracks()[0]; return window._trk.readyState; })()")
    back()
    ok("Atrás vuelve al plan y apaga la cámara", pg.evaluate("view.screen") == "plan" and pg.evaluate("plCamS") is None and pg.evaluate("window._trk.readyState") == "ended")
    pg.click('[data-pa="phadd"][data-k="horizonte"]'); pg.set_input_files("#phfile", foto("s_oto")); W(1800)
    ok("hay una foto de referencia", pg.evaluate("plNow().ref.photos.length") >= 1)
    pg.locator('.pn-blk[data-k="refs"] [data-pa="cam"]').click(); W(1500)
    ok("la referencia se superpone a media opacidad", pg.locator(".pn-camref").count() == 1 and pg.evaluate("getComputedStyle(document.querySelector('.pn-camref')).opacity") == "0.4")
    pg.wait_for_function("document.querySelector('.pn-camref').src.startsWith('blob:')", timeout=6000)
    ok("y a resolución completa", pg.evaluate("document.querySelector('.pn-camref').src").startswith("blob:"))
    pg.click('[data-pa="cop"][data-v="65"]'); W(500)
    ok("más opacidad", pg.evaluate("getComputedStyle(document.querySelector('.pn-camref')).opacity") == "0.65")
    pg.click('[data-pa="cop"][data-v="0"]'); W(500)
    ok("«No» quita la superposición", pg.locator(".pn-camref").count() == 0)
    back(); ok("Atrás desde el encuadre vuelve al plan", pg.evaluate("view.screen") == "plan")
    pg.evaluate("go('campo',{plan:'pl_almodovar',ses:plActive(plNow()).id})"); W(900)
    ok("el modo campo ofrece encuadrar y el mapa", pg.locator('#app [data-pa="cam"]').count() >= 1 and pg.locator('#app [data-pa="map"]').count() >= 1)
    pg.locator('#app .pn-campo [data-pa="cam"]').first.click(); W(1200)
    back()
    ok("desde campo, Atrás vuelve a campo", pg.evaluate("view.screen") == "campo" and pg.evaluate("plCamS") is None, pg.evaluate("[view.screen,!!plCamS,navStack.map(x=>x.screen).join()]"))
    # quitar la foto para no ensuciar
    pg.evaluate("(()=>{ const p=S.plans.find(x=>x.id==='pl_almodovar'); p.ref.photos.forEach(ph=>phDel(ph.id)); p.ref.photos=[]; persist(); })()")

    # --- Evento del cielo desde el asistente ---
    pg.evaluate(f"go('plans')"); W()
    pg.evaluate(f"plwStart({{type:'cielo'}})"); W(800)
    pg.evaluate(f"(()=>{{ plw.spot={{name:'Madrid centro',sub:'',lat:40.4168,lon:-3.7038,tz:'Europe/Madrid'}}; render(); }})()"); W(500)
    for i in range(8):
        if pg.locator('[data-pa="wsky"]').count(): break
        pg.click('[data-pa="wnext"]'); W(600)
    ok("el paso del evento propone eventos del cielo", pg.locator('[data-pa="wsky"][data-id="sol:2027-08-02"]').count() == 1)
    overflow("asistente con eventos del cielo")
    pg.click('[data-pa="wsky"][data-id="sol:2027-08-02"]'); W(600)
    ok("elegir rellena qué, día y hora", pg.evaluate("[plw.ev.sky,plw.date,plw.fixed,plw.mode].join()") == "sol:2027-08-02,2027-08-02,10:51,fija", pg.evaluate("[plw.ev.sky,plw.date,plw.fixed,plw.mode]"))
    ok("el nombre del evento queda puesto", pg.evaluate("document.querySelector('[data-w=\"ev.name\"]').value").startswith("Eclipse de sol"))
    for i in range(8):
        if pg.evaluate("view.screen") == "plan": break
        pg.click('[data-pa="wnext"]'); W(700)
    ok("crea el plan del eclipse", pg.evaluate("view.screen") == "plan" and pg.evaluate("plNow().ev.sky") == "sol:2027-08-02" and pg.evaluate("plActive(plNow()).date") == "2027-08-02")
    ecl = pg.evaluate("plNow().id")
    txt = pg.inner_text('.pn-blk[data-k="evento"]')
    ok("la ficha da magnitud, contactos y aviso del filtro", "Parcial: 88 % del diámetro" in txt.replace("\xa0", " ") and "Empieza" in txt and "Acaba" in txt and "ISO 12312-2" in txt, txt[:300])
    ok("dibuja el sol tapado", pg.locator('.pn-blk[data-k="evento"] .pn-eclsvg').count() == 1)
    ok("la ventana sale de la hora del máximo", pg.evaluate("hhmm(plTimes(plNow(),'2027-08-02').anc,'Europe/Madrid')") == "10:51")
    overflow("plan del eclipse")
    pg.evaluate("(()=>{ const p=plNow(); plSetDate(p,plActive(p),'2027-08-05'); })()"); W(700)
    ok("avisa si el día no coincide", "El plan está puesto el" in pg.inner_text('.pn-blk[data-k="evento"]'))
    pg.click('[data-pa="skyfix"]'); W(700)
    ok("y lo corrige al día del evento", pg.evaluate("plActive(plNow()).date") == "2027-08-02")
    blk("evento")
    ok("la hoja del evento también propone eventos", pg.locator('#sheet [data-pa="skypick"]').count() >= 3 and pg.locator('#sheet [data-pa="skypick"].on').count() == 1)
    pg.click('#sheet [data-pa="skypick"][data-id="luna:2028-12-31"]'); W(500)
    ok("cambiar a eclipse de luna rellena la hora", pg.evaluate("sheetState.draft.ev.sky") == "luna:2028-12-31" and pg.evaluate("sheetState.draft.when.date") == "2028-12-31")
    overflow("hoja del evento")
    save()
    ok("guarda el eclipse de luna", pg.evaluate("plNow().ev.sky") == "luna:2028-12-31" and pg.evaluate("plActive(plNow()).date") == "2028-12-31" and "Empieza la total" in pg.inner_text('.pn-blk[data-k="evento"]'))
    ok("Calendar lleva el evento", "Eclipse de luna" in pg.evaluate("calTxt(plNow(),plActive(plNow())).desc"))
    pg.evaluate(f"go('campo',{{plan:'{ecl}'}})"); W(700)
    ok("el modo campo enseña el eclipse", "Empieza la total" in pg.inner_text("#app"))
    pg.evaluate(f"go('plan',{{plan:'{ecl}',ptab:'plan'}})"); W()

    # --- Ruta con paradas ---
    rt = quick("ruta", SP)
    ok("tipo ruta con bloque ruta y mapa", pg.evaluate("plNow().blocks.slice(0,2).join()") == "ruta,mapa")
    ok("la primera parada sale del lugar", pg.evaluate("plNow().stops.length") == 1 and pg.evaluate("plNow().stops[0].lat") is not None)
    pg.evaluate("(()=>{ const p=plNow(); p.stops=[]; plFix(p); persist(); render(); })()"); W(500)
    ok("sin paradas, la primera es el lugar del plan", pg.evaluate("plNow().stops[0].name") == "Cerro de prueba")
    blk("ruta"); pg.click('[data-pa="ropen"][data-i="0"]'); W(500)
    ok("cada parada lleva luz en carrusel y ruedas", pg.locator('#sheet [data-pa="rlight"][data-i="0"]').count() >= 8 and pg.locator('#sheet [data-plw="prs0"]').count() == 1 and pg.locator('#sheet [data-plw="prg0"]').count() == 1)
    r_am = pg.inner_text('#sheet [data-pa="rlight"][data-i="0"][data-v="amanecer"] small')
    r_at = pg.inner_text('#sheet [data-pa="rlight"][data-i="0"][data-v="atardecer"] small')
    ok("el carrusel de cada parada muestra la hora propia de cada luz", bool(r_am) and bool(r_at) and r_am != r_at, (r_am, r_at))
    pg.click('#sheet [data-pa="rlight"][data-i="0"][data-v="amanecer"]'); W(400); wheel("prs0", 60); wheel("prg0", 30)
    pg.click('#sheet [data-pa="radd"]'); W(600)
    pg.click('#sheet [data-pa="pickpl"][data-field="stop:1"]'); W(600)
    pg.evaluate("setPlace(sheetState,{id:'t_mir',name:'Mirador del río',sub:'Prueba',lat:40.45,lon:-3.55,tz:'Europe/Madrid'})"); W(700)
    ok("el lugar de la parada vuelve a la hoja", pg.evaluate("sheetState&&sheetState.kind") == "plblk" and pg.evaluate("sheetState.draft.stops[1].name") == "Mirador del río")
    wheel("prs1", 30); wheel("prg1", 20)
    pg.click('#sheet [data-pa="radd"]'); W(600)
    pg.click('#sheet [data-pa="pickpl"][data-field="stop:2"]'); W(600)
    pg.evaluate("setPlace(sheetState,{id:'t_lag',name:'Laguna',sub:'Prueba',lat:40.35,lon:-3.50,tz:'Europe/Madrid'})"); W(700)
    pg.click('#sheet [data-pa="rlight"][data-i="2"][data-v="atardecer"]'); W(400); wheel("prs2", 40); wheel("prg2", 60)
    overflow("hoja de la ruta")
    save()
    st = pg.evaluate("plNow().stops.map(s=>[s.name,s.light,s.stay,s.go])")
    ok("guarda tres paradas con su luz, estancia y camino", st == [["Cerro de prueba", "amanecer", 60, 30], ["Mirador del río", "libre", 30, 20], ["Laguna", "atardecer", 40, 60]], st)
    R0 = pg.evaluate("(()=>{ const p=plNow(), d=plDayRef(p), r=plRoute(p,d), L=dayLight(d,p.stops[0]); return {leave:r.leave,a0:r.rows[0].arrive,s0:r.rows[0].start,e0:r.rows[0].end,a1:r.rows[1].arrive,s1:r.rows[1].start,e1:r.rows[1].end,a2:r.rows[2].arrive,m2:r.rows[2].margin,rise:L.rise}; })()")
    ok("el disparo de la primera se centra en el amanecer", abs(R0["s0"] - (R0["rise"] - 30 * 60000)) < 90000 and R0["e0"] - R0["s0"] == 60 * 60000, R0)
    ok("se llega 10 min antes y se sale de casa 30 min antes", R0["s0"] - R0["a0"] == 10 * 60000 and R0["a0"] - R0["leave"] == 30 * 60000)
    ok("la segunda se encadena: salida + 20 min de camino", R0["a1"] - R0["e0"] == 20 * 60000 and R0["s1"] - R0["a1"] == 10 * 60000 and R0["e1"] - R0["s1"] == 30 * 60000)
    ok("la del atardecer va con margen", R0["m2"] is not None and R0["m2"] > 60, R0["m2"])
    txt = pg.inner_text('.pn-blk[data-k="ruta"]')
    ok("la ficha da la hora de salida y cada parada", "sal a las" in txt and "Mirador del río" in txt and "de margen" in txt, txt[:300])
    href = pg.get_attribute('.pn-blk[data-k="ruta"] a[href*="google.com/maps/dir"]', "href")
    ok("ruta en Maps con paradas intermedias", "waypoints=" in href and "travelmode=driving" in href and "40.35000%2C-3.50000" not in href.split("waypoints=")[1], href)
    ok("el mapa enseña las paradas numeradas", pg.locator('.pn-blk[data-k="mapa"] .stp').count() == 3)
    pg.evaluate("(()=>{ const p=plNow(); p.stops[2].go=900; persist(); render(); })()"); W(600)
    ok("si no da tiempo, lo dice", pg.evaluate("(()=>{ const p=plNow(); p.stops[2].go=600; const r=plRoute(p,plDayRef(p)); return !!(r.rows[2].late||r.rows[2].missed); })()"))
    pg.evaluate("(()=>{ const p=plNow(); p.stops[2].go=60; persist(); render(); })()"); W(500)
    blk("ruta"); pg.click('[data-pa="ropen"][data-i="2"]'); W(400); pg.click('#sheet [data-pa="rmv"][data-i="2"][data-v="-1"]'); W(500)
    ok("subir una parada la cambia de orden", pg.evaluate("sheetState.draft.stops.map(s=>s.name).join()") == "Cerro de prueba,Laguna,Mirador del río")
    pg.click('#sheet [data-pa="rdel"][data-i="1"]'); W(400)
    ok("quitar una parada", pg.evaluate("sheetState.draft.stops.length") == 2)
    back()
    ok("cerrar sin guardar no cambia la ruta", pg.evaluate("plNow().stops.length") == 3)
    pg.evaluate(f"go('campo',{{plan:'{rt}'}})"); W(700)
    ok("el modo campo lleva la ruta", "Ruta · sal a las" in pg.inner_text("#app"))
    ok("Calendar lleva la ruta", "Ruta: sal a las" in pg.evaluate("calTxt(plNow(),plActive(plNow())).desc"))
    overflow("campo con ruta")
    pg.evaluate(f"go('plan',{{plan:'{rt}',ptab:'plan'}})"); W()
    with pg.expect_download() as dl:
        pg.evaluate("plKmz(plNow())")
    kml = zipfile.ZipFile(dl.value.path()).read("doc.kml").decode("utf-8")
    ok("el KMZ de la ruta trae paradas y la línea", "1. Cerro de prueba" in kml and "3. Laguna" in kml and "<name>Ruta</name>" in kml)

    # --- Calculadoras ---
    addb("timelapse")
    ok("añadir timelapse abre su hoja con ruedas", pg.evaluate("sheetState&&sheetState.k") == "timelapse" and pg.locator('#sheet [data-plw="ptli"]').count() == 1)
    wheel("ptli", 5); wheel("ptld", 60); wheel("ptlf", 25); save()
    txt = pg.inner_text('.pn-blk[data-k="timelapse"]')
    ok("timelapse: 720 fotos y 28,8 s de vídeo", "720" in txt and "28,8 s" in txt, txt[:200])
    ok("espacio en RAW con la R7 (unos 39 MB por foto)", "GB" in txt and "R7" in txt)
    blk("timelapse"); wheel("ptld", 180); save()
    ok("tres horas desde el amanecer avisan del cambio de luz", "La luz cambia mucho" in pg.inner_text('.pn-blk[data-k="timelapse"]') or pg.evaluate("plTlapse(plNow(),plDayRef(plNow())).tr") is None)
    addb("estelas"); wheel("pstd", 120); save()
    txt = pg.inner_text('.pn-blk[data-k="estelas"]')
    ok("estelas: 30° en dos horas y la Polar", "30°" in txt and "Estrella Polar" in txt and "a 40° de altura" in txt, txt[:300])
    ok("NPF calculada con el píxel de la R7", "3,2 µm" in txt)
    addb("sombras"); wheel("pshh", 10); save()
    txt = pg.inner_text('.pn-blk[data-k="sombras"]')
    ok("sombras: largo y dirección en la ventana", "sombra de" in txt and "hacia el" in txt, txt[:200])
    sh = pg.evaluate("(()=>{ const p=plNow(), r=plShadows(p,plDayRef(p)); return r.filter(x=>x.len!=null).map(x=>[x.len,x.alt]); })()")
    ok("la sombra cumple altura/tan(sol)", all(abs(l - 10 / __import__("math").tan(a * __import__("math").pi / 180)) < 0.01 for l, a in sh) and len(sh) >= 1, sh)
    overflow("plan con calculadoras")

    # --- Auroras ---
    au = quick("aurora", "{name:'Tromsø',sub:'Noruega',lat:69.65,lon:18.96,tz:'Europe/Oslo'}")
    pg.wait_for_function("plKp().st==='ok'", timeout=6000); W(500)
    txt = pg.inner_text('.pn-blk[data-k="aurora"]')
    ok("aurora en Tromsø: basta poco Kp", "con cualquier Kp" in txt or "Kp 0 o más" in txt or "Kp 0+" in txt or "Kp 1" in txt, txt[:200])
    ok("gráfico de Kp con noches marcadas", pg.locator('.pn-blk[data-k="aurora"] .pn-kpsvg rect.kp').count() >= 8)
    ok("noches con veredicto", pg.locator('.pn-blk[data-k="aurora"] .pn-ckl .row').count() >= 1 and "puede verse" in txt)
    W(800)
    chips = pg.evaluate("(()=>{ const p=plNow(); return plDays(p,plWx(p)).map(x=>x.e&&x.e.items.map(i=>i.n).join('|')).join(';'); })()")
    ok("el Kp entra en el semáforo", "Aurora (Kp)" in chips, chips[:200])
    overflow("plan de auroras")
    pg.evaluate("go('plan',{plan:'pl_almodovar',ptab:'plan'})"); W()
    addb("aurora"); back()
    ok("desde Madrid, solo con tormentas extremas", "solo con tormentas extremas" in pg.inner_text('.pn-blk[data-k="aurora"]'))
    pg.evaluate("(()=>{ const p=plNow(); p.blocks=p.blocks.filter(k=>k!=='aurora'); persist(); })()")
    KP["fail"] = True
    pg.evaluate("plAu={st:'idle',t:0,rows:[]}"); pg.evaluate(f"go('plan',{{plan:'{au}',ptab:'plan'}})"); W(1200)
    ok("sin conexión con NOAA ofrece reintentar", pg.locator('.pn-blk[data-k="aurora"] [data-pa="aure"]').count() == 1)
    KP["fail"] = False
    pg.click('.pn-blk[data-k="aurora"] [data-pa="aure"]'); W(1200)
    ok("reintentar descarga el Kp", pg.evaluate("plKp().st") == "ok" and pg.locator('.pn-blk[data-k="aurora"] .pn-kpsvg').count() == 1)

    # --- Calendario de oportunidades ---
    es = quick("estrellas", SP)
    pg.evaluate("go('plans')"); W(700)
    ok("el listado ofrece el calendario", pg.locator('[data-pa="cal"]').count() == 1)
    overflow("listado de planes")
    pg.click('[data-pa="cal"]'); W(1200)
    ok("abre el calendario del mes", pg.evaluate("view.screen") == "plcal" and pg.locator(".pn-cd").count() >= 28)
    pg.wait_for_function("!document.querySelector('.pn-calp')||!/Calculando/.test(document.querySelector('.pn-calp').innerText)", timeout=30000); W(800)
    col = pg.evaluate(f"plPCol(S.plans.find(p=>p.id==='{es}'))")
    nd = pg.evaluate(f"(()=>{{ const p=S.plans.find(x=>x.id==='{es}'), mo=todayIn('Europe/Madrid').slice(0,7), nd=new Date(Date.UTC(+mo.slice(0,4),+mo.slice(5),0)).getUTCDate(); const r=plCalScan(p,mo+'-01',mo+'-'+String(nd).padStart(2,'0')); return r.st==='ok'?r.res.size:-1; }})()")
    ok("las noches sin luna salen como puntos", nd >= 0 and pg.locator(f'.pn-cd .pn-cdot[style*="{col}"]').count() == nd, (nd, pg.locator(f'.pn-cd .pn-cdot[style*="{col}"]').count()))
    pg.wait_for_function(f"(()=>{{ const p=S.plans.find(x=>x.id==='{es}'), td=todayIn('Europe/Madrid'); return plCalScan(p,td,addDays(td,60)).st==='ok'; }})()", timeout=30000)
    nxt = pg.evaluate(f"(()=>{{ const p=S.plans.find(x=>x.id==='{es}'), td=todayIn('Europe/Madrid'); const r=plCalScan(p,td,addDays(td,60)); return r.st==='ok'?[...r.res.keys()].sort()[0]:null; }})()")
    ok("hay noches buenas en los próximos dos meses", nxt is not None)
    if nxt and not nxt.startswith(pg.evaluate("todayIn('Europe/Madrid').slice(0,7)")):
        pg.click('[data-pa="cmon"][data-v="1"]'); W(1500)
        pg.wait_for_function("!/Calculando/.test(document.querySelector('.pn-calp').innerText)", timeout=30000); W(500)
    pg.click(f'[data-pa="cday"][data-d="{nxt}"]'); W(600)
    ok("tocar un día lista las opciones", pg.locator(f'.pn-cday [data-pa="cpick"][data-id="{es}"]').count() == 1 and "sin luna" in pg.inner_text(".pn-cday"))
    overflow("calendario")
    pg.click(f'.pn-cday [data-pa="cpick"][data-id="{es}"]'); W(800)
    ok("elegir pone el día en el plan", pg.evaluate(f"plActive(S.plans.find(p=>p.id==='{es}')).date") == nxt and pg.evaluate("view.screen") == "plcal")
    ok("y sale como anillo", pg.locator(f'.pn-cd[data-d="{nxt}"] .pn-cring').count() >= 1)
    mo0 = pg.evaluate("view.cmon||todayIn('Europe/Madrid').slice(0,7)")
    pg.click('[data-pa="cmon"][data-v="1"]'); W(700)
    ok("mes siguiente", pg.evaluate("view.cmon") > mo0)
    # deslizar entre meses
    pg.evaluate("""(()=>{ const el=document.querySelector('.pn-cgrid'), r=el.getBoundingClientRect(), mk=(t,x)=>{ const T=new Touch({identifier:1,target:el,clientX:x,clientY:r.top+60}); el.dispatchEvent(new TouchEvent(t,{bubbles:true,touches:t==='touchend'?[]:[T],changedTouches:[T]})); }; mk('touchstart',260); mk('touchend',100); })()"""); W(900)
    mo2 = pg.evaluate("view.cmon")
    ok("deslizar pasa de mes", mo2 > pg.evaluate(f"(()=>{{ let [y,m]='{mo0}'.split('-').map(Number); m+=1; if(m>12){{m=1;y++;}} return y+'-'+String(m).padStart(2,'0'); }})()"), mo2)
    pg.click(f'.pn-cleg [data-pa="cfil"][data-id="{es}"]'); W(700)
    ok("tocar un plan de la leyenda filtra", pg.evaluate("view.cfil") == es and pg.locator(".pn-cleg .row.off").count() >= 1)
    pg.click(f'.pn-cleg [data-pa="cfil"][data-id="{es}"]'); W(500)
    # eventos del cielo en el calendario
    pg.evaluate("(()=>{ view.cmon='2027-08'; view.cday='2027-08-02'; render(); })()"); W(1500)
    ok("el 2 ago 2027 lleva estrella de eclipse", pg.locator('.pn-cd[data-d="2027-08-02"] .pn-csky').count() == 1 and "Eclipse de sol" in pg.inner_text(".pn-cday"))
    pg.click('.pn-cday [data-pa="csky"]'); W(900)
    ok("crear plan desde el evento abre el asistente relleno", pg.evaluate("view.screen") == "plwiz" and pg.evaluate("plw.ev&&plw.ev.sky") == "sol:2027-08-02" and pg.evaluate("plw.date") == "2027-08-02")
    for i in range(3):
        if pg.evaluate("view.screen") != "plwiz": break
        back()
    ok("Atrás vuelve al calendario", pg.evaluate("view.screen") == "plcal", pg.evaluate("view.screen"))
    back(); ok("y otra vez al listado", pg.evaluate("view.screen") == "plans")

    # --- Compartir e importar un plan ---
    pg.evaluate("(()=>{ S.home={name:'Casa',sub:'Calle privada 1',lat:40.41,lon:-3.61,tz:'Europe/Madrid'}; const p=S.plans.find(x=>x.id==='pl_almodovar'); p.from={...S.home}; })()")
    obj = pg.evaluate("plShareObj(S.plans.find(p=>p.id==='pl_almodovar'))")
    ok("compartir quita fotos, Calendar y dirección de casa", obj["lpdPlan"]["ref"]["photos"] == [] and all("cal" not in s for s in obj["lpdPlan"]["sessions"]) and obj["lpdPlan"]["from"]["sub"] == "" and obj["lpdPlan"]["from"]["lat"] is None)
    ok("Mi casa se guarda en la copia de seguridad y se usa como origen", pg.evaluate("JSON.parse(backupJSON()).datos.home.lat") == 40.41 and pg.evaluate("plFrom(plSeed()).lat") == 40.41)
    pg.evaluate("delete S.home; S.plans.find(x=>x.id==='pl_almodovar').from={name:'Casa',sub:'',lat:null,lon:null,tz:'Europe/Madrid'};")
    n0 = pg.evaluate("S.plans.length")
    pg.evaluate(f"importText({json.dumps(json.dumps(obj))})"); W(900)
    ok("importar un plan lo añade con otro id", pg.evaluate("S.plans.length") == n0 + 1 and pg.evaluate("view.screen") == "plan" and pg.evaluate("plNow().id") != "pl_almodovar" and pg.evaluate("plNow().name") == obj["lpdPlan"]["name"])
    ok("la copia de seguridad sigue intacta", pg.evaluate("S.inv.length") > 10)
    pg.evaluate("(()=>{ const id=plNow().id; S.plans=S.plans.filter(p=>p.id!==id); persist(); go('plans'); })()"); W(700)
    blk_core = pg.evaluate(f"go('plan',{{plan:'{rt}',ptab:'plan'}})"); W(600)
    pg.click('[data-pa="core"]'); W(600)
    ok("la hoja del plan ofrece compartir y KMZ", pg.locator('#sheet [data-pa="share"]').count() == 1 and pg.locator('#sheet [data-pa="kmz"]').count() == 1)
    back()

    # --- Añadir bloque: los nuevos están en su grupo ---
    pg.click('[data-pa="addblk"]'); W(600)
    t = pg.inner_text("#sheet")
    have = pg.evaluate("plNow().blocks")
    ok("añadir bloque ofrece los nuevos que faltan", all((n in t) != (k in have) for k, n in [("mapa", "Mapa de luz"), ("sombras", "Sombras"), ("aurora", "Auroras"), ("timelapse", "Timelapse"), ("estelas", "Estrellas: NPF y estelas")]), (have, t[:300]))
    back()

    # --- Regresiones v1.6.2: estudio sin lugar, texto del mapa y modo oscuro manual ---
    est_cal = pg.evaluate("(()=>{ const p=plFix(plBlank({type:'estudio',name:'Estudio'})); const s=plActive(p); const T=plTimes(p,s.date), B=calBody(p,s), L=calLink(p,s); return [!!T,!!B,L.includes('dates=')]; })()")
    ok("plan de estudio sin lugar calcula horario y Calendar", est_cal == [True, True, True], est_cal)
    pg.evaluate("go('plmap',{plan:'pl_almodovar'})"); W(900)
    ok("mapa sin errata 'la el sol'", "la el sol" not in pg.inner_text("#app"))
    pg.evaluate("S.ui.night='on'; applyNight();"); W(300)
    ok("modo oscuro manual oscurece el mapa con SO claro", pg.evaluate("getComputedStyle(document.querySelector('.pn-mly img')).filter") != "none")
    pg.evaluate("S.ui.night=undefined; applyNight();"); W(200)

    # --- Modo oscuro y 320 px ---
    pg.set_viewport_size({"width": 320, "height": 700}); pg.emulate_media(color_scheme="dark")
    for scr, nm in [(f"go('plan',{{plan:'pl_almodovar',ptab:'plan'}})", "semilla 320 oscuro"), (f"go('plmap',{{plan:'pl_almodovar'}})", "mapa 320 oscuro"), ("go('plcal',{})", "calendario 320 oscuro"),
                    (f"go('plan',{{plan:'{rt}',ptab:'plan'}})", "ruta 320 oscuro"), (f"go('plan',{{plan:'{ecl}',ptab:'plan'}})", "eclipse 320 oscuro"), (f"go('plan',{{plan:'{au}',ptab:'plan'}})", "auroras 320 oscuro"), (f"go('plcam',{{plan:'pl_almodovar'}})", "encuadre 320 oscuro")]:
        pg.evaluate(scr); W(1300); overflow(nm)
    pg.evaluate(f"go('plan',{{plan:'{rt}',ptab:'plan'}})"); W(700); blk("ruta"); pg.click('[data-pa="ropen"][data-i="1"]'); W(500); overflow("hoja de ruta 320 oscuro"); back()
    pg.evaluate(f"go('plan',{{plan:'{ecl}',ptab:'plan'}})"); W(700); blk("evento"); overflow("hoja de evento 320 oscuro"); back()
    pg.evaluate("go('plans')"); W(700)
    ok("la cámara está apagada fuera del encuadre", pg.evaluate("plCamS") is None)
    ok("sin errores", not errs, errs[:4])
    b.close()

print("\n".join(R))
print(f"{sum(1 for x in R if x.startswith('OK'))}/{len(R)}")
import sys; sys.exit(1 if any(r.startswith("FAIL") for r in R) else 0)
