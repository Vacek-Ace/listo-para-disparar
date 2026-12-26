"""Planes de foto, fase 3: alineaciones de sol y luna con relieve, días propuestos, «hoy merece la pena»,
EXIF y GPS de las fotos, comparar la serie, línea del día, arreglo de la fecha en «Un día», Atrás y desbordes."""
import base64, json, os, pathlib, tempfile
from datetime import date, timedelta
from urllib.parse import urlparse, parse_qs
from playwright.sync_api import sync_playwright
APP = pathlib.Path(os.environ.get("LPD_APP", pathlib.Path(__file__).resolve().parent.parent / "index.html")).resolve().as_uri()
OUT = os.environ.get("LPD_OUT", tempfile.gettempdir())
TODAY = __import__("datetime").datetime.now(__import__("zoneinfo").ZoneInfo("Europe/Madrid")).date()  # el día de Madrid, como el navegador de las pruebas
FOTOS = {'s_gps': '/9j/4AAQSkZJRgABAQAAAQABAAD/4QF0RXhpZgAATU0AKgAAAAgABQEPAAIAAAAGAAAASgEQAAIAAAANAAAAUAEyAAIAAAAUAAAAXodpAAQAAAABAAAAcoglAAQAAAABAAABBgAAAABDYW5vbgBDYW5vbiBFT1MgUjcAADIwMjY6MTI6MTkgMDg6NDE6MTIAAAaCmgAFAAAAAQAAAMCCnQAFAAAAAQAAAMiIJwADAAAAAQDIAACQAwACAAAAFAAAANCSCgAFAAAAAQAAAOSkNAACAAAAGgAAAOwAAAAAAAAAAQAAAyAAAAAIAAAAATIwMjY6MTI6MTkgMDg6NDE6MTIAAAABRQAAAAFSRjEwMC00MDBtbSBGNS42LTggSVMgVVNNAAAEAAEAAgAAAAJOAAAAAAIABQAAAAMAAAE8AAMAAgAAAAJXAAAAAAQABQAAAAMAAAFUAAAAAAAAACgAAAABAAAAFwAAAAEAAAAqAAAAAQAAAAMAAAABAAAAIwAAAAEAAADkAAAABf/bAEMABQMEBAQDBQQEBAUFBQYHDAgHBwcHDwsLCQwRDxISEQ8RERMWHBcTFBoVEREYIRgaHR0fHx8TFyIkIh4kHB4fHv/bAEMBBQUFBwYHDggIDh4UERQeHh4eHh4eHh4eHh4eHh4eHh4eHh4eHh4eHh4eHh4eHh4eHh4eHh4eHh4eHh4eHh4eHv/AABEIAEAAYAMBIgACEQEDEQH/xAAfAAABBQEBAQEBAQAAAAAAAAAAAQIDBAUGBwgJCgv/xAC1EAACAQMDAgQDBQUEBAAAAX0BAgMABBEFEiExQQYTUWEHInEUMoGRoQgjQrHBFVLR8CQzYnKCCQoWFxgZGiUmJygpKjQ1Njc4OTpDREVGR0hJSlNUVVZXWFlaY2RlZmdoaWpzdHV2d3h5eoOEhYaHiImKkpOUlZaXmJmaoqOkpaanqKmqsrO0tba3uLm6wsPExcbHyMnK0tPU1dbX2Nna4eLj5OXm5+jp6vHy8/T19vf4+fr/xAAfAQADAQEBAQEBAQEBAAAAAAAAAQIDBAUGBwgJCgv/xAC1EQACAQIEBAMEBwUEBAABAncAAQIDEQQFITEGEkFRB2FxEyIygQgUQpGhscEJIzNS8BVictEKFiQ04SXxFxgZGiYnKCkqNTY3ODk6Q0RFRkdISUpTVFVWV1hZWmNkZWZnaGlqc3R1dnd4eXqCg4SFhoeIiYqSk5SVlpeYmZqio6Slpqeoqaqys7S1tre4ubrCw8TFxsfIycrS09TV1tfY2dri4+Tl5ufo6ery8/T19vf4+fr/2gAMAwEAAhEDEQA/AOk+O/8AyVbWf+2H/oiOuIrt/jv/AMlW1n/th/6IjriK+jofwo+iPGq/HL1CiiitTMKKKKACiiigArc+H/8AyPvh7/sKW3/o1aw63Ph//wAj74e/7Clt/wCjVqZ/CyofEjb+O/8AyVbWf+2H/oiOuIrt/jv/AMlW1n/th/6IjriKih/Cj6Iqr8cvU7f47/8AJVtZ/wC2H/oiOuIrt/jv/wAlW1n/ALYf+iI64iih/Cj6IKvxy9QooorUzCuP8a+KNQ0TVYrW1htXR4BITKrE5LMOxHpXYV5n8Vf+Rhg/69F/9DeuXGTlCleLOjDRUp2ZueCvFGoa3qstrdQ2qIkBkBiVgchlHcn1rsK8z+FX/Iwz/wDXo3/oaV6ZRg5ynSvJixMVGdkFbnw//wCR98Pf9hS2/wDRq1h1ufD/AP5H3w9/2FLb/wBGrXRP4WZQ+JG38d/+Sraz/wBsP/REdcRXb/Hf/kq2s/8AbD/0RHXEVFD+FH0RVX45ep2/x3/5KtrP/bD/ANER1xFdv8d/+Sraz/2w/wDREdcRRQ/hR9EFX45eoUUUVqZhXmfxV/5GGD/r0X/0N69MrzP4q/8AIwwf9ei/+hvXHj/4J04T+IHwq/5GGf8A69G/9DSvTK8z+FX/ACMM/wD16N/6GlemUsB/BDF/xArc+H//ACPvh7/sKW3/AKNWsOtz4f8A/I++Hv8AsKW3/o1a65/CzCHxI2/jv/yVbWf+2H/oiOuIrt/jv/yVbWf+2H/oiOuIqKH8KPoiqvxy9Tt/jv8A8lW1n/th/wCiI64iu3+O/wDyVbWf+2H/AKIjriKKH8KPogq/HL1CiiitTMK8z+Kv/Iwwf9ei/wDob16ZWZqug6Tqlwtxf2nnSqgQN5jLxknHBHqa58TSdWnyxNqFRU53Zw3wq/5GGf8A69G/9DSvTKzNK0HSdLuGuLC08mVkKFvMZuMg45J9BWnRhqTpU+WQV6iqTugrc+H/APyPvh7/ALClt/6NWsOtz4f/API++Hv+wpbf+jVrafwszh8SNv47/wDJVtZ/7Yf+iI64iu3+O/8AyVbWf+2H/oiOuIqKH8KPoiqvxy9T/9k=', 's_oto': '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', 's_v': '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', 's_no': '/9j/4AAQSkZJRgABAQAAAQABAAD/2wBDAAgGBgcGBQgHBwcJCQgKDBQNDAsLDBkSEw8UHRofHh0aHBwgJC4nICIsIxwcKDcpLDAxNDQ0Hyc5PTgyPC4zNDL/2wBDAQkJCQwLDBgNDRgyIRwhMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjL/wAARCAAgADADASIAAhEBAxEB/8QAHwAAAQUBAQEBAQEAAAAAAAAAAAECAwQFBgcICQoL/8QAtRAAAgEDAwIEAwUFBAQAAAF9AQIDAAQRBRIhMUEGE1FhByJxFDKBkaEII0KxwRVS0fAkM2JyggkKFhcYGRolJicoKSo0NTY3ODk6Q0RFRkdISUpTVFVWV1hZWmNkZWZnaGlqc3R1dnd4eXqDhIWGh4iJipKTlJWWl5iZmqKjpKWmp6ipqrKztLW2t7i5usLDxMXGx8jJytLT1NXW19jZ2uHi4+Tl5ufo6erx8vP09fb3+Pn6/8QAHwEAAwEBAQEBAQEBAQAAAAAAAAECAwQFBgcICQoL/8QAtREAAgECBAQDBAcFBAQAAQJ3AAECAxEEBSExBhJBUQdhcRMiMoEIFEKRobHBCSMzUvAVYnLRChYkNOEl8RcYGRomJygpKjU2Nzg5OkNERUZHSElKU1RVVldYWVpjZGVmZ2hpanN0dXZ3eHl6goOEhYaHiImKkpOUlZaXmJmaoqOkpaanqKmqsrO0tba3uLm6wsPExcbHyMnK0tPU1dbX2Nna4uPk5ebn6Onq8vP09fb3+Pn6/9oADAMBAAIRAxEAPwDnqKKK8k/QwooooAKKKKACiiigAooooAKKKKAP/9k='}
TMP = tempfile.mkdtemp()
def foto(n):
    p = os.path.join(TMP, n + ".jpg"); open(p, "wb").write(base64.b64decode(FOTOS[n])); return p

