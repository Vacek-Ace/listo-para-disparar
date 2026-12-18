import json
from urllib.parse import urlparse,parse_qs
from datetime import date,timedelta
from playwright.sync_api import sync_playwright
import os, pathlib, tempfile
APP = pathlib.Path(os.environ.get("LPD_APP", pathlib.Path(__file__).resolve().parent.parent / "index.html")).resolve().as_uri()
OUT = os.environ.get("LPD_OUT", tempfile.gettempdir())
S0=date.today()+timedelta(days=2)
def fc(route):
  q=parse_qs(urlparse(route.request.url).query)
  if 'start_date' not in q: return route.fulfill(status=200,content_type='application/json',body=json.dumps({'hourly':{'time':[]}}))  # previsión por horas de los planes de foto
  a=date.fromisoformat(q['start_date'][0]); b=date.fromisoformat(q['end_date'][0]); lat=float(q['latitude'][0])
  ds=[]; d=a
  while d<=b: ds.append(d); d+=timedelta(days=1)
  pp=[(80 if (lat<43.3 and x==S0) else 10) for x in ds]
  route.fulfill(status=200,content_type="application/json",body=json.dumps({"daily":{"time":[x.isoformat() for x in ds],"temperature_2m_min":[5]*len(ds),"temperature_2m_max":[12]*len(ds),"precipitation_probability_max":pp}}))
R=[]
def ok(n,c,x=""): R.append(("OK " if c else "FAIL")+" "+n+(" · "+str(x) if not c else ""))
with sync_playwright() as p:
  b=p.chromium.launch(); pg=b.new_context(viewport={"width":390,"height":844}).new_page(); errs=[]; pg.on("pageerror",lambda e:errs.append(str(e)))
  pg.route("**/api.open-meteo.com/v1/forecast**",fc)
  for u in ["geocoding-api","archive-api","marine-api"]: pg.route(f"**/{u}.open-meteo.com/**",lambda r:r.abort())
  pg.goto(APP); pg.wait_for_timeout(600)
  W=lambda ms=400: pg.wait_for_timeout(ms)
  pg.evaluate(f"""(()=>{{ const P=[{{id:"g1",name:"Picos",lat:43.2,lon:-4.85,tz:"Europe/Madrid"}},{{id:"g2",name:"Cudillero",lat:43.56,lon:-6.15,tz:"Europe/Madrid"}}]; S.places=[...P,...S.places];
   wiz={{step:1,name:"Asturias",days:4,transport:"coche",types:[],outs:[],cold:false,rain:false,edit:"tablet",place:"g2",xplaces:["g1"],start:"{S0.isoformat()}",wxAuto:1}}; go("wiz"); }})()""")
  W()
  ok("lector no está en Cuándo", pg.locator('.wimp [data-id="lector"]').count()==0)
  ok("porqué en cada cosa", pg.locator('.wimp .wcn em').count()>=2)
  pg.evaluate("wiz.step=WSTEPS.indexOf('edit'); render()"); W(); ok("lector en Copias", pg.locator('.wimp [data-id="lector"]').count()==1)
  pg.evaluate("wiz.step=3; render()"); W()
  pg.click('[data-wty="montana"]'); W()
  ok("tarjeta con nombre y selects", pg.locator('[data-wnm]').count()==1 and pg.locator('select[data-wsel]').count()==2)
  pg.select_option('select[data-wsel$="|0|d"]','0'); W(); pg.select_option('select[data-wsel$="|0|p"]','g1'); W(900)
  pg.click('[data-act="wadd"]'); W(); pg.select_option('select[data-wsel$="|1|p"]',''); W(900)
  txt=pg.locator('.odw').first.inner_text(); ok("dos días, lluvia en uno", "Llueve" in txt and "funda" in txt, txt)
  pg.fill('[data-wnm]','Picos y costa'); pg.dispatch_event('[data-wnm]','change'); W()
  pg.click('[data-act="wmore"]'); W()
  ok("otra de montaña", pg.evaluate("wiz.outs.length")==2 and pg.locator('[data-wnm]').count()==2)
  pg.evaluate("window.scrollTo(0,0)"); pg.screenshot(path=os.path.join(OUT,"when_wiz.png"),full_page=True)
  pg.evaluate("wiz.step=WSTEPS.length-1; render()"); W(); pg.click('[data-act="wiznext"]'); W(700)
  t=pg.evaluate("(()=>{const t=tripNow(); return t.outings.map(o=>({n:o.name,w:o.when,f:o.items.rain_pgy||0}))})()")
  ok("nombres", t[0]["n"]=="Picos y costa" and t[1]["n"]=="Montaña / paisaje 2", t)
  ok("cuándo guardado", t[0]["w"] and len(t[0]["w"])==2, t)
  ok("funda en la primera", t[0]["f"]==1, t)
  pg.evaluate("document.querySelectorAll('.dock').forEach(d=>d.style.display='none')"); pg.screenshot(path=os.path.join(OUT,"when_trip.png"),full_page=True)
  ok("aparece en 2 días", pg.locator('.card.outing[data-out="%s"]'%pg.evaluate("tripNow().outings[0].id")).count()==2)
  pg.evaluate("go('outing',{trip:view.trip,out:tripNow().outings[1].id,quick:0,step:1})"); W(); pg.click('.odl'); W()
  ok("hoja con selects", pg.locator('.sheet select[data-wsel]').count()>=1)
  pg.click('.sheet [data-act="wadd"]'); W(); ok("añadir día en hoja", pg.evaluate("outNow().when.length")==2)
  ok("sin errores", not errs, errs)
  print("\n".join(R))
  import sys; sys.exit(1 if any(r.startswith('FAIL') for r in R) else 0)
