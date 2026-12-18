import json
from urllib.parse import urlparse,parse_qs
from datetime import date,timedelta
from playwright.sync_api import sync_playwright
import os, pathlib, tempfile
APP = pathlib.Path(os.environ.get("LPD_APP", pathlib.Path(__file__).resolve().parent.parent / "index.html")).resolve().as_uri()
OUT = os.environ.get("LPD_OUT", tempfile.gettempdir())
def fc(route):
  q=parse_qs(urlparse(route.request.url).query)
  if 'start_date' not in q: return route.fulfill(status=200,content_type='application/json',body=json.dumps({'hourly':{'time':[]}}))  # previsión por horas de los planes de foto
  a=date.fromisoformat(q['start_date'][0]); b=date.fromisoformat(q['end_date'][0])
  ds=[]; d=a
  while d<=b: ds.append(d); d+=timedelta(days=1)
  route.fulfill(status=200,content_type="application/json",body=json.dumps({"daily":{"time":[x.isoformat() for x in ds],"temperature_2m_min":[1]*len(ds),"temperature_2m_max":[9]*len(ds),"precipitation_probability_max":[85]*len(ds),"wind_gusts_10m_max":[44]*len(ds)}}))
R=[]
def ok(n,c,x=""): R.append(("OK " if c else "FAIL")+" "+n+(" · "+str(x) if not c else ""))
with sync_playwright() as p:
  b=p.chromium.launch(); pg=b.new_context(viewport={"width":390,"height":844}).new_page(); errs=[]; pg.on("pageerror",lambda e:errs.append(str(e)))
  pg.route("**/api.open-meteo.com/v1/forecast**",fc)
  for u in ["geocoding-api","archive-api","marine-api"]: pg.route(f"**/{u}.open-meteo.com/**",lambda r:r.abort())
  pg.goto(APP); pg.wait_for_timeout(600)
  W=lambda ms=300: pg.wait_for_timeout(ms)
  sh=lambda n: (pg.evaluate("window.scrollTo(0,0)"), pg.screenshot(path=os.path.join(OUT,f"m2_{n}.png"),full_page=True))
  pg.evaluate("go('outing',{quick:1,step:0})"); W()
  pg.click('[data-act="mwiz"]'); W()
  ok("asistente 3 pasos dentro de mochila", pg.evaluate("view.screen")=="outing" and pg.locator('.mwtop').count()==1 and pg.locator('.mwnav button').count()==3 and pg.locator('.mini').count()==1)
  # Paso 1: Que y luz
  pg.click('[data-mwtop="paisaje"]'); W(); pg.click('[data-mwtop="macro"]'); W()
  L=pg.evaluate("lensesOf=o=>Object.keys(o.items).filter(k=>inv(k)?.cat==='Objetivos'); lensesOf(S.quick)")
  ok("paisaje+macro: angular y macro", "a60" in L and any(k in L for k in ["s1850","s1740"]), L)
  ok("CPL por paisaje", pg.evaluate("Object.keys(S.quick.items).some(k=>/CPL/.test(inv(k).name))"))
  ok("bloques con iconos y alternativas", pg.locator('.mwr .ic').count()>=2 and pg.locator('.mwalt').count()>=1)
  sh("paso1")
  alt=pg.locator('[data-mwx^="swap|"]').first; altid=alt.get_attribute("data-mwx").split("|")[2]; alt.click(); W()
  ok("cambiar objetivo", pg.evaluate(f"!!S.quick.items['{altid}']"), altid)
  pg.click('[data-mwa="luz|noche"]'); W()
  ok("luz noche en paso 1", pg.evaluate("mw.A.luz")=="noche")
  # Paso 2: Ritmo y carga (navegacion por boton Siguiente)
  pg.click('[data-act="mwnext"]'); W()
  pg.click('[data-mwa="dur|rato"]'); W(); ok("un rato: 1 de repuesto", pg.evaluate("S.quick.items.sr_bat")==1, pg.evaluate("S.quick.items.sr_bat"))
  pg.click('[data-mwx="bat|2"]'); W(); ok("subir a 2", pg.evaluate("S.quick.items.sr_bat")==2)
  pg.click('[data-mwa="nl|uno"]'); W(); ok("uno: un objetivo", pg.evaluate("lensesOf(S.quick).length")==1, pg.evaluate("lensesOf(S.quick)"))
  ok("aviso de tema sin cubrir", pg.locator('.mww').count()>=1)
  pg.click('[data-mwa="nl|todos"]'); W()
  pg.click('[data-mwa="peso|ligero"]'); W(); sh("paso2")
  ok("baterias, bolsa y sujecion en paso 2", pg.locator('.mwb').count()==3)
  b0=pg.evaluate("S.quick.bag"); a=pg.locator('[data-mwx^="bag|"]').first
  if a.count(): a.click(); W(); ok("cambiar bolsa", pg.evaluate("S.quick.bag")!=b0)
  # Paso 3: Tiempo (navegacion directa clicando paso 3 en .mwnav)
  pg.click('[data-mwstep="2"]'); W()
  pg.evaluate("setPlace({for:'quick'},{id:'g1',name:'Picos',lat:43.2,lon:-4.85,tz:'Europe/Madrid'})"); W(900)
  ok("tiempo: acciones y viento", pg.locator('.wxact').count()>=2, pg.locator('.mwdec').inner_text()); sh("paso3")
  pg.click('[data-act="mwnext"]'); W(500)
  ok("termina en Resumen", pg.evaluate("mw===null && PAGES[view.step].k==='res'"))
  ok("mochila con lugar", pg.evaluate("S.quick.ctx&&S.quick.ctx.place")=="g1")
  # Auto-noche y Terminar ya
  pg.evaluate("go('outing',{quick:1,step:0})"); W(); pg.click('[data-act="mwiz"]'); W(); pg.click('[data-mwtop="noche"]'); W()
  ok("noche auto-selecciona luz noche", pg.evaluate("mw.A.luz")=="noche")
  pg.click('[data-act="mwfin"]'); W(400)
  ok("terminar ya salta a Resumen", pg.evaluate("mw===null && PAGES[view.step].k==='res'"))
  # Salir sin tocar nada vuelve a Inicio sin borrar mochila
  pg.evaluate("go('outing',{quick:1,step:0})"); W(); prev=pg.evaluate("JSON.stringify(S.quick.items)")
  pg.click('[data-act="mwiz"]'); W(); pg.click('[data-act="mwexit"]'); W()
  ok("salir vacio conserva mochila", pg.evaluate("mw===null && JSON.stringify(S.quick.items)")==prev)
  ok("sin errores", not errs, errs)
  print("\n".join(R))
  import sys; sys.exit(1 if any(r.startswith('FAIL') for r in R) else 0)