def wx(route):
    q = parse_qs(urlparse(route.request.url).query)
    if "daily" in q and "hourly" not in q:
        return route.fulfill(status=200, content_type="application/json", body=json.dumps({"timezone": "Atlantic/Canary"}))
    hv = q.get("hourly", [""])[0].split(",")
    d0 = TODAY - timedelta(days=1); times = [f"{(d0+timedelta(days=d)).isoformat()}T{h:02d}:00" for d in range(8) for h in range(24)]
    n = len(times); H = {"time": times}
    for k in hv:
        if k == "cape": H[k] = [20]*n
        elif k == "weather_code": H[k] = [1]*n
        elif k == "visibility": H[k] = [60000]*n
        elif k == "snow_depth": H[k] = [0.2]*n
        elif k == "wind_direction_10m": H[k] = [180]*n
        else: H[k] = [[5, 10, 15, 60][(i//24) % 4] for i in range(n)]
    route.fulfill(status=200, content_type="application/json", body=json.dumps({"hourly": H}))

def elev(route):
    q = parse_qs(urlparse(route.request.url).query)
    if q["latitude"][0].startswith("41.0"): return route.fulfill(status=500, body="no")
    n = len(q["latitude"][0].split(","))
    route.fulfill(status=200, content_type="application/json", body=json.dumps({"elevation": [690, 700][:n]}))

R = []
def ok(n, c, x=""):
    R.append(("OK " if c else "FAIL") + " " + n + (" · " + str(x) if not c else ""))
    if not c: print(R[-1], flush=True)

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 360, "height": 780}, locale="es-ES", timezone_id="Europe/Madrid")
    pg = ctx.new_page(); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.on("dialog", lambda d: d.accept())
    ctx.route("**/api.open-meteo.com/v1/forecast**", wx)
    ctx.route("**/api.open-meteo.com/v1/elevation**", elev)
    for u in ["geocoding-api", "archive-api", "marine-api"]: ctx.route(f"**/{u}.open-meteo.com/**", lambda r: r.abort())
    pg.goto(APP); pg.wait_for_timeout(700)
    W = lambda ms=450: pg.wait_for_timeout(ms)
    def overflow(name):
        bad = pg.evaluate("""()=>{ const vw=document.documentElement.clientWidth, out=[];
          if(document.documentElement.scrollWidth>vw+1) out.push('page '+document.documentElement.scrollWidth);
          document.querySelectorAll('#app *, #sheet *').forEach(el=>{ const r=el.getBoundingClientRect(); if(!r.width||!r.height) return;
            const cs=getComputedStyle(el); if(cs.position==='fixed') return; if(el.closest('.whl-s,.chips,.dof-lens,svg,.pn-mly')) return;
            if(r.right>vw+1||r.left<-1) out.push((el.className&&el.className.baseVal!==undefined?el.className.baseVal:el.className||el.tagName)+' '+Math.round(r.left)+'-'+Math.round(r.right));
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
    def blk(k): pg.click(f'[data-pa="blk"][data-k="{k}"]'); W(600)
    def save(): pg.click('[data-pa="save"]'); W(600)
    def wait_al(pid, t=30000): pg.wait_for_function(f"(()=>{{ const p=S.plans.find(x=>x.id==='{pid}'); const r=plAlign(p); return r.st==='ok'||r.st==='nogeo'; }})()", timeout=t); W(300)
    def wait_sg(pid, t=30000): pg.wait_for_function(f"(()=>{{ const p=S.plans.find(x=>x.id==='{pid}'); const r=plSuggest(p); return r.st!=='busy'; }})()", timeout=t); W(300)
    def quick(k, spot):
        pg.evaluate("go('plans')"); W(); pg.click('[data-pa="new"]'); W(600)
        pg.click(f'[data-pa="qtype"][data-k="{k}"]'); W(); pg.click('[data-pa="qcreate"]'); W(800)
        if spot: pg.evaluate(f"(()=>{{ const p=plNow(); p.spot={spot}; plFix(p); persist(); render(); }})()"); W(700)
        return pg.evaluate("plNow().id")
    SP = "{name:'Cerro de prueba',sub:'Madrid',lat:40.40,lon:-3.60,tz:'Europe/Madrid'}"

    # --- Astronomía precisa (contra astropy, posición topocéntrica) ---
    ref = [("2026-12-17T16:45:00Z", 45.652, 141.015, -0.119, 238.728), ("2027-01-10T03:00:00Z", -64.181, 31.399, -51.906, 73.258), ("2027-03-04T21:40:00Z", -70.011, 349.406, -39.617, 301.223)]
    for iso, ma, mz, sa, sz in ref:
        r = pg.evaluate(f"(()=>{{ const t=Date.parse('{iso}'), m=plMoonApp(t,40.395,-3.596), s=plSunApp(t,40.395,-3.596); return [m.alt,m.az,s.geo,s.az]; }})()")
        ok(f"luna y sol precisos · {iso[:10]}", abs(r[0]-ma) < 0.06 and abs(r[1]-mz) < 0.06 and abs(r[2]-sa) < 0.03 and abs(r[3]-sz) < 0.03, (r, ma, mz, sa, sz))
    ok("refracción en el horizonte de unos 0,5°", abs(pg.evaluate("plRefr(0)") - 0.483) < 0.01)

    # --- Tipo y bloque Alineación ---
    ok("hay tipo «Luna o sol alineados»", pg.evaluate("PL_TYPES.alinear.n") == "Luna o sol alineados" and pg.evaluate("Object.keys(PL_TYPES).pop()") == "otra")
    al = quick("alinear", SP)
    ok("trae sujeto antes de la alineación", pg.evaluate("plNow().blocks.slice(0,2).join()") == "sujeto,alinear" and pg.evaluate("plNow().when.mode") == "buscar")
    ok("sin punto del sujeto pide marcarlo", "Marca dónde está el sujeto" in pg.inner_text('.pn-blk[data-k="alinear"]'))
    tgt = pg.evaluate("""(()=>{ const sp=plNow().spot, td=todayIn(sp.tz); for(let i=4;i<45;i++){ const d=addDays(td,i), m0=plM0(d,sp.tz); for(let t=m0;t<m0+864e5;t+=6e4){ const a=plMoonApp(t,sp.lat,sp.lon), b=plMoonApp(t+6e4,sp.lat,sp.lon); if(a.alt<0.39&&b.alt>=0.39&&moonOf(t).ill>0.4){ const s=plSunApp(t,sp.lat,sp.lon).alt; if(s<3&&s>-30) return {d,t,az:a.az,sun:s}; } } } return null; })()""")
    ok("hay una salida de luna de referencia", tgt is not None, tgt)
    pg.evaluate(f"(()=>{{ const p=plNow(), sj=plDest(p.spot,{tgt['az']},8); p.subject={{name:'Ermita',lat:sj.lat,lon:sj.lon,az:null,pname:'Ermita'}}; persist(); render(); }})()"); W()
    blk("alinear"); wheel("pah", 100); pg.click('[data-pa="dset"][data-f2="align.when"][data-v="any"]'); W(); save()
    ok("guarda altura y cuándo vale", pg.evaluate("[plNow().align.h,plNow().align.when].join()") == "100,any")
    wait_al(al)
    G = pg.evaluate("plAlign(plNow()).G")
    ok("relieve y curvatura en el ángulo del sujeto", G["terr"] == "ok" and 0.0 < G["lo"] < 0.06 and 0.70 < G["hi"] < 0.80 and abs(G["d"]-8000) < 30, G)
    ok("el relieve se guarda en el plan", pg.evaluate("plNow().align.terr.sp") == 690 and pg.evaluate("plNow().align.terr.sj") == 700)
    hit = pg.evaluate(f"plAlign(plNow()).hits.find(x=>x.d==='{tgt['d']}')")
    ok("encuentra la alineación de referencia", hit is not None and abs(hit["da"]) < 0.3 and abs(hit["t"]-tgt["t"]) <= 4*60000, (hit, tgt))
    n_any = pg.evaluate("plAlign(plNow()).hits.length")
    txt = pg.inner_text('.pn-blk[data-k="alinear"]')
    ok("la tarjeta resume y manda a días propuestos", "alineaci" in txt and "Días propuestos" in txt and "Calculado con la posición real" in txt, txt[:200])
    wait_sg(al)
    row = pg.locator(f'.pn-sug [data-pa="alpick"][data-d="{tgt["d"]}"]')
    if row.count() == 0:  # las propuestas van por puntuación y fecha: si la de referencia queda fuera de las 6, se usa la primera
        print("propuestas", pg.evaluate("plSuggest(plNow()).best.map(x=>[x.d,x.sc])"), "referencia", tgt["d"], flush=True)
        row = pg.locator('.pn-sug [data-pa="alpick"]').first
        dd, tt = row.get_attribute("data-d"), int(row.get_attribute("data-t"))
        hit = pg.evaluate(f"plAlign(plNow()).hits.find(x=>x.d==='{dd}'&&x.t==={tt})"); tgt = {**tgt, "d": dd}
    ok("días propuestos trae la alineación", row.count() == 1 and hit is not None)
    ok("el motivo dice cómo sale la luna", "luna saliendo detrás del sujeto" in pg.inner_text('.pn-sug'))
    row.click(); W(700)
    hm = pg.evaluate(f"hhmm({hit['t']},'Europe/Madrid')")
    ok("elegir fija día, luz «hora» y la hora exacta", pg.evaluate("plActive(plNow()).date") == tgt["d"] and pg.evaluate("plNow().light") == "hora" and pg.evaluate("plNow().fixed") == hm, pg.evaluate("[plActive(plNow()).date,plNow().light,plNow().fixed]"))
    ok("la fila queda como elegida", pg.locator('.pn-sug .pn-sel .pn-ok').count() == 1)
    ok("la ventana se calcula desde la alineación", pg.evaluate(f"hhmm(plTimes(plNow(),'{tgt['d']}').anc,'Europe/Madrid')") == hm)
    pg.evaluate(f"go('campo',{{plan:'{al}'}})"); W(700)
    ok("el modo campo enseña la alineación", "Luna detrás del sujeto a las " + hm in pg.inner_text('#app'))
    ok("Calendar lleva la alineación", "Alineación: luna detrás del sujeto a las " + hm in pg.evaluate("calTxt(plNow(),plActive(plNow())).desc"))
    pg.evaluate(f"go('plan',{{plan:'{al}',ptab:'plan'}})"); W()
    blk("alinear"); pg.click('[data-pa="dset"][data-f2="align.when"][data-v="noche"]'); W(); wheel("pai", 50); save(); W(400)
    hs = pg.evaluate("plAlign(plNow()).hits")
    ok("«de noche» y luna mínima filtran", len(hs) <= n_any and all(x["sun"] < -6 and x["ill"] >= 50 for x in hs), (len(hs), n_any))
    ok("tolerancia en grados", pg.evaluate("plAlign(plNow()).hits.every(x=>Math.abs(x.da)<=plNow().align.tol)"))
    tri = pg.evaluate("plBagList(plNow()).filter(x=>/tr[ií]pode/i.test(inv(x.id).name)).length")
    ok("la mochila pide un solo trípode", tri == 1, tri)
    blk("alinear"); back(); ok("Atrás cierra la hoja de alineación", pg.evaluate("sheetState") is None and pg.evaluate("view.screen") == "plan")

    # --- Semilla del Cerro Almodóvar con alineación ---
    pg.evaluate("go('plan',{plan:'pl_almodovar',ptab:'plan'})"); W()
    pg.click('[data-pa="addblk"]'); W(); pg.click('[data-pa="addk"][data-k="alinear"]'); W(700)
    ok("añadir alineación abre su hoja", pg.evaluate("sheetState&&sheetState.k") == "alinear"); wheel("pah", 180); save()
    wait_al("pl_almodovar", 45000)
    txt = pg.inner_text('.pn-blk[data-k="alinear"]')
    ok("las Cuatro Torres no se alinean con la luna desde el cerro", "En los próximos 12 meses la luna no pasa por detrás" in txt, txt[:300])
    nr = pg.evaluate("plAlign(plNow()).near")
    ok("dice lo más cerca y desde dónde ponerse", nr is not None and 5 < abs(nr["da"]) < 25 and pg.locator('.pn-where a[href*="google.com/maps/search"]').count() == 1, nr)
    mv = pg.evaluate("(()=>{ const p=plNow(), R=plAlign(p), W=plWhere(p,R.G,R.near); return [W.mv,W.side]; })()")
    ok("el punto alternativo está a pocos km a un lado", 0.5 < mv[0] < 6 and mv[1] in ("izquierda", "derecha"), mv)
    ok("la semilla sigue con sus 4 sesiones y su luz", pg.evaluate("[plNow().sessions.length,plNow().light,plNow().when.mode].join()") == "4,amanecer,serie")
    pg.evaluate("go('plan',{plan:'pl_almodovar',ptab:'ses'})"); W()
    ok("pestaña Sesiones intacta", pg.locator('.pn-ses').count() == 4)
    # elegir una alineación en una serie no toca la luz
    r = pg.evaluate("""(()=>{ const c=JSON.parse(JSON.stringify(plNow())); c.id='plcopy'; S.plans.push(c); const s=c.sessions.find(x=>x.id==='inv'), td=todayIn('Europe/Madrid'); let d=td; for(let i=0;i<120&&!plInWin(s,d);i++) d=addDays(d,1); plAlPick(c,d,plM0(d,'Europe/Madrid')+8*36e5); return [s.date===d,c.light]; })()""")
    ok("en una serie elige la sesión de esa ventana sin cambiar la luz", r == [True, "amanecer"], r)
    r = pg.evaluate("""(()=>{ const c=plFix(plBlank({type:'alinear',spot:{name:'X',lat:40.4,lon:-3.6,tz:'Europe/Madrid'},mode:'idea'})); S.plans.push(c); const d=addDays(todayIn('Europe/Madrid'),9); plAlPick(c,d,plM0(d,'Europe/Madrid')+20*36e5); const r=[c.when.mode,plActive(c).date===d,c.light,c.fixed]; S.plans=S.plans.filter(x=>x!==c&&x.id!=='plcopy'); persist(); return r; })()""")
    ok("una idea pasa a «Un día»", r == ["dia", True, "hora", "20:00"], r)
    r = pg.evaluate("""(()=>{ const c=plFix(plBlank({type:'alinear',spot:{name:'Sin relieve',lat:41.01,lon:-3.6,tz:'Europe/Madrid'}})); c.subject={name:'Torre',lat:41.08,lon:-3.6,az:null}; S.plans.push(c); return c.id; })()""")
    pg.evaluate(f"go('plan',{{plan:'{r}',ptab:'plan'}})"); W(1500); pg.evaluate("render()"); W(300)
    ok("sin relieve supone terreno llano", "supongo terreno llano" in pg.inner_text('.pn-blk[data-k="alinear"]'))
    pg.evaluate(f"S.plans=S.plans.filter(x=>x.id!=='{r}'); persist()")

    # --- Dime qué día con noche y temporada ---
    est = quick("estrellas", "{name:'Sierra de Gredos',sub:'Ávila',lat:40.25,lon:-5.25,tz:'Europe/Madrid'}")
    pg.evaluate("(()=>{ const p=plNow(); plMode(p,'buscar',{months:3}); if(!p.blocks.includes('temporada')) p.blocks.push('temporada'); p.season={m:[1,1,1,1,2,2,2,2,1,1,1,1],note:''}; plFix(p); persist(); render(); })()"); W()
    wait_sg(est, 45000); pg.evaluate("render()"); W()
    ds = pg.evaluate("plSuggest(plNow()).best.map(x=>x.d)")
    gaps = [abs((date.fromisoformat(a)-date.fromisoformat(b)).days) for a in ds for b in ds if a < b]
    ok("propone varios días repartidos", len(ds) >= 3 and min(gaps) >= 3, ds)
    ok("cada propuesta dice por qué", all("sin luna" in t for t in pg.locator('.pn-sgl .sub').all_inner_texts()))
    ok("cada propuesta tiene «Elegir»", pg.locator('.pn-sgl [data-pa="pick"]').count() == len(ds))
    live = pg.locator('.live > div').nth(2).inner_text()
    ok("el dock dice los días con opciones", live.split("\n")[0].strip().isdigit(), live)
    pg.locator('.pn-sgl [data-pa="pick"]').first.click(); W(700)
    ok("elegir una propuesta fija el día", pg.evaluate("plActive(plNow()).date") == ds[0] and pg.locator('.pn-sgl .pn-sel').count() == 1)
    pai = quick("paisaje", "{name:'Mirador',sub:'Madrid',lat:40.45,lon:-3.70,tz:'Europe/Madrid'}")
    pg.evaluate("(()=>{ const p=plNow(); plMode(p,'buscar',{months:3}); p.chk=['vis','low']; plFix(p); persist(); render(); })()"); W(); wait_sg(pai)
    ds = pg.evaluate("plSuggest(plNow()).best.map(x=>x.d)")
    ok("solo con previsión mira 7 días", ds and all((date.fromisoformat(d)-TODAY).days < 7 for d in ds), ds)
    pg.evaluate("(()=>{ const p=plNow(); p.blocks=[]; persist(); render(); })()"); W(600)
    ok("sin bloques calculables lo explica", "Para que te proponga días" in pg.inner_text('.pn-sug'))
    pg.evaluate("(()=>{ const p=plNow(); p.blocks=['luz','prev']; persist(); })()")

    # --- Hoy merece la pena ---
    idea = pg.evaluate("""(()=>{ const p=plFix(plBlank({type:'paisaje',spot:{name:'Mirador de prueba',sub:'Madrid',lat:40.45,lon:-3.7,tz:'Europe/Madrid'},mode:'idea'})); p.name='Atardecer en el mirador'; p.light='atardecer'; p.chk=['vis','low']; plFix(p); S.plans.push(p);
       const q=plFix(plBlank({type:'paisaje',spot:{name:'Con fecha',lat:40.45,lon:-3.7,tz:'Europe/Madrid'},mode:'dia'})); q.name='Plan con fecha'; q.chk=['vis','low']; plFix(q); S.plans.push(q); persist(); return p.id; })()""")
    pg.evaluate("go('portada')"); W(1500); pg.evaluate("render()"); W(400)
    ok("la portada avisa de lo que merece la pena", pg.locator('.pn-opp').count() == 1 and pg.locator(f'.pn-opp [data-id="{idea}"]').count() == 1)
    ok("no repite planes con fecha", "Plan con fecha" not in pg.inner_text('.pn-opp'))
    t = pg.inner_text('.pn-opp')
    ok("dice cuándo y por qué", ("hoy" in t or "mañana" in t) and "visibilidad" in t, t)
    overflow("portada con oportunidades")
    pg.click(f'.pn-opp [data-id="{idea}"]'); W(600)
    ok("tocarla abre el plan", pg.evaluate("view.screen") == "plan" and pg.evaluate("view.plan") == idea)
    back(); ok("Atrás vuelve a la portada", pg.evaluate("view.screen") == "portada")
    pg.evaluate("go('plans')"); W(); ok("también arriba en Planes de foto", pg.locator('.pn-opp').count() == 1)
    pg.evaluate(f"(()=>{{ const p=S.plans.find(x=>x.id==='{idea}'); p.thr.low=0; persist(); render(); }})()"); W()
    ok("si no merece la pena no sale", pg.locator(f'.pn-opp [data-id="{idea}"]').count() == 0)

    # --- Registro con EXIF, GPS y comparar la serie ---
    pg.evaluate("go('plan',{plan:'pl_almodovar',ptab:'log'})"); W()
    pg.click('[data-pa="log"][data-sid="inv"]'); W(600)
    pg.set_input_files("#logfile", foto("s_gps")); W(1800)
    d = pg.evaluate("(()=>{ const x=sheetState.draft; return [x.date,x.focal,x.n,x.s,x.iso,x.cam,x.lensM,!!x.ph,!!x._gps]; })()")
    ok("lee fecha, focal, diafragma, velocidad e ISO", d[:5] == ["2026-12-19", "325 mm", "f/8", "1/800", "200"], d)
    ok("lee cámara y objetivo", d[5] == "Canon EOS R7" and d[6].startswith("RF100-400"), d)
    ok("las ruedas muestran lo leído", pg.inner_text('.whl[data-k="lgf"] .whl-v') == "325 mm" and pg.inner_text('.whl[data-k="lgs"] .whl-v') == "1/800")
    ok("enseña la foto y ofrece su GPS", pg.locator('.pn-lph img').count() == 1 and pg.locator('[data-pa="loggps"]').count() == 1)
    overflow("hoja de registro con foto")
    pg.click('[data-pa="loggps"]'); W(600)
    ok("usar el GPS de la foto como punto del plan", abs(pg.evaluate("plNow().spot.lat") - 40.395) < 1e-4 and "GPS de la foto" in pg.evaluate("plNow().spot.sub"))
    pg.click('[data-pa="savelog"]'); W(800)
    lg = pg.evaluate("plSes(plNow(),'inv').log")
    ok("el registro guarda la foto sin el GPS temporal", lg["ph"]["id"].startswith("ph") and "_gps" not in lg and lg["cam"] == "Canon EOS R7")
    ok("la foto está a resolución completa en el móvil", pg.evaluate(f"phGet('{lg['ph']['id']}').then(b=>b&&b.size)") == len(base64.b64decode(FOTOS["s_gps"])))
    ok("la tarjeta del registro enseña la foto y la cámara", pg.locator('.pn-log .pn-lgi').count() == 1 and "Canon EOS R7" in pg.inner_text('.pn-log >> nth=0'))
    pg.click('.pn-log .pn-lgb'); W(700)
    ok("tocar la foto del registro la abre a tamaño completo", pg.evaluate("sheetState&&sheetState.kind") == "phview")
    back()
    ok("con una sola foto invita a comparar después", "podrás compararlas" in pg.inner_text('#app'))
    pg.click('[data-pa="log"][data-sid="oto"]'); W(600); pg.set_input_files("#logfile", foto("s_oto")); W(1500)
    ok("una foto sin GPS no ofrece el punto", pg.locator('[data-pa="loggps"]').count() == 0)
    pg.click('[data-pa="savelog"]'); W(900)
    ok("con dos fotos aparece comparar la serie", pg.locator('.pn-cmp').count() == 1 and pg.locator('.pn-cmps').count() == 2)
    W(800)
    ok("compara a resolución completa", pg.evaluate("[...document.querySelectorAll('.pn-cmp img')].every(i=>i.src.startsWith('blob:'))"))
    pg.locator('.pn-cmp').scroll_into_view_if_needed(); W(200); bx = pg.locator('.pn-cmp').bounding_box()
    pg.mouse.move(bx["x"]+bx["width"]*0.5, bx["y"]+bx["height"]/2); pg.mouse.down(); pg.mouse.move(bx["x"]+bx["width"]*0.25, bx["y"]+bx["height"]/2, steps=5); pg.mouse.up(); W(200)
    x = pg.evaluate("parseFloat(document.querySelector('.pn-cmp').style.getPropertyValue('--x'))")
    ok("arrastrar mueve la cortina", 20 < x < 30, x)
    ok("arrastrar no cambia de pestaña", pg.evaluate("view.ptab") == "log")
    pg.click('.pn-cmps >> nth=0 >> [data-sid="oto"]'); W(500)
    ok("cambiar la izquierda intercambia si coincide", pg.evaluate("[view.cmpA,view.cmpB].join()") == "oto,inv")
    pg.click('[data-pa="log"][data-sid="pri"]'); W(600); pg.set_input_files("#logfile", foto("s_no")); W(1500)
    oph = pg.evaluate("sheetState.draft.ph&&sheetState.draft.ph.id")
    ok("foto sin datos: se guarda y lo dice", pg.evaluate("!!sheetState.draft.ph") and "no trae datos de cámara" in pg.inner_text('.pn-lph'))
    back(); ok("Atrás cierra el registro y limpia la foto sin guardar", pg.evaluate("sheetState") is None and pg.evaluate(f"phGet('{oph}')") is None)
    pid = pg.evaluate("plSes(plNow(),'inv').log.ph.id")
    pg.click('[data-pa="log"][data-sid="inv"] .pn-sh'); W(600); pg.click('[data-pa="dellog"]'); W(800)
    ok("borrar el registro borra su foto", pg.evaluate(f"phGet('{pid}')") is None and pg.evaluate("!plSes(plNow(),'inv').log"))
    ok("las fotos del registro van en la copia con fotos", pg.evaluate("plAllPh(plNow()).some(x=>x.kind==='log')"))
    pdel = pg.evaluate("""(async()=>{ const c=plFix(plBlank({type:'paisaje',spot:{name:'Borrar',lat:40.4,lon:-3.6,tz:'Europe/Madrid'}})); c.name='Para borrar'; await phPut('phborrar',new Blob(['x'])); c.sessions[0].log={date:todayIn('Europe/Madrid'),ph:{id:'phborrar',kind:'log',thumb:''}}; S.plans.push(c); persist(); return c.id; })()""")
    pg.evaluate(f"go('plan',{{plan:'{pdel}',ptab:'plan'}})"); W(); pg.click('[data-pa="core"]'); W(); pg.click('[data-pa="del"]'); W(800)
    ok("borrar un plan borra las fotos del registro", pg.evaluate("phGet('phborrar')") is None)

    # --- Lugar desde el GPS de una foto ---
    pg.evaluate(f"go('plan',{{plan:'{pai}',ptab:'plan'}})"); W(); pg.click('[data-pa="core"]'); W()
    ok("la hoja del plan ofrece el GPS de una foto", pg.locator('[data-pa="gpsph"]').count() == 1)
    pg.set_input_files("#gpsfile", foto("s_no")); W(900)
    ok("sin GPS no cambia el lugar", abs(pg.evaluate("sheetState.draft.spot.lat") - 40.45) < 1e-6)
    pg.set_input_files("#gpsfile", foto("s_v")); W(1500)
    ok("toma el lugar del GPS y su zona horaria", abs(pg.evaluate("sheetState.draft.spot.lat") - 40.3961) < 1e-4 and pg.evaluate("sheetState.draft.spot.tz") == "Atlantic/Canary" and "GPS de una foto" in pg.inner_text('#sheet'))
    save(); ok("al guardar el plan usa ese punto", abs(pg.evaluate("plNow().spot.lon") + 3.5975) < 1e-4)

    # --- Línea del día ---
    pg.evaluate("go('plan',{plan:'pl_almodovar',ptab:'plan'})"); W(800)
    tl = pg.locator('.pn-blk[data-k="luz"] .pn-tl')
    ok("la luz del día lleva la línea del día", tl.count() == 1)
    lgd = pg.inner_text('.pn-blk[data-k="luz"] .pn-tlk')
    ok("marca salir, montar, ventana y luna", all(k in lgd for k in ["Sal ", "Monta ", "Ventana ", "la luna"]), lgd)
    sv = pg.locator('.pn-blk[data-k="luz"] .pn-tls').bounding_box()
    tl.scroll_into_view_if_needed(); sv = pg.locator('.pn-blk[data-k="luz"] .pn-tls').bounding_box()
    pg.mouse.move(sv["x"]+sv["width"]*0.2, sv["y"]+sv["height"]*0.4); pg.mouse.down(); pg.mouse.move(sv["x"]+sv["width"]*0.5, sv["y"]+sv["height"]*0.4, steps=6); pg.mouse.up(); W(200)
    ok("arrastrar lleva el cursor a las 12:00", pg.inner_text('.pn-blk[data-k="luz"] .pn-tlh b') == "12:00", pg.inner_text('.pn-blk[data-k="luz"] .pn-tlh b'))
    rd = pg.inner_text('.pn-blk[data-k="luz"] .pn-tlr')
    ok("a mediodía da sol, luna y sombra de 1 m", "Sol" in rd and "Luna" in rd and "Sombra de 1 m" in rd and "hacia el" in rd, rd)
    ok("arrastrar no cambia de pestaña", pg.evaluate("view.ptab") == "plan")
    pg.focus('.pn-blk[data-k="luz"] .pn-tls'); pg.keyboard.press("ArrowRight"); W(150)
    ok("con el teclado avanza 15 min", pg.inner_text('.pn-blk[data-k="luz"] .pn-tlh b') == "12:15")
    pg.evaluate("render()"); W(300)
    ok("el cursor se mantiene al repintar", pg.inner_text('.pn-blk[data-k="luz"] .pn-tlh b') == "12:15")
    pg.evaluate("go('campo',{plan:'pl_almodovar',ses:'pri'})"); W(800)
    ok("el modo campo lleva la línea del día", pg.locator('.pn-tlcard .pn-tl').count() == 1)

    # --- Un día: cambiar la fecha en la tarjeta ---
    dd = quick("paisaje", "{name:'Mirador',sub:'Madrid',lat:40.45,lon:-3.70,tz:'Europe/Madrid'}")
    pg.evaluate("(()=>{ const p=plNow(); plMode(p,'dia',{date:addDays(todayIn('Europe/Madrid'),1)}); persist(); render(); })()"); W()
    nd = (TODAY + timedelta(days=3)).isoformat()
    pick_cal('.pn-core [data-cal="single"]', nd); W(300)
    r = pg.evaluate(f"(()=>{{ const p=plNow(), s=plActive(p); return [p.when.date,s.date,s.from,s.to,!!plDays(p,plWx(p)).find(x=>x.d==='{nd}').s]; }})()")
    ok("cambiar el día mueve también su ventana", r == [nd, nd, nd[5:], nd[5:], True], r)
    pg.click('[data-pa="core"]'); W()
    ok("la hoja del plan enseña el día nuevo", pg.evaluate("sheetState.draft.when.date") == nd and pg.locator('.sheet [data-cal="single"][data-path="when.date"]').count() == 1)
    save(); ok("guardar no devuelve el día viejo", pg.evaluate("plActive(plNow()).date") == nd)

    # --- Migración, asistente y copia ---
    r = pg.evaluate("(()=>{ const p=plFix({id:'o3',name:'Viejo',type:'paisaje',spot:{name:'A',lat:40.4,lon:-3.6,tz:'Europe/Madrid'},blocks:['alinear'],sessions:[]}); return [p.blocks.join(),p.align.body,p.align.when,p.align.tol]; })()")
    ok("planes de antes reciben la alineación y el sujeto", r == ["sujeto,alinear", "luna", "baja", 1], r)
    # --- Coordenadas exactas, banda de altura, crepúsculo, escala, cota manual y guía lateral ---
    co = pg.evaluate("""(()=>[
      parseCoords("40.42056, -3.66417"),
      parseCoords("40° 25' 14'' N, 3° 39' 51'' O"),
      parseCoords("40.42056° N, 3.66417° O"),
      parseCoords("40°25.233'N 3°39.85'W"),
      parseCoords("https://www.google.com/maps/@40.38611,-3.59889,17z")
    ])()""")
    ok("parseCoords lee decimales, hemisferios, GM, GMS y enlaces de Maps",
       all(x and abs(x["lat"] - la) < 1e-3 and abs(x["lon"] - lo) < 1e-3 for x, (la, lo) in zip(co, [(40.42056, -3.66417), (40.42056, -3.66417), (40.42056, -3.66417), (40.42056, -3.66417), (40.38611, -3.59889)])), co)
    tp = pg.evaluate("""(()=>{
      const sp={name:'Cerro Almodóvar',lat:40+23/60+10/3600,lon:-(3+35/60+56/3600),tz:'Europe/Madrid'};
      const sj={name:'Torrespaña',lat:40+25/60+14/3600,lon:-(3+39/60+51/3600),az:null};
      const p=plFix(plBlank({type:'alinear',name:'Torrespaña',spot:sp,subject:sj,mode:'buscar',months:12}));
      p.gear.body='r7'; p.gear.f=400;
      p.align={...p.align,body:'luna',h0:130,h:230,tol:1.5,ill:90,when:'crep',es:726.8,sj:660};
      const G=plAlGeo(p);
      const d13=plAlDay(sp,G,p.align,'2027-12-13').find(x=>!x.up);
      const d20=plAlDay(sp,G,p.align,'2027-01-20').find(x=>!x.up);
      const sc=plAlScale(p,G,d13&&d13.t);
      const lt20=plLatTxt(p,G,d20);
      return {G:{lo:+G.lo.toFixed(2),hi:+G.hi.toFixed(2),mpd:Math.round(G.mpd),man:G.man},
        ok13:d13?plAlOk(p.align,d13):false, ok20crep:d20?plAlOk(p.align,d20):null,
        ok20baja:d20?plAlOk({...p.align,when:'baja'},d20):null,
        win13:d13?plAlWinTxt(d13,sp.tz):'', sc, lt20};
    })()""")
    ok("banda 130-230 m y cota manual: elevación +0,5° a +1,4° y 117 m/°",
       0.45 <= tp["G"]["lo"] <= 0.56 and 1.30 <= tp["G"]["hi"] <= 1.42 and 115 <= tp["G"]["mpd"] <= 119 and tp["G"]["man"], tp["G"])
    ok("filtro Crepúsculo acepta 13 dic 2027 y descarta noche cerrada del 20 ene",
       tp["ok13"] is True and tp["ok20crep"] is False and tp["ok20baja"] is True and "–" in tp["win13"], tp)
    ok("escala lunar (~61 m) y guía lateral con rumbo cardinal (SO)",
       57 <= tp["sc"]["disc"] <= 66 and "400 mm" in tp["sc"]["fTxt"] and "SO" in tp["lt20"] and "117 m" in tp["lt20"], tp)
    # --- Perfil 2D, relieve intermedio y múltiples intentos con Calendar ---
    v19 = pg.evaluate("""(()=>{
      const sp={name:'Cerro Almodóvar',lat:40+23/60+10/3600,lon:-(3+35/60+56/3600),tz:'Europe/Madrid'};
      const sj={name:'Torrespaña',lat:40+25/60+14/3600,lon:-(3+39/60+51/3600),az:null};
      const p=plFix(plBlank({type:'alinear',name:'Perfil test',spot:sp,subject:sj,mode:'buscar',months:14}));
      p.gear.body='r7'; p.gear.f=400;
      p.align={...p.align,body:'luna',h0:130,h:232,tol:1.5,ill:90,when:'crep',es:726.8,sj:660};
      const k=plTerrKey(p), G=plAlGeo(p), d13=plAlDay(sp,G,p.align,'2027-12-13').find(x=>!x.up);
      p.align.prof={k,e:[715,690,675,665,660,655,650,645,645,648,650,652,655,658,659]};
      const clearObs=plProfObs(p,G), svgClear=plAlProfSvg(p,G,d13,{i:0,n:2,d:d13.d,t:d13.t});
      p.align.prof={k,e:[720,710,700,695,710,740,780,765,730,705,690,680,675,670,665]};
      const blkObs=plProfObs(p,G), svgBlk=plAlProfSvg(p,G,d13);
      p.blocks=['sujeto','alinear','prev']; p.chk=['vis'];
      const td=todayIn(sp.tz), hrs=Array.from({length:24},(_,h)=>`${td}T${String(h).padStart(2,'0')}:00`);
      const W={st:'ok',time:hrs,vis:hrs.map(()=>48000),low:hrs.map(()=>0),tot:hrs.map(()=>0),mid:hrs.map(()=>0),high:hrs.map(()=>0),rain:hrs.map(()=>0),pr:hrs.map(()=>0),hum:hrs.map(()=>50),gust:hrs.map(()=>5),wspd:hrs.map(()=>4),wdir:hrs.map(()=>300)};
      const evNoAl=plEval(p,p.sessions[0],td,W);
      p.sessions=[{id:'s1',label:'Principal',from:'01-21',to:'01-21',date:'2027-01-21',fixed:'07:43',status:'planificada',ticks:{}}];
      plAlAdd(p,'2027-12-13',d13.t);
      const t1=plTimes(p,'2027-01-21',p.sessions[0]), t2=plTimes(p,'2027-12-13',p.sessions[1]);
      return {
        clear:clearObs&&!clearObs.blocks, blk:blkObs&&blkObs.blocks&&blkObs.blockedM>100,
        hasProf:svgClear.includes('pn-prof')&&svgClear.includes('pf-disc')&&svgClear.includes('pn-profb')&&!svgClear.includes('pf-obs'),
        hasObsSvg:svgBlk.includes('pf-obs'),
        evBad:evNoAl&&evNoAl.lvl==='bad'&&evNoAl.items.some(i=>i.k==='align'&&i.l==='bad'),
        nSes:p.sessions.length, hasSesTab:plTabs(p).some(x=>x[0]==='ses'),
        h1:t1?hhmm(t1.anc,sp.tz):'', h2:t2?hhmm(t2.anc,sp.tz):'',
        hasSyncAll:plTabSes(p).includes('calsyncall')
      };
    })()""")
    ok("perfil 2D SVG con selector, relieve intermedio y previsión coherente con alineación",
       v19["clear"] and v19["blk"] and v19["hasProf"] and v19["hasObsSvg"] and v19["evBad"], v19)
    ok("múltiples fechas de alineación crean intentos con hora propia, abren Sesiones y ofrecen Calendar múltiple",
       v19["nSes"] == 2 and v19["hasSesTab"] and v19["h1"] == "07:43" and v19["h2"] != "07:43" and v19["hasSyncAll"], v19)
    ok("la alineación va en la copia de seguridad", '"align":{' in pg.evaluate("JSON.stringify({datos:S})"))
    pg.evaluate("go('plans')"); W(); pg.click('[data-pa="new"]'); W(); pg.click('[data-pa="qtype"][data-k="alinear"]'); W(); pg.click('[data-pa="qwiz"]'); W()
    ok("el asistente pide el sujeto para alinear", "subject" in pg.evaluate("plwSteps(plw)"))
    back(); back()

    # --- Oscuro y 320 px ---
    for night in ["on", None]:
        if night: pg.evaluate("S.ui.night='on'")
        else: pg.evaluate("S.ui.night=undefined"); pg.set_viewport_size({"width": 320, "height": 640})
        tag = "oscuro" if night else "320 px"
        for pid in [al, "pl_almodovar", est]:
            pg.evaluate(f"go('plan',{{plan:'{pid}',ptab:'plan'}})"); W(900); overflow(f"{tag} · {pid[:8]}")
        pg.evaluate("go('plan',{plan:'pl_almodovar',ptab:'log'})"); W(900); overflow(f"{tag} · registro y comparar")
        pg.evaluate(f"go('plan',{{plan:'{al}',ptab:'plan'}})"); W(); blk("alinear"); overflow(f"{tag} · hoja de alineación"); back()
        pg.evaluate("go('campo',{plan:'pl_almodovar',ses:'pri'})"); W(900); overflow(f"{tag} · campo")
        pg.evaluate(f"(()=>{{ const p=S.plans.find(x=>x.id==='{idea}'); p.thr.low=30; persist(); }})()"); pg.evaluate("go('portada')"); W(900); overflow(f"{tag} · portada")
    pg.evaluate(f"go('plan',{{plan:'{al}',ptab:'plan'}})"); W(900)
    pg.screenshot(path=os.path.join(OUT, "planes3_alineacion.png"), full_page=True)
    ok("sin errores", not errs, errs)
    print("\n".join(r for r in R if r.startswith("OK")))
    import sys; sys.exit(1 if any(r.startswith("FAIL") for r in R) else 0)
