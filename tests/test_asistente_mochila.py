import json
from urllib.parse import urlparse,parse_qs
from datetime import date,timedelta
from playwright.sync_api import sync_playwright
import os, pathlib, tempfile
APP = pathlib.Path(os.environ.get("LPD_APP", pathlib.Path(__file__).resolve().parent.parent / "index.html")).resolve().as_uri()
OUT = os.environ.get("LPD_OUT", tempfile.gettempdir())
def fc(route):
  q=parse_qs(urlparse(route.request.url).query); a=date.fromisoformat(q['start_date'][0]); b=date.fromisoformat(q['end_date'][0])
  ds=[]; d=a
  while d<=b: ds.append(d); d+=timedelta(days=1)
  route.fulfill(status=200,content_type="application/json",body=json.dumps({"daily":{"time":[x.isoformat() for x in ds],"temperature_2m_min":[1]*len(ds),"temperature_2m_max":[9]*len(ds),"precipitation_probability_max":[85]*len(ds)}}))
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
  ok("asistente dentro de mochila", pg.evaluate("view.screen")=="outing" and pg.locator('.mwtop').count()==1 and pg.locator('.mini').count()==1)
  pg.click('[data-mwtop="paisaje"]'); W(); pg.click('[data-mwtop="macro"]'); W()
  L=pg.evaluate("lensesOf=o=>Object.keys(o.items).filter(k=>inv(k)?.cat==='Objetivos'); lensesOf(S.quick)")
  ok("paisaje+macro: angular y macro", "a60" in L and any(k in L for k in ["s1850","s1740"]), L)
  ok("CPL por paisaje", pg.evaluate("Object.keys(S.quick.items).some(k=>/CPL/.test(inv(k).name))"))
  ok("bloques con iconos y alternativas", pg.locator('.mwr .ic').count()>=2 and pg.locator('.mwalt').count()>=1)
  sh("temas")
  alt=pg.locator('[data-mwx^="swap|"]').first; altid=alt.get_attribute("data-mwx").split("|")[2]; alt.click(); W()
  ok("cambiar objetivo", pg.evaluate(f"!!S.quick.items['{altid}']"), altid)
  pg.click('[data-act="mwnext"]'); W()
  pg.click('[data-mwa="luz|noche"]'); W(); sh("luz")
  ok("luz: solo cambios, sin bloque de objetivos", pg.locator('.mwchg').count()==1 and pg.locator('.mwb').count()==0, pg.locator('.mwchg').inner_text())
  ks=pg.locator('.mwc button'); n=ks.count(); ok("cambios con botón", n>=1, n)
  if n:
    t0=pg.evaluate("JSON.stringify(S.quick.items)"); ks.first.click(); W(); ok("botón deshace ese cambio", pg.evaluate("JSON.stringify(S.quick.items)")!=t0)
  pg.click('[data-act="mwnext"]'); W()
  pg.click('[data-mwa="dur|rato"]'); W(); ok("un rato: 1 de repuesto", pg.evaluate("S.quick.items.sr_bat")==1, pg.evaluate("S.quick.items.sr_bat"))
  pg.click('[data-mwx="bat|2"]'); W(); ok("subir a 2", pg.evaluate("S.quick.items.sr_bat")==2); sh("dur")
  pg.click('[data-act="mwnext"]'); W()
  pg.click('[data-mwa="nl|uno"]'); W(); ok("uno: un objetivo", pg.evaluate("lensesOf(S.quick).length")==1, pg.evaluate("lensesOf(S.quick)"))
  ok("aviso de tema sin cubrir", pg.locator('.mww').count()>=1); sh("nl")
  pg.click('[data-mwa="nl|todos"]'); W()
  pg.click('[data-act="mwnext"]'); W(); pg.click('[data-mwa="peso|ligero"]'); W(); sh("peso")
  ok("bolsa y sujeción", pg.locator('.mwb').count()==2)
  b0=pg.evaluate("S.quick.bag"); a=pg.locator('[data-mwx^="bag|"]').first
  if a.count(): a.click(); W(); ok("cambiar bolsa", pg.evaluate("S.quick.bag")!=b0)
  pg.click('[data-act="mwnext"]'); W()
  pg.evaluate("setPlace({for:'quick'},{id:'g1',name:'Picos',lat:43.2,lon:-4.85,tz:'Europe/Madrid'})"); W(900)
  ok("tiempo: notas", pg.locator('.mwdec .mwn').count()>=1, pg.locator('.mwdec').inner_text()); sh("donde")
  pg.click('[data-act="mwnext"]'); W(500)
  ok("termina en Resumen", pg.evaluate("mw===null && PAGES[view.step].k==='res'"))
  ok("mochila con lugar", pg.evaluate("S.quick.ctx&&S.quick.ctx.place")=="g1")
  # night light test like user's example
  pg.evaluate("go('outing',{quick:1,step:0})"); W(); pg.click('[data-act="mwiz"]'); W(); pg.click('[data-mwtop="noche"]'); W()
  pg.evaluate("mw.A.nl='uno'; mw.A.peso='ligero'; mw.A.luz='noche'; mwApply(); render()"); W()
  print("noche ligera uno:", pg.evaluate("lensesOf(S.quick)"), pg.evaluate("[...document.querySelectorAll('[data-mwx^=\"swap|\"]')].map(e=>e.innerText.replace(/\\n/g,' '))"))
  pg.click('[data-act="mwexit"]'); W(); ok("salir", pg.evaluate("mw===null"))
  ok("sin errores", not errs, errs)
  print("\n".join(R))
  import sys; sys.exit(1 if any(r.startswith('FAIL') for r in R) else 0)
