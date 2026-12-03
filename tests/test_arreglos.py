import json, base64
from playwright.sync_api import sync_playwright
import os, pathlib, tempfile
APP_PATH = pathlib.Path(os.environ.get("LPD_APP", pathlib.Path(__file__).resolve().parent.parent / "index.html")).resolve()
APP = APP_PATH.as_uri()
OUT = os.environ.get("LPD_OUT", tempfile.gettempdir())
R=[]
def ok(n,c,x=""): R.append(("OK " if c else "FAIL")+" "+n+(" · "+str(x) if not c else ""))
with sync_playwright() as p:
  b=p.chromium.launch(); ctx=b.new_context(viewport={"width":390,"height":844},accept_downloads=True); pg=ctx.new_page(); errs=[]; pg.on("pageerror",lambda e:errs.append(str(e)))
  online={"v":True}
  def fc(route):
    if not online["v"]: return route.abort()
    route.fulfill(status=200,content_type="application/json",body=json.dumps({"daily":{"time":["2030-01-01"],"temperature_2m_min":[1],"temperature_2m_max":[5],"precipitation_probability_max":[70]}}))
  pg.route("**/api.open-meteo.com/v1/forecast**",lambda r: r.abort() if not online["v"] else r.continue_() if False else fc(r))
  for u in ["geocoding-api","archive-api","marine-api"]: pg.route(f"**/{u}.open-meteo.com/**",lambda r:r.abort())
  pg.goto(APP); pg.wait_for_timeout(600)
  W=lambda ms=350: pg.wait_for_timeout(ms)
  # back button: home -> trip -> outing, then back x2
  pg.click('[data-nav="home"]'); W(); tid=pg.evaluate("S.trips[0].id")
  pg.evaluate(f"go('trip',{{trip:'{tid}',tab:'salidas'}})"); W(); pg.locator('.card.outing').first.click(); W()
  ok("en salida", pg.evaluate("view.screen")=="outing")
  pg.click('.odl') if pg.locator('.odl').count() else pg.evaluate("openSheet({kind:'out'})"); W()
  ok("hoja abierta", pg.evaluate("!!sheetState"))
  pg.go_back(); W(); ok("atrás cierra la hoja", not pg.evaluate("!!sheetState") and pg.evaluate("view.screen")=="outing")
  pg.go_back(); W(); ok("atrás vuelve al viaje", pg.evaluate("view.screen")=="trip", pg.evaluate("view.screen"))
  pg.go_back(); W(); ok("atrás vuelve a inicio", pg.evaluate("view.screen")=="home", pg.evaluate("view.screen"))
  # in-app back then Android back shouldn't bounce
  pg.evaluate(f"go('trip',{{trip:'{tid}',tab:'salidas'}})"); W(); pg.click('.bar [data-go="home"]'); W()
  ok("botón atrás de la app", pg.evaluate("view.screen")=="home"); pg.go_back(); W(); ok("no rebota al viaje", pg.evaluate("view.screen")!="trip", pg.evaluate("view.screen"))
  # step fix
  pg.evaluate("view={screen:'trip',trip:S.trips[0].id,out:S.trips[0].outings[0].id,quick:0}; render(); openSheet({kind:'outmenu',id:S.trips[0].outings[0].id})"); W()
  if pg.locator('.sheet [data-act="omopen"]').count(): pg.click('.sheet [data-act="omopen"]'); W(); ok("abrir va al Resumen", pg.evaluate("PAGES[view.step].k")=="res")
  # render guard
  pg.evaluate("view={screen:'outing',trip:'nope',out:'x',quick:0}; render()"); W(); ok("guarda: sin viaje cae a inicio", pg.evaluate("view.screen")=="home")
  # placeDaily persistence
  r=pg.evaluate("(()=>{ dlySave('43.20,-4.85',{'2030-01-01':{lo:1,hi:5,pp:70}}); return Object.keys(dlyLoad()); })()"); ok("guarda previsión", '43.20,-4.85' in r)
  # tagsave
  pg.evaluate("go('outing',{quick:1,step:0})"); W()
  pg.evaluate("openSheet({kind:'tagimg',src:'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=='})"); W()
  if pg.locator('.sheet [data-act="tagsave"]').count():
    with pg.expect_download(timeout=3000) as d: pg.click('.sheet [data-act="tagsave"]')
    ok("etiqueta se descarga", d.value.suggested_filename=="etiqueta-mochila.png")
  else: ok("botón guardar etiqueta", False, pg.locator('.sheet').inner_html()[:200])
  # hojas y menú cerrados a mano no dejan entradas de más en el historial
  pg.goto(APP); pg.wait_for_timeout(600)
  pg.evaluate("go('home')"); W(); h0=pg.evaluate("history.length")
  for _ in range(3):
    pg.evaluate("openSheet({kind:'exptxt'})"); W(150); pg.evaluate("closeSheet()"); W(150)
  pg.evaluate("openDrawer()"); W(150); pg.evaluate("closeDrawer()"); W(300)
  ok("cerrar a mano no acumula historial", pg.evaluate("history.length")<=h0+1, (h0,pg.evaluate("history.length")))
  pg.evaluate("openSheet({kind:'exptxt'})"); W(150); pg.go_back(); W(300)
  ok("atrás tras cerrar a mano sigue cerrando la hoja", not pg.evaluate("!!sheetState") and pg.evaluate("view.screen")=="home", pg.evaluate("view.screen"))
  # cambiar de hoja a pantalla (cerrar y navegar) no se come la navegación
  tid2=pg.evaluate("S.trips[0].id"); pg.evaluate("openSheet({kind:'exptxt'})"); W(150); pg.evaluate(f"closeSheet(); go('trip',{{trip:'{tid2}',tab:'salidas'}})"); W(400)
  ok("cerrar hoja y navegar mantiene la pantalla", pg.evaluate("view.screen")=="trip", pg.evaluate("view.screen"))
  pg.go_back(); W(400); ok("atrás desde ahí vuelve a inicio", pg.evaluate("view.screen")=="home", pg.evaluate("view.screen"))
  # previsión y mareas guardadas se enseñan antes de que responda la red
  r=pg.evaluate("""(()=>{ const pl={id:'gx',name:'X',lat:43.2,lon:-4.85,tz:'Europe/Madrid'}; S.places=[pl,...S.places]; const t=todayIn('Europe/Madrid');
     dlySave('43.20,-4.85',{[t]:{lo:3,hi:9,pp:60}}); const D=placeDaily('gx',t,1);
     const k='43.20,-4.85|'+t; tidSave(k,{st:'ok',ex:[],T:[],V:[],utc:0}); const M=tideData(pl,t); return [D&&D.st, M&&M.st]; })()""")
  ok("lo guardado sale al momento", r==["ok","ok"], r)
  # ayuda: Atrás y Escape la cierran
  pg.goto(APP); pg.wait_for_timeout(600); pg.evaluate("go('home')"); W()
  pg.evaluate("openHelp()"); W(); scr=pg.evaluate("view.screen"); pg.go_back(); W()
  ok("Atrás cierra la ayuda", not pg.evaluate("document.getElementById('help').classList.contains('open')") and pg.evaluate("view.screen")==scr)
  pg.evaluate("openHelp()"); W(); pg.keyboard.press("Escape"); W(); ok("Escape cierra la ayuda", not pg.evaluate("document.getElementById('help').classList.contains('open')"))
  pg.evaluate("openSheet({kind:'exptxt'})"); W(); pg.keyboard.press("Escape"); W(); ok("Escape cierra la hoja", not pg.evaluate("!!sheetState"))
  # la mochila reciente se mantiene al recargar; la vieja empieza vacía
  pg.evaluate("go('outing',{quick:1,step:1}); S.quick.items={r7:1,s30:1}; S.quick.loaded={r7:1}; persist()"); pg.reload(); pg.wait_for_timeout(700)
  ok("mochila reciente se mantiene", pg.evaluate("!!S.quick.items.s30 && !!S.quick.loaded.r7"), pg.evaluate("JSON.stringify(S.quick.items)"))
  pg.evaluate("S.quick.mt=Date.now()-13*3600e3; localStorage.setItem('equipoR7v2',JSON.stringify(S))"); pg.reload(); pg.wait_for_timeout(700)
  ok("mochila vieja empieza vacía", pg.evaluate("!Object.keys(S.quick.items).length && !!S.lastQuick && !!S.lastQuick.items.s30"))
  # deslizar el carrusel de plantillas no cambia de pestaña
  pg.evaluate("go('outing',{quick:1,step:0})"); W()
  st0=pg.evaluate("view.step"); has=pg.evaluate("!!document.querySelector('.tcar')")
  if has:
    pg.evaluate("""(()=>{ const el=document.querySelector('.tcar .tcard')||document.querySelector('.tcar'); const r=el.getBoundingClientRect(); const mk=(t,x)=>new TouchEvent(t,{bubbles:true,touches:t==='touchend'?[]:[new Touch({identifier:1,target:el,clientX:x,clientY:r.top+10})],changedTouches:[new Touch({identifier:1,target:el,clientX:x,clientY:r.top+10})]}); el.dispatchEvent(mk('touchstart',r.left+250)); el.dispatchEvent(mk('touchmove',r.left+40)); el.dispatchEvent(mk('touchend',r.left+40)); })()"""); W()
    ok("deslizar plantillas no cambia de pestaña", pg.evaluate("view.step")==st0, pg.evaluate("view.step"))
  ok("refresco de Hoy usa .tipop.on", 'querySelector(".tipop.on")' in APP_PATH.read_text(encoding="utf-8"))
  # mapa en Escena, viento y antigüedad de caché
  pg.evaluate("go('luz')"); W()
  href=pg.evaluate("document.querySelector('a.lz-map')?.getAttribute('href')||''")
  ok("enlace a mapa en Escena", "google.com/maps" in href and "query=" in href, href)
  pg.evaluate("""(()=>{ const pl=luzPlace(), d=luz.date, k=pl.lat.toFixed(2)+','+pl.lon.toFixed(2)+'|'+d;
    wx[k]={st:'ok',stale:1,t:Date.now()-3*3600e3,low:Array(24).fill(10),mid:Array(24).fill(30),high:Array(24).fill(40),tot:Array(24).fill(35),rain:Array(24).fill(5),wind:Array(24).fill(22),gust:Array(24).fill(48)};
    luz.tab='atm'; render(); })()"""); W()
  cielo_txt=pg.evaluate("document.body.innerText")
  ok("viento y rachas en Escena", "22 km/h" in cielo_txt and "rachas 48" in cielo_txt)
  ok("antigüedad y botón de refresco en Escena", "guardada · hace 3 h" in cielo_txt.lower() and pg.evaluate("!!document.querySelector('.lz-ref[data-act=\"metref\"]')"))
  # barra inferior se oculta al bajar y vuelve al subir arriba o con subida larga
  pg.evaluate("go('sweet')"); W()
  pg.evaluate("window.scrollTo(0,0)"); W(100)
  pg.evaluate("window.scrollTo(0,360)"); W(150)
  ok("dock se oculta al bajar", pg.evaluate("document.querySelector('.dock').classList.contains('hide')"))
  pg.evaluate("window.scrollTo(0,240)"); W(150)
  ok("dock sigue oculto con subida media", pg.evaluate("document.querySelector('.dock').classList.contains('hide')"))
  pg.evaluate("window.scrollTo(0,0)"); W(150)
  ok("dock vuelve al subir arriba", not pg.evaluate("document.querySelector('.dock').classList.contains('hide')"))
  # tarjeta superior de mochila hace scroll natural (fuera de .stick) incluso en submenús cortos
  pg.evaluate("go('outing',{quick:1,step:6})"); W(200)
  ok("tarjeta superior fuera de .stick", pg.evaluate("!document.querySelector('.stick .mini') && !!document.querySelector('.mini')"))
  pg.evaluate("window.scrollTo(0,220)"); W(150)
  ok("tarjeta superior sale de pantalla en submenú corto", pg.evaluate("document.querySelector('.mini').getBoundingClientRect().bottom <= 80"))
  ok("dial sigue fijo al bajar", pg.evaluate("document.querySelector('.stick').getBoundingClientRect().top >= 50"))
  pg.evaluate("gotoStep(5)"); W(150)
  ok("al cambiar de submenú sigue oculta", pg.evaluate("document.querySelector('.mini').getBoundingClientRect().bottom <= 80"))
  pg.evaluate("window.scrollTo(0,0)"); W(150); pg.evaluate("gotoStep(4)"); W(150)
  ok("al cambiar de submenú visible sigue visible", pg.evaluate("document.querySelector('.mini').getBoundingClientRect().bottom > 100"))
  ok("rueda con Inicio y Resumen a los lados", pg.evaluate("!!document.querySelector('.dialbar [data-step=\"0\"]') && !!document.querySelector('.dialbar [data-step=\"10\"]') && !!document.querySelector('#steps')"))
  pg.evaluate("window.scrollTo(0,220)"); W(150); pg.evaluate("gotoStep(10)"); W(150)
  ok("Resumen conserva estado oculto y tiene .mini", pg.evaluate("!!document.querySelector('.mini') && document.querySelector('.mini').getBoundingClientRect().bottom <= 80"))
  # Portada v1.4 sin botón de ayuda derecho y con acceso a Drive
  pg.evaluate("go('portada')"); W(200)
  ok("Portada sin ayuda derecha y con Drive", pg.evaluate("view.screen==='portada' && !document.querySelector('.hlp-b') && !!document.querySelector('[data-act=\"gdcon\"]')"))
  ok("sin errores", not errs, errs)
  print("\n".join(R))
  import sys; sys.exit(1 if any(r.startswith('FAIL') for r in R) else 0)
