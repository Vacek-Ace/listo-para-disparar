"""Planes de foto, bloques de la fase 2: cielo nocturno, evento, personas, permisos, temporada, lista de tomas,
mochila del plan, tormenta y mareas; tipos nuevos, asistente con sus pasos, modo campo, Calendar, Atrás y desbordes."""
import json, math, os, pathlib, tempfile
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
    for k in hv:   # días cíclicos desde ayer: 0 tranquilo, 1 algo inestable, 2 tormenta por la tarde
        if k == "cape": H[k] = [[50, 600, 1800][(i//24) % 3] if 14 <= i % 24 <= 20 else 20 for i in range(n)]
        elif k == "weather_code": H[k] = [95 if (i//24) % 3 == 2 and 17 <= i % 24 <= 19 else 3 for i in range(n)]
        elif k == "visibility": H[k] = [30000]*n
        else: H[k] = [[10, 20, 40][(i//24) % 3] for i in range(n)]
    route.fulfill(status=200, content_type="application/json", body=json.dumps({"hourly": H}))

def marine(route):
    q = parse_qs(urlparse(route.request.url).query); hv = q.get("hourly", [""])[0].split(",")
    d0 = TODAY - timedelta(days=1); times = [f"{(d0+timedelta(days=d)).isoformat()}T{h:02d}:00" for d in range(9) for h in range(24)]
    H = {"time": times}
    for k in hv:
        if k == "sea_level_height_msl": H[k] = [round(1.6*math.sin(2*math.pi*i/12.42), 2) for i in range(len(times))]
        elif k == "wave_direction": H[k] = [300]*len(times)
        elif "period" in k: H[k] = [11]*len(times)
        else: H[k] = [1.2]*len(times)
    route.fulfill(status=200, content_type="application/json", body=json.dumps({"latitude": float(q["latitude"][0]), "longitude": float(q["longitude"][0]), "utc_offset_seconds": 3600, "hourly": H}))

R = []
def ok(n, c, x=""):
    R.append(("OK " if c else "FAIL") + " " + n + (" · " + str(x) if not c else ""))
    if not c: print(R[-1], flush=True)

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 360, "height": 780}, locale="es-ES", timezone_id="Europe/Madrid")
    pg = ctx.new_page(); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    ctx.route("**/api.open-meteo.com/v1/forecast**", wx)
    ctx.route("**/api.open-meteo.com/v1/elevation**", lambda r: r.fulfill(status=200, content_type="application/json", body='{"elevation":[5]}'))
    ctx.route("**/marine-api.open-meteo.com/**", marine)
    for u in ["geocoding-api", "archive-api"]: ctx.route(f"**/{u}.open-meteo.com/**", lambda r: r.abort())
    pg.goto(APP); pg.wait_for_timeout(700)
    W = lambda ms=450: pg.wait_for_timeout(ms)
    def overflow(name):
        bad = pg.evaluate("""()=>{ const vw=document.documentElement.clientWidth, out=[];
          if(document.documentElement.scrollWidth>vw+1) out.push('page '+document.documentElement.scrollWidth);
          document.querySelectorAll('#app *, #sheet *').forEach(el=>{ const r=el.getBoundingClientRect(); if(!r.width||!r.height) return;
            const cs=getComputedStyle(el); if(cs.position==='fixed') return; if(el.closest('.whl-s,.chips,.dof-lens,.pn-mly')) return;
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
    GRE = "{name:'Sierra de Gredos',sub:'Ávila',lat:40.25,lon:-5.25,tz:'Europe/Madrid'}"
    CAD = "{name:'Caños de Meca',sub:'Cádiz',lat:36.18,lon:-6.0,tz:'Europe/Madrid'}"
    def quick(k, spot=GRE):
        pg.evaluate("go('plans')"); W(); pg.click('[data-pa="new"]'); W(600)
        pg.click(f'[data-pa="qtype"][data-k="{k}"]'); W(); pg.click('[data-pa="qcreate"]'); W(800)
        if spot: pg.evaluate(f"(()=>{{ const p=plNow(); p.spot={spot}; plFix(p); persist(); render(); }})()"); W(700)
        return pg.evaluate("plNow().id")

    # --- Tipos nuevos ---
    T = pg.evaluate("JSON.stringify(Object.keys(PL_TYPES))")
    ok("tipos nuevos y «otra» al final", all(k in json.loads(T) for k in ["costa", "tormenta", "retrato", "evento", "fauna", "macro", "estudio"]) and json.loads(T)[-1] == "otra", T)
    ok("25 bloques en 4 grupos", pg.evaluate("Object.keys(PL_BLK).length") == 25 and pg.evaluate("Object.values(PL_BLK).every(B=>PL_BG.some(g=>g[0]===B.g))"))
    pg.evaluate("go('plans')"); W(); pg.click('[data-pa="new"]'); W(600)
    ok("hoja rápida con todos los tipos", pg.locator('.sheet [data-pa="qtype"]').count() == len(json.loads(T)))
    overflow("hoja rápida con tipos nuevos"); back()
    for k in ["costa", "tormenta", "retrato", "evento", "fauna", "macro", "estudio"]:
        quick(k, None if k == "estudio" else GRE)
        bl = pg.evaluate("plNow().blocks"); tb = pg.evaluate(f"PL_TYPES['{k}'].blocks")
        ok(f"{k}: trae sus bloques", bl == tb and pg.locator('.pn-blk[data-k]').count() == len(tb), (bl, tb))
        overflow("plan " + k)
        pg.evaluate("S.plans=S.plans.filter(x=>x.id!==plNow().id); persist(); go('plans')"); W(300)

    # --- Cielo nocturno ---
    quick("estrellas")
    ok("estrellas trae el cielo nocturno", "noche" in pg.evaluate("plNow().blocks"))
    t = pg.inner_text('.pn-blk[data-k="noche"]')
    ok("tarjeta: noche, luna y horas oscuras", "Noche" in t and "Luna" in t and "Oscuras" in t and "Centro galáctico" in t, t[:200])
    gc = pg.evaluate("(()=>{ const N=plNight(plNow(),'2027-07-10'); return N&&N.gcA?[Math.round(N.gcBest.alt),Math.round(N.gcBest.az)]:null; })()")
    ok("centro galáctico en julio: unos 20° al sur", gc and 15 <= gc[0] <= 26 and 150 <= gc[1] <= 215, gc)
    n0 = pg.evaluate("(()=>{ const N=plNight(plNow(),'2027-07-10'); return [hhmm(N.n0.t,'Europe/Madrid'),hhmm(N.n1.t,'Europe/Madrid')]; })()")
    ok("noche cerrada de julio pasada la medianoche corta", n0[0] >= "23:00" and n0[1] <= "05:30", n0)
    if TODAY.month in (11, 12, 1):
        has_nx = pg.evaluate("plNightNext(plNow(), 1).length > 0")
        ok("en invierno avisa de cuándo vuelve el centro galáctico", ("Próximas noches buenas" if has_nx else "vuelve hacia") in t, t[-200:])
    blk("noche"); ok("hoja: sin campos de número", pg.locator('.sheet input[type=number]').count() == 0 and pg.locator('[data-plw="pbo"]').count() == 1)
    pg.click('.sheet .pn-sg button:has-text("No hace falta")'); W(); wheel("pbo", 4); overflow("hoja cielo nocturno"); save()
    ok("guardar cielo nocturno", pg.evaluate("[plNow().night.gc,plNow().night.bortle].join()") == "false,4" and "Bortle 4" in pg.inner_text('.pn-blk[data-k="noche"]') and "Centro galáctico" not in pg.inner_text('.pn-blk[data-k="noche"]'))
    ok("mochila de nocturna con linterna", any("interna" in pg.evaluate(f"inv('{x}').name") for x in pg.evaluate("plBagList(plNow()).map(x=>x.id)")))
    estr = pg.evaluate("plNow().id")

    # --- Mareas y oleaje ---
    costa = quick("costa", CAD); W(900); pg.evaluate("render()"); W(500)
    t = pg.inner_text('.pn-blk[data-k="mareas"]')
    ok("mareas: pleamar y bajamar del día", "Pleamar" in t and "Bajamar" in t, t[:200])
    ok("curva de marea con la ventana", pg.locator('.pn-blk[data-k="mareas"] svg.pn-tide polyline').count() == 1 and pg.locator('.pn-blk[data-k="mareas"] .pn-tw').count() == 1)
    ok("olas y mar de fondo a la hora del plan", "Olas" in t and "1,2 m" in t and "del NO" in t and "Mar de fondo" in t, t)
    ok("aviso de que es orientativo", "no sirve para navegar" in t)
    blk("mareas"); pg.click('.sheet .pn-sg button:has-text("Alta")'); W(); overflow("hoja mareas"); save()
    ok("marea buscada", pg.evaluate("plNow().sea.goal") == "alta" and "buscas marea alta" in pg.inner_text('.pn-blk[data-k="mareas"]'))
    ok("veredicto de la marea con color", pg.locator('.pn-blk[data-k="mareas"] .pn-dir .pn-dot').count() == 1)
    overflow("plan costa")
    # mochila
    L = pg.evaluate("plBagList(plNow()).map(x=>x.id)")
    ok("mochila de costa: trípode grande, funda y ND", "ko234" in L and "rain_pgy" in L and any(x.startswith("f55nd") for x in L), L)
    ok("filtros de mochila respetan la rosca del objetivo", pg.evaluate("(()=>{ const p=plFix(plBlank({type:'costa',spot:{name:'C',lat:36.2,lon:-6,tz:'Europe/Madrid'}})); p.gear.lens='s1740'; const ids=plBagList(p).map(x=>x.id); return ids.includes('f67cpl')&&ids.every(id=>inv(id).size!==55); })()"))
    blk("mochila"); ok("hoja mochila: sugeridos y tu inventario", pg.locator('.sheet [data-pa="btg"][data-sug="1"]').count() == len(L) and pg.locator('.sheet [data-pa="btg"][data-sug=""]').count() > 10)
    pg.click('[data-pa="btg"][data-id="rain_pgy"]'); W(); pg.click('[data-pa="btg"][data-id="f67uv"]'); W()
    ok("tocar no salta la hoja", pg.evaluate("sheetState.kind") == "plblk" and pg.locator('[data-pa="btg"][data-id="f67uv"].on').count() == 1)
    overflow("hoja mochila"); save()
    L2 = pg.evaluate("plBagList(plNow()).map(x=>x.id)")
    ok("quitar sugerido y añadir del inventario", "rain_pgy" not in L2 and "f67uv" in L2 and "UV 67" in pg.inner_text('.pn-blk[data-k="mochila"]'), L2)
    pg.locator('.pn-blk[data-k="mochila"] [data-pa="bag"]').click(); W(800)
    ok("Preparar mochila mete el material del plan", pg.evaluate("view.screen") == "outing" and pg.evaluate("!!(S.quick.items.ko234&&S.quick.items.f67uv)"))
    back(); ok("Atrás vuelve al plan", pg.evaluate("view.screen") == "plan")

    # --- Tormenta ---
    torm = quick("tormenta"); W(800); pg.evaluate("render()"); W(400)
    ok("tormenta: 7 días", pg.locator('.pn-blk[data-k="tormenta"] .pn-str').count() == 7)
    t = pg.inner_text('.pn-blk[data-k="tormenta"]')
    ok("día de tormenta con horas y CAPE", "Alto" in t and "14–21 h" in t and "CAPE 1800" in t, t[:300])
    ok("buscas tormenta: alto en verde", pg.locator('.pn-blk[data-k="tormenta"] .pn-lv.ok:has-text("Alto")').count() >= 1)
    ok("regla 30/30", "30/30" in t)
    tom = (TODAY + timedelta(days=1)).isoformat()
    ev = pg.evaluate(f"JSON.stringify((plEval(plNow(),null,'{tom}',plWx(plNow()))||{{items:[]}}).items.map(x=>x.k))")
    ok("el semáforo incluye la tormenta", "storm" in json.loads(ev), ev)
    blk("tormenta"); pg.click('.sheet .pn-sg button:has-text("Quiero evitarla")'); W(); overflow("hoja tormenta"); save()
    ok("evitar tormenta: alto en rojo", pg.evaluate("plNow().storm.goal") == "evitar" and pg.locator('.pn-blk[data-k="tormenta"] .pn-lv.bad:has-text("Alto")').count() >= 1)
    pg.evaluate(f"go('campo',{{plan:'{torm}'}})"); W(); ok("modo campo con la regla de seguridad", "Regla 30/30" in pg.inner_text("#app")); back()

    # --- Temporada ---
    quick("fauna")
    blk("temporada"); ok("hoja con 12 meses", pg.locator('.sheet [data-pa="mon"]').count() == 12)
    pg.click('[data-pa="mon"][data-i="8"]'); W(); pg.click('[data-pa="mon"][data-i="8"]'); W(); pg.click('[data-pa="mon"][data-i="9"]'); W()
    pg.fill('[data-f="season.note"]', "Berrea"); pg.click('[data-pa="mon"][data-i="10"]'); W()
    ok("tocar meses no borra lo escrito", pg.input_value('[data-f="season.note"]') == "Berrea")
    overflow("hoja temporada"); save()
    m = pg.evaluate("plNow().season.m.slice(8,11).join()")
    ok("meses guardados", m == "2,1,1" and pg.evaluate("plNow().season.note") == "Berrea", m)
    ok("tarjeta con la tira de meses", pg.locator('.pn-blk[data-k="temporada"] .pn-mon').count() == 12 and pg.locator('.pn-blk[data-k="temporada"] .pn-mon.now').count() == 1)
    cm = TODAY.month - 1; t = pg.inner_text('.pn-blk[data-k="temporada"]')
    ok("dice si estás en temporada", ("Temporada" in t) if cm in (8, 9, 10) else ("Empieza en sep" in t or "Fuera de temporada" in t), t)
    ev = pg.evaluate(f"JSON.stringify((plEval(plNow(),null,'{tom}',plWx(plNow()))||{{items:[]}}).items.filter(x=>x.k==='season'))")
    ok("el semáforo incluye la temporada", len(json.loads(ev)) == 1, ev)

    # --- Personas, permisos y tomas (retrato) ---
    retr = quick("retrato")
    blk("personas"); pg.fill('[data-f="pplTxt"]', "Ana García | 600 123 456\nLuis | luis@example.com"); pg.fill('[data-f="ppl.meet"]', "18:30"); pg.fill('[data-f="ppl.place"]', "Parking norte")
    overflow("hoja personas"); save()
    ok("personas guardadas", pg.evaluate("plNow().ppl.list.length") == 2 and pg.evaluate("plNow().ppl.meet") == "18:30")
    ok("llamar y escribir", pg.locator('.pn-blk[data-k="personas"] a[href="tel:600123456"]').count() == 1 and pg.locator('.pn-blk[data-k="personas"] a[href="mailto:luis@example.com"]').count() == 1)
    due = (TODAY + timedelta(days=5)).isoformat()
    blk("permisos"); pg.fill('[data-f="permTxt"]', "Permiso del parque | https://example.com\nAutorización de la finca"); pick_cal('.sheet [data-cal="single"][data-path="perm.due"]', due); overflow("hoja permisos"); save()
    ok("permisos guardados por pedir", pg.evaluate("plNow().perm.items.map(x=>x.st).join()") == "pend,pend" and pg.evaluate("plNow().perm.items[0].url") == "https://example.com")
    ok("aviso de fecha límite cercana", pg.locator('.pn-blk[data-k="permisos"] .pn-warn').count() == 1 and "quedan 5 días" in pg.inner_text('.pn-blk[data-k="permisos"]'))
    pg.click('.pn-blk[data-k="permisos"] [data-pa="permst"][data-i="0"]'); W()
    ok("tocar el estado lo cambia", pg.evaluate("plNow().perm.items[0].st") == "ped" and "Pedido" in pg.inner_text('.pn-blk[data-k="permisos"]'))
    blk("permisos"); save(); ok("editar la lista conserva el estado", pg.evaluate("plNow().perm.items[0].st") == "ped")
    blk("tomas"); pg.fill('[data-f="shotsTxt"]', "Plano general a contraluz\nDetalle de manos\nRetrato cerrado"); overflow("hoja tomas"); save()
    ok("tres tomas", pg.locator('.pn-blk[data-k="tomas"] [data-pa="stick"]').count() == 3 and "0 de 3" in pg.inner_text('.pn-blk[data-k="tomas"]'))
    pg.click('.pn-blk[data-k="tomas"] [data-pa="stick"][data-i="1"]'); W()
    ok("marcar toma", "1 de 3" in pg.inner_text('.pn-blk[data-k="tomas"]') and pg.evaluate("plTickSes(plNow()).ticks.s1") == 1)
    d = pg.evaluate("calTxt(plNow(),plTickSes(plNow())).desc")
    ok("aviso de Calendar con quedada, tomas y permisos", "Quedada a las 18:30 en Parking norte con Ana García, Luis" in d and "☐ Retrato cerrado" in d and "Permisos pendientes" in d, d)
    overflow("plan retrato")
    pg.evaluate(f"go('campo',{{plan:'{retr}'}})"); W()
    tx = pg.inner_text("#app")
    ok("modo campo: personas, tomas y permisos", "Ana García" in tx and "Detalle de manos" in tx and "Permisos sin confirmar" in tx)
    pg.click('#app [data-pa="stick"][data-i="2"]'); W()
    ok("marcar toma en campo", pg.evaluate("plTickSes(plNow()).ticks.s2") == 1)
    overflow("modo campo retrato"); back()

    # --- Evento ---
    evp = quick("evento")
    ok("evento: hora fija", pg.evaluate("plNow().when.mode") == "fija" and pg.evaluate("plNow().light") == "hora")
    blk("evento"); pg.fill('[data-f="ev.name"]', "Eclipse total"); pg.fill('[data-f="fixed"]', "19:27"); wheel("pdu", 2); pg.fill('[data-f="ev.url"]', "https://example.com")
    overflow("hoja evento"); save()
    ok("evento guardado", pg.evaluate("[plNow().ev.name,plNow().fixed,plNow().ev.dur,plNow().light].join()") == "Eclipse total,19:27,2,hora")
    ok("la ficha usa el nombre del evento como hora", "Eclipse total" in pg.inner_text(".pn-core") and "19:27" in pg.inner_text(".pn-core"))
    blk("evento"); pg.click('.sheet .pn-sg button:has-text("La luz elegida")'); W(); save()
    ok("sin anclar al evento vuelve a una luz", pg.evaluate("plNow().ev.anchor") is False and pg.evaluate("plNow().light") != "hora" and "luz elegida" in pg.inner_text('.pn-blk[data-k="evento"]'))
    ok("cambiar la luz en un plan de evento no vuelve a hora fija", pg.evaluate("(()=>{ const p=plFix(plBlank({type:'evento',spot:{name:'M',lat:40.4,lon:-3.7,tz:'Europe/Madrid'}})); const d=plDraftPlan(p); d.when.mode='dia'; d.light='atardecer'; plApplyDraft(p,d); return p.light==='atardecer'&&p.ev.anchor===false; })()"))

    # --- Asistente con pasos de personas y evento ---
    pg.evaluate("go('plans')"); W(); pg.click('[data-pa="new"]'); W(); pg.click('[data-pa="qtype"][data-k="retrato"]'); W(); pg.click('[data-pa="qwiz"]'); W()
    st = pg.evaluate("plwSteps(plw)")
    ok("asistente de retrato pregunta por las personas", "people" in st and "event" not in st, st)
    while pg.evaluate("plwSteps(plw)[plw.step]") != "people": pg.click('[data-pa="wnext"]'); W(300)
    pg.fill('[data-w="pplTxt"]', "Marta | 611 222 333\nJon"); pg.fill('[data-w="ppl.meet"]', "19:00"); overflow("asistente · personas")
    pg.go_back(); W(); pg.click('[data-pa="wnext"]'); W()
    ok("Atrás y adelante conserva las personas", pg.input_value('[data-w="pplTxt"]').startswith("Marta"))
    while pg.locator('[data-pa="wnext"]').inner_text() != "Crear plan": pg.click('[data-pa="wnext"]'); W(300)
    pg.click('[data-pa="wnext"]'); W(800)
    ok("plan del asistente con personas", pg.evaluate("plNow().ppl.list.map(x=>x.n).join()") == "Marta,Jon" and pg.evaluate("plNow().ppl.meet") == "19:00")
    pg.evaluate("go('plans')"); W(); pg.click('[data-pa="new"]'); W(); pg.click('[data-pa="qtype"][data-k="evento"]'); W(); pg.click('[data-pa="qwiz"]'); W()
    while pg.evaluate("plwSteps(plw)[plw.step]") != "event": pg.click('[data-pa="wnext"]'); W(300)
    pg.fill('[data-w="ev.name"]', "Procesión"); pg.fill('[data-w="fixed"]', "21:15"); overflow("asistente · evento")
    while pg.locator('[data-pa="wnext"]').inner_text() != "Crear plan": pg.click('[data-pa="wnext"]'); W(300)
    pg.click('[data-pa="wnext"]'); W(800)
    ok("plan del asistente con evento", pg.evaluate("[plNow().ev.name,plNow().fixed,plNow().light].join()") == "Procesión,21:15,hora")

    # --- Hojas: Atrás, añadir y migración ---
    pg.evaluate(f"go('plan',{{plan:'{retr}',ptab:'plan'}})"); W()
    for k in pg.evaluate("plNow().blocks"):
        blk(k); back(); ok("Atrás cierra " + k, pg.evaluate("sheetState") is None and pg.evaluate("view.screen") == "plan")
    pg.click('[data-pa="addblk"]'); W()
    ok("añadir ofrece los bloques nuevos", all(pg.locator(f'[data-pa="addk"][data-k="{k}"]').count() == 1 for k in ["noche", "mareas", "tormenta", "temporada", "mochila"]))
    pg.click('[data-pa="addk"][data-k="noche"]'); W(600)
    ok("añadir cielo nocturno no abre hoja", pg.evaluate("sheetState") is None and pg.locator('.pn-blk[data-k="noche"]').count() == 1)
    old = pg.evaluate("""(()=>{ const p=plFix({id:'o1',name:'Viejo',type:'paisaje',spot:{name:'A',lat:40.4,lon:-3.6,tz:'Europe/Madrid'},blocks:['luz'],sessions:[]}); return JSON.stringify([p.night.gc,p.storm.goal,p.season.m.length,p.perm.items,p.shots,p.bag]); })()""")
    ok("planes de antes reciben los campos nuevos", json.loads(old) == [True, "evitar", 12, [], [], {"add": [], "skip": []}], old)
    tp = pg.evaluate("plFix(plBlank({type:'tormenta'})).storm.goal")
    ok("tipo tormenta busca tormenta", tp == "buscar")

    # --- Oscuro y 320 px ---
    pg.evaluate("S.ui.night='on'");
    for pid in [costa, torm, retr]:
        pg.evaluate(f"go('plan',{{plan:'{pid}',ptab:'plan'}})"); W(600); overflow("oscuro · " + pid[:6])
    pg.evaluate("S.ui.night=undefined")
    pg.set_viewport_size({"width": 320, "height": 640}); W()
    for pid in [costa, torm, retr, estr]:
        pg.evaluate(f"go('plan',{{plan:'{pid}',ptab:'plan'}})"); W(600); overflow("320 px · " + pid[:6])
    pg.evaluate(f"go('plan',{{plan:'{retr}',ptab:'plan'}})"); W()
    for k in ["personas", "permisos", "tomas", "temporada" if False else "luz"]:
        blk(k); overflow("320 px · hoja " + k); back()
    pg.evaluate(f"go('plan',{{plan:'{costa}',ptab:'plan'}})"); W(); blk("mochila"); overflow("320 px · hoja mochila"); back()
    pg.evaluate(f"go('campo',{{plan:'{retr}'}})"); W(); overflow("320 px · campo retrato")
    pg.screenshot(path=os.path.join(OUT, "planes2_campo.png"), full_page=True)
    ok("sin errores", not errs, errs)
    print("\n".join(r for r in R if r.startswith("OK")))
    import sys; sys.exit(1 if any(r.startswith("FAIL") for r in R) else 0)
