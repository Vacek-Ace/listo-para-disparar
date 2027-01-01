from playwright.sync_api import sync_playwright
import os, pathlib, tempfile
APP = pathlib.Path(os.environ.get("LPD_APP", pathlib.Path(__file__).resolve().parent.parent / "index.html")).resolve().as_uri()
OUT = os.environ.get("LPD_OUT", tempfile.gettempdir())
R=[]
def ok(n,c,x=""): R.append(("OK " if c else "FAIL")+" "+n+(" · "+str(x) if not c else ""))
with sync_playwright() as p:
    b=p.chromium.launch(); ctx=b.new_context(viewport={"width":390,"height":844},has_touch=True,is_mobile=True); pg=ctx.new_page(); errs=[]; pg.on("pageerror",lambda e:errs.append(str(e)))
    pg.route("**/*open-meteo.com/**",lambda r:r.abort())
    pg.goto(APP); pg.wait_for_timeout(700)
    W=lambda ms=300: pg.wait_for_timeout(ms)
    shot=lambda n: pg.screenshot(path=os.path.join(OUT,f"wz_{n}.png"),full_page=True)
    pg.click('[data-nav="home"]'); W(); pg.click('[data-act="newtrip"]'); W()
    pg.fill('#wname','Picos'); pg.click('[data-act="wiznext"]'); W()
    pg.click('[data-act="wnodates"][data-v="1"]'); W()
    for _ in range(2): pg.click('[data-wd="1"]'); W(150)
    ok("paso cuándo muestra implicación", pg.locator('.wimp .chip').count()>=3, pg.locator('.wimp .chip').count()); shot("when")
    pg.click('.wimp [data-act="wbtog"][data-id="sr_bat"]'); W()
    ok("baterías cicla cantidad", pg.evaluate("Object.values(wiz.bq||{})[0]")is not None)
    pg.click('[data-act="wiznext"]'); W()
    ok("coche: kit de sensor", pg.locator('.wimp .chip').count()>=2); shot("transport")
    pg.click('[data-wt="avion"]'); W(); ok("transporte no avanza solo", pg.evaluate("WSTEPS[wiz.step]")=="transport"); pg.click('[data-wt="coche"]'); W()
    pg.click('[data-act="wiznext"]'); W()
    pg.click('[data-wty="montana"]'); W(); pg.click('[data-wty="ciudad"]'); W()
    ok("resumen de salidas en tipos", pg.locator('.osum').count()==2); shot("types")
    # edit montana
    pg.locator('.osum [data-act="wedit"]').first.click(); W(500)
    ok("editar abre salida", pg.evaluate("view.screen")=="outing" and pg.evaluate("view.trip")=="__wiz")
    ok("Resumen en el dial", pg.locator('.dialbar button', has_text='Resumen').count()==1); shot("outing")
    n0=pg.evaluate("Object.keys(outNow().items).length")
    pg.evaluate("gotoStep(3)"); W(400); pg.locator('.tile[data-tog].on').first.click(); W(300)
    n1=pg.evaluate("Object.keys(outNow().items).length"); ok("edición cambia salida", n1!=n0)
    pg.locator('.dialbar button', has_text='Resumen').click(); W(300); ok("Resumen en el dial lleva a resumen", pg.evaluate("PAGES[view.step].k")=="res")
    pg.click('.bar [data-go="wiz"]'); W(400)
    ok("vuelve al mismo paso", pg.evaluate("view.screen")=="wiz" and pg.evaluate("WSTEPS[wiz.step]")=="types")
    ok("marca editada", pg.locator('.osum-e').count()==1)
    pg.click('[data-act="wiznext"]'); W(); shot("estilo")
    pg.click('[data-act="wiznext"]'); W(); shot("matices")
    pg.click('[data-act="wiznext"]'); W(); pg.click('[data-ww="rain"]'); W(); shot("weather")
    pg.click('[data-act="wiznext"]'); W(); pg.click('.wimp [data-act="wbtog"][data-id="hub"]'); W(); shot("edit")
    ok("hub tachado", pg.locator('.chip.woff[data-id="hub"]').count()==1)
    pg.click('[data-act="wiznext"]'); W(); pg.evaluate("window.scrollTo(0,0)"); W(); shot("sum")
    ok("resumen final", pg.evaluate("WSTEPS[wiz.step]")=="sum" and pg.locator('.wsr').count()>=3)
    pg.locator('[data-act="wizgo"]').first.click(); W(); ok("Cambiar vuelve", pg.evaluate("WSTEPS[wiz.step]")=="when")
    for _ in range(7): pg.click('[data-act="wiznext"]'); W(150)
    pg.click('[data-act="wiznext"]'); W(500)
    ok("crea viaje", pg.evaluate("view.screen")=="trip")
    t=pg.evaluate("(()=>{const t=tripNow();return {base:t.base,n:t.outings.map(o=>Object.keys(o.items).length)}})()")
    ok("sin hub en alojamiento", "hub" not in t["base"], t["base"]); ok("tablet sí", "tablet" in t["base"])
    ok("salida editada se conserva", t["n"][0]==n1, t)
    # --- Segunda cámara en otro sistema (Fujifilm X): montura, baterías, autonomía, doble cuerpo y asistente ---
    fj=pg.evaluate("""(()=>{
      S.inv.push(
        {id:'fuji_bat',cat:'Energía',name:'Batería Fuji NP-W235',w:80,qty:3,bat:1,btype:'NP-W235',cable:1},
        {id:'fuji_chg',cat:'Energía',name:'Cargador doble NP-W235',w:70,bchg:'NP-W235',cable:1,cap:2,holds:{bats:1}},
        {id:'t_xt5',cat:'Cámara',mount:'X',fmt:'APS-C',crop:1.5,mp:40.2,rawMb:45,cipa:580,slots:2,name:'Fujifilm X-T5',short:'X-T5',vol:1.5,btype:'NP-W235',ctype:'SD',w:557,cable:1,inside:{fuji_bat:1,sd_armor:2}},
        {id:'t_xt50',cat:'Cámara',mount:'X',fmt:'APS-C',crop:1.5,mp:40.2,rawMb:45,cipa:390,slots:1,name:'Fujifilm X-T50',short:'X-T50',vol:1,btype:'NP-W126S',ctype:'SD',w:438,cable:1,inside:{sd_gold:1}},
        {id:'t_xf1655',cat:'Objetivos',mount:'X',fmt:'APS-C',name:'Fujinon XF 16-55mm F2.8 II',short:'16-55',sub:'f/2.8',w:410,thread:72,ap:2.8,vol:1,seal:3},
        {id:'t_xf35',cat:'Objetivos',mount:'X',fmt:'APS-C',name:'Fujinon XF 35mm F1.4 R',short:'35',sub:'f/1.4',w:187,thread:52,ap:1.4,vol:0.5,seal:0}
      );
      normalize();
      S.ui.optCam='t_xt5';
      const sn=sensorFor(inv('t_xf1655'));
      const tr=newTrip({name:'Fuji',days:3,transport:'tren',cold:false,rain:false,dust:false,edit:'none',types:['ciudad'],cam:'t_xt5'});
      const m=suitcase(tr), ev=eveDefaults(tr).map(x=>x.text), th=tripHints(tr,m).map(x=>x[1]);
      const tr1=newTrip({name:'1slot',days:1,transport:'tren',cold:false,rain:false,dust:false,edit:'none',types:['ligera'],cam:'t_xt50'});
      const au1=autonomy(suitcase(tr1),1,false), ev1=eveDefaults(tr1).map(x=>x.text);
      const oBad={id:'ob',type:'ciudad',bag:'pgy16',items:{t_xt5:1,t_xf1655:1,s1850:1},loaded:{}};
      const hBad=outingHints({},oBad).map(x=>x[1]);
      const oBoth={id:'o2',type:'ciudad',bag:'ul22',items:{r7:1,t_xt5:1,s1850:1,t_xf35:1},loaded:{}};
      const btSvg=bagTop(oBoth,outingContent(oBoth));
      const cab=cableInfo({fuji_chg:1,fuji_bat:2});
      const tg=tagData(tr.outings[0],tr,outingContent(tr.outings[0])).camStamp;
      return {sn,cams:Object.keys(tr.outings[0].items).filter(k=>inv(k)?.cat==='Cámara'),
        lenses:Object.keys(tr.outings[0].items).filter(k=>inv(k)?.cat==='Objetivos'),
        bats:Object.entries(m).filter(([k])=>inv(k)?.bat).map(([k,q])=>k+':'+q),
        evDual:ev.some(x=>x.includes('X-T5')&&x.includes('dos ranuras')),
        thDual:th.some(x=>x.includes('X-T5')&&x.includes('dos ranuras')),
        ev1NoDual:!ev1.some(x=>x.includes('dos ranuras')), au1Dual:au1.dual, au1Raw:au1.rawMb, au1Cipa:au1.cipa[0],
        warnMount:hBad.some(x=>/montura RF incompatible/i.test(x)),
        bothDrawn:btSvg.includes('R7')&&btSvg.includes('X-T5'),
        cabNeed:cab.need, tg};
    })()""")
    ok("Fujifilm X (1.5x, NP-W235, 2 ranuras vs 1 ranura, montura incompatible, cargador genérico y 2 cuerpos)",
       fj["sn"]["crop"]==1.5 and fj["sn"]["coc"]==0.02 and fj["cams"]==["t_xt5"] and "t_xf1655" in fj["lenses"] and "fuji_bat:3" in fj["bats"]
       and fj["evDual"] and fj["thDual"] and fj["ev1NoDual"] and not fj["au1Dual"] and fj["au1Raw"]==45 and fj["au1Cipa"]==390
       and fj["warnMount"] and fj["bothDrawn"] and fj["cabNeed"]==1 and fj["tg"]=="X-T5", fj)
    ok("sin errores JS", not errs, errs)
    print("\n".join(R))

import sys; sys.exit(1 if any(r.startswith("FAIL") for r in R) else 0)
