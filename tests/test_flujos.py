import json
from playwright.sync_api import sync_playwright
import os, pathlib, tempfile
APP = pathlib.Path(os.environ.get("LPD_APP", pathlib.Path(__file__).resolve().parent.parent / "index.html")).resolve().as_uri()
OUT = os.environ.get("LPD_OUT", tempfile.gettempdir())
R=[]
def ok(name,cond,extra=""): R.append(("OK " if cond else "FAIL")+" "+name+(" · "+str(extra) if extra and not cond else ""))
with sync_playwright() as p:
    b=p.chromium.launch(); ctx=b.new_context(viewport={"width":390,"height":844},has_touch=True,is_mobile=True,accept_downloads=True); pg=ctx.new_page(); errs=[]; pg.on("pageerror",lambda e:errs.append(str(e)))
    pg.route("**/*open-meteo.com/**",lambda r:r.abort())
    pg.goto(APP); pg.wait_for_timeout(700)
    W=lambda ms=350: pg.wait_for_timeout(ms)
    # 1 wizard create trip
    n0=pg.evaluate("S.trips.length"); pg.click('[data-nav="home"]'); W(); pg.click('[data-act="newtrip"]'); W()
    pg.fill('#wname','Prueba')
    for i in range(11):
        if pg.locator('#wstart').count():
            pg.click('#wstart'); W(200)
            pg.evaluate("calState.y=2027;calState.m=4;renderCal()"); W(100)
            pg.click('[data-ca="day"][data-v="2027-05-10"]'); W(100)
            pg.click('[data-ca="day"][data-v="2027-05-14"]'); W(100)
            pg.click('[data-ca="ok"]'); W(200)
        if pg.locator('[data-wty]').count() and not pg.locator('[data-wty].on').count(): pg.locator('[data-wty]').nth(0).click(); pg.locator('[data-wty]').nth(2).click()
        pg.click('[data-act="wiznext"]'); W(300)
        if pg.evaluate("view.screen")!="wiz": break
    ok("asistente crea viaje", pg.evaluate("S.trips.length")==n0+1 and pg.evaluate("view.screen")=="trip", pg.evaluate("view.screen"))
    tid=pg.evaluate("view.trip"); ok("viaje con salidas", pg.evaluate("tripNow().outings.length")>=2, pg.evaluate("tripNow().outings.length"))
    ok("viaje guarda fecha", pg.evaluate("tripNow().start")=="2027-05-10")
    # 2 add outing, open, toggle lens, mount, prep
    no=pg.evaluate("tripNow().outings.length"); pg.click('[data-act="addout"]'); W(400)
    if pg.evaluate("sheetState&&sheetState.kind"): pg.locator('.sheet [data-newout]').first.click(); W(500)
    pg.evaluate("closeSheet()")
    ok("añadir salida", pg.evaluate("tripNow().outings.length")==no+1 or pg.evaluate("view.screen")=="outing")
    pg.evaluate(f"go('outing',{{trip:'{tid}',out:tripNow().outings[0].id,quick:0,step:3}})"); W(600)
    before=pg.evaluate("Object.keys(outNow().items).length")
    pg.locator('.tile[data-tog]').first.click(); W(400)
    ok("marcar objetivo", pg.evaluate("Object.keys(outNow().items).length")!=before)
    pg.evaluate("gotoStep(1)"); W(400); pg.locator('[data-bag]:not(.on)').first.click(); W(400); ok("elegir bolsa", pg.evaluate("!!outNow().bag"))
    pg.evaluate("go('prep')"); W(500); k=pg.locator('[data-load], .crow').count()
    first=pg.locator('#app [data-load]').first
    if first.count(): first.click(); W(300)
    ok("preparar marca", pg.evaluate("Object.keys(outNow().loaded).length")>=1, k)
    # 3 long press outing -> duplicate
    pg.evaluate(f"go('trip',{{trip:'{tid}',tab:'salidas'}})"); W(500); cdp=ctx.new_cdp_session(pg)
    bb=pg.locator('.card.outing').first.bounding_box(); cdp.send("Input.dispatchTouchEvent",{"type":"touchStart","touchPoints":[{"x":bb["x"]+50,"y":bb["y"]+20}]}); W(700); cdp.send("Input.dispatchTouchEvent",{"type":"touchEnd","touchPoints":[]}); W(400)
    ok("pulsación larga abre menú", pg.evaluate("sheetState&&sheetState.kind")=="outmenu")
    n=pg.evaluate("tripNow().outings.length"); pg.click('.sheet [data-act="dupout"]'); W(400); ok("duplicar salida", pg.evaluate("tripNow().outings.length")==n+1)
    # 4 maleta tick
    pg.evaluate(f"go('trip',{{trip:'{tid}',tab:'maleta'}})"); W(500); p0=pg.evaluate("Object.keys(tripNow().packed||{}).filter(k=>tripNow().packed[k]).length")
    c=pg.locator('#app [data-pack]').first
    if c.count(): c.click(); W(300)
    ok("maleta marca", pg.evaluate("Object.keys(tripNow().packed||{}).filter(k=>tripNow().packed[k]).length")==p0+1)
    ok("dock metido", "metido" in pg.locator('.live').inner_text())
    # 5 trip settings sheet date change, place offline search
    pg.click('[data-act="tripset"]'); W(300); pg.click('.sheet [data-act="pickplace"]'); W(300); pg.fill('#plq','llan'); W(900)
    ok("buscador sin red muestra guardados", "Llanes" in pg.locator('#plres').inner_text(), pg.locator('#plres').inner_text()[:80])
    pg.locator('#plres [data-pick]').first.click(); W(400); ok("lugar asignado", pg.evaluate("tripNow().place")=="llanes", pg.evaluate("tripNow().place"))
    pg.click('.sheet [data-act="close"]'); W(300)
    # 6 Hoy preview & night toggle
    pg.evaluate("closeSheet(); openSheet({kind:'tripmenu',id:view.trip})"); W(300); pg.click('[data-act="hoyprev"]'); W(600)
    ok("modo Hoy", pg.evaluate("view.screen")=="hoy" and pg.locator('.hoyhero').count()==1)
    pg.click('[data-act="nighttog"]'); W(300); on=pg.evaluate("document.documentElement.classList.contains('nightred')"); pg.click('[data-act="nighttog"]'); W(300)
    ok("modo noche on/off", on and not pg.evaluate("document.documentElement.classList.contains('nightred')"))
    # 7 Luz, Óptica carousel, comparator
    pg.evaluate("go('luz')"); W(500); ok("luz sol", pg.locator('text=Hora dorada').count()>0)
    pg.evaluate("go('sweet')"); W(500); pg.locator('.dl').nth(4).click(); W(400); ok("óptica cambia objetivo", pg.evaluate("luz.dof.lens")!=None)
    pg.evaluate("go('lcmp',{lc:['s1850']})"); W(500); pg.click('[data-act="lcadd"] >> nth=0'); W(300); pg.locator('[data-lcpick]').first.click(); W(500)
    ok("comparador 2 objetivos", pg.locator('.lc-tabs').count()==1)
    # 8 radar own / new
    pg.evaluate("go('inv',{invTab:'radar'})"); W(500); r0=pg.locator('[data-radar]').count(); ok("radar lista", r0>=3, r0)
    # 9 export text / import roundtrip
    js=pg.evaluate("backupJSON()"); ok("copia JSON válida", isinstance(json.loads(js),dict))
    pg.evaluate("S.trips=[]; persist(); render()"); W(200)
    pg.evaluate("t=>importText(t)", js); W(500)
    if pg.evaluate("sheetState&&sheetState.kind")=="imptxt" or pg.locator('[data-act="bkrestore"]').count(): 
        try: pg.click('[data-act="bkrestore"]'); W(400)
        except: pass
    ok("importar restaura", pg.evaluate("S.trips.length")>0, pg.evaluate("S.trips.length"))
    # 10 swipe down sheet
    pg.evaluate("openSheet({kind:'tpls'})"); W(300); bb=pg.locator('.sheet').bounding_box()
    cdp.send("Input.dispatchTouchEvent",{"type":"touchStart","touchPoints":[{"x":200,"y":bb["y"]+15}]})
    for dy in range(0,300,30): cdp.send("Input.dispatchTouchEvent",{"type":"touchMove","touchPoints":[{"x":200,"y":bb["y"]+15+dy}]}); W(16)
    cdp.send("Input.dispatchTouchEvent",{"type":"touchEnd","touchPoints":[]}); W(500)
    ok("deslizar cierra hoja", not pg.evaluate("sheetState"))
    # 11 archivar, desarchivar y borrar viajes (en dos toques)
    pg.evaluate("go('home')"); W(300)
    tid2=pg.evaluate("S.trips[0].id")
    pg.locator(f'.tc-more[data-id="{tid2}"]').click(); W(300)
    ok("botón tres puntos abre menú de viaje", pg.evaluate("sheetState&&sheetState.kind")=="tripmenu")
    pg.click('.sheet [data-act="triparch"]'); W(300)
    ok("archivar viaje lo mueve a Archivados", pg.evaluate(f"!!findTrip('{tid2}').archived") and pg.locator('.arch-tog').count()==1)
    pg.click('.arch-tog'); W(250)
    ok("desplegable muestra archivado", pg.locator(f'.tripcard.arch[data-trip="{tid2}"]').count()==1)
    pg.locator(f'.tripcard.arch[data-trip="{tid2}"]').click(); W(300)
    ok("viaje archivado muestra aviso y desarchiva", pg.locator('[data-act="unarchtrip"]').count()==1)
    pg.click('[data-act="unarchtrip"]'); W(250)
    ok("desarchivar desde aviso", not pg.evaluate(f"findTrip('{tid2}').archived"))
    n_t=pg.evaluate("S.trips.length")
    pg.click('[data-act="tripset"]'); W(250); pg.click('.sheet [data-act="deltrip"]'); W(200)
    ok("borrar viaje pide confirmación", pg.evaluate("S.trips.length")==n_t)
    pg.click('.sheet [data-act="deltrip"]'); W(300)
    ok("segundo toque borra viaje", pg.evaluate("S.trips.length")==n_t-1 and pg.evaluate("view.screen")=="home")
    ok("sin errores JS", not errs, errs[:3])
    b.close()
print("\n".join(R))

import sys; sys.exit(1 if any(r.startswith("FAIL") for r in R) else 0)
