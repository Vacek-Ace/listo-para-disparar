"""Análisis EXIF (Óptica): importar, filtros, medias, meses y sincronización con un Drive simulado."""
import json, os, pathlib, sys
from playwright.sync_api import sync_playwright
APP = pathlib.Path(os.environ.get("LPD_APP", pathlib.Path(__file__).resolve().parent.parent / "index.html")).resolve().as_uri()
R = []
def ok(n, c, x=""): R.append(("OK " if c else "FAIL") + " " + n + ("" if c else " · " + str(x)))
MONTHS = [f"{2025 + (m - 1) // 12}-{(m - 1) % 12 + 1:02d}" for m in range(3, 19)]  # 16 meses, dos años
def datos(nl=3, ms=MONTHS):
    """Cada objetivo hace 8 fotos sueltas y 2 en ráfaga por mes; el último se estrena en el tercer mes."""
    f = [24, 200, 12]
    cel = [(l, m) for l in range(nl) for m in range(len(ms)) if not (l == 2 and m < 2)]
    fila = lambda q: ";".join(f"{l},{m},{q(l)},2,0,0,0,0,8" for l, m in cel)
    return {"meta": {"camera": "Cámara de prueba", "crop_factor": 1.6, "date_range": [ms[0] + "-01", ms[-1] + "-20"], "total_size_gb": 12.5},
            "lenses": [{"id": i, "name": n, "short_name": n, "months_active": len(ms) - (2 if i == 2 else 0), "shoot_days": 40} for i, n in enumerate(["Zoom 18-150", "Tele 100-400", "Angular 12"][:nl])],
            "months": ms, "apertures": [2.8, 8], "isos": [100, 3200],
            "cube": {"focal": fila(lambda l: f[l]), "aperture": fila(lambda l: l % 2), "iso": fila(lambda l: l % 2)},
            "inter_shot_deltas": [{"bucket": b, "same_focal_lens": c} for b, c in [("0-0,5s", 90), ("0,5-1s", 40), ("1-2s", 30), ("2-3s", 20), (">3s", 200)]]}
DRIVE = """([rem,remts,locts,fail,g0])=>{ window.LOG=[]; window.TO=[]; window.toast=x=>TO.push(x); window.gdCid=()=>'x'; window.gdEnsureToken=async()=>'t'; gdSave({email:'x@example.com',sv:3,folderId:'F',...(g0||{})});
  if(locts){ const o=JSON.parse(localStorage.equipoR7exif); o.updatedAt=locts; localStorage.equipoR7exif=JSON.stringify(o); }
  const err=()=>new Response('{"error":{"code":500}}',{status:500}), js=o=>new Response(JSON.stringify(o));
  window.fetch=async(u,o)=>{ u=String(u); const m=(o&&o.method)||'GET';
    if(u.includes('/upload/')){ LOG.push(m+' subida'); return fail==='up'?err():js({id:'f1'}); }
    if(u.includes('folder')&&u.includes('?q=')){ LOG.push('busca carpeta'); return fail==='folderq'?err():js({files:[{id:'F'}]}); }
    if(m==='POST'){ LOG.push('crea carpeta'); return js({id:'F2'}); }
    if(u.includes('/files/F?')) return fail==='folder'?err():js({id:'F'});
    if(u.includes('?q=')) return fail==='list'?err():js({files:rem?[{id:'f1',modifiedTime:new Date(remts).toISOString()}]:[]});
    if(u.includes('alt=media')) return fail==='read'?err():new Response(typeof rem==='string'?rem:JSON.stringify({updatedAt:remts,data:rem}));
    return js({}); }; }"""
D = datos()
with sync_playwright() as p:
    b = p.chromium.launch()
    def nueva(w=390, dark=False, store=D):
        ctx = b.new_context(viewport={"width": w, "height": 800}, is_mobile=True, has_touch=True, locale="es-ES", timezone_id="Europe/Madrid")
        pg = ctx.new_page(); pg.set_default_timeout(5000); pg.errs = []; pg.on("pageerror", lambda e: pg.errs.append(str(e)))
        ctx.route("**/*", lambda r: r.continue_() if r.request.url.startswith("file:") else r.abort())
        pg.goto(APP); pg.wait_for_timeout(500)
        if store is not None: pg.evaluate("d=>localStorage.setItem('equipoR7exif',JSON.stringify({updatedAt:1000,data:d}))", store)
        if dark: pg.evaluate("S.ui.night='on'; persist(); applyNight();")
        return ctx, pg
    def ver(pg): pg.evaluate("go('sweet',{optTab:'stats'})"); pg.wait_for_timeout(500)
    filas = lambda pg: pg.evaluate("[...document.querySelectorAll('.ex-br')].map(e=>e.innerText.replace(/\\n+/g,' | '))")

    # ---- vista, filtros y medias
    for w, dark in [(390, False), (320, True)]:
        tag = f" ({w} px{' oscuro' if dark else ''})"; ctx, pg = nueva(w, dark); ver(pg)
        ok("se ven todas las tarjetas" + tag, pg.locator(".ex-card").count() == 6, pg.locator(".ex-card").count())
        ok("nada se sale de la pantalla" + tag, pg.evaluate("document.documentElement.scrollWidth") <= w)
        ok("los años salen en la tira de meses" + tag, pg.evaluate("[...document.querySelectorAll('.ex-mc .yr')].map(e=>e.textContent).filter(Boolean).join()") == "2025,2026")
        ok("el año no se corta" + tag, pg.evaluate("[...document.querySelectorAll('.ex-mc .yr')].every(e=>e.getBoundingClientRect().width<=e.parentElement.getBoundingClientRect().width+1)"))
        pg.evaluate("document.querySelector('.ex-mwrap').scrollLeft=9999"); x0 = pg.evaluate("document.querySelector('.ex-mwrap').scrollLeft")
        pg.locator(".ex-mc").last.tap(); pg.wait_for_timeout(200); x1 = pg.evaluate("document.querySelector('.ex-mwrap').scrollLeft")
        ok("tocar un mes no mueve la tira" + tag, x0 > 0 and x1 == x0, (x0, x1))
        ok("el mes queda elegido" + tag, pg.evaluate("exSt.months.join()") == "15")
        pg.evaluate("exSt.lmode='pm'; render()"); f = filas(pg)
        ok("/mes con un mes elegido divide entre 1" + tag, len(f) == 3 and all("8/mes" in x and "8 fotos en 1 mes" in x for x in f), f)
        pg.evaluate("exSt.lmode='pd'; render()"); f = filas(pg)
        ok("/día con meses elegidos no inventa la media" + tag, not any("/día" in x for x in f) and "quita el filtro de meses" in pg.inner_text("#app"), f)
        pg.evaluate("exSt.months=[0,1,2]; exSt.lmode='pm'; render()"); f = filas(pg)
        ok("/mes no cuenta los meses antes del estreno" + tag, any("Angular" in x and "8 fotos en 1 mes" in x for x in f) and any("Zoom" in x and "24 fotos en 3 meses" in x for x in f), f)
        pg.evaluate("exSt.months=[]; render()"); f = filas(pg)
        ok("/mes sin filtro usa los meses del objetivo" + tag, any("Zoom" in x and "8/mes" in x and "en 16 meses" in x for x in f), f)
        pg.evaluate("exSt.lmode='pd'; render()"); f = filas(pg)
        ok("/día sin filtro, con decimales" + tag, any("Zoom" in x and "3,2/día" in x for x in f), f)
        ok("cadencia avisa de que no se filtra" + tag, "los filtros de objetivos y meses no la cambian" in pg.inner_text("#app"))
        ok("sin errores JS" + tag, not pg.errs, pg.errs[:3]); ctx.close()

    # ---- «Ver en Óptica» abre el objetivo
    ctx, pg = nueva(); ver(pg)
    pg.evaluate("(()=>{ const q=S.plans[0]; q.gear.lens=S.inv.find(x=>x.cat==='Objetivos'&&!x.radar&&focalOf(x)).id; go('plan',{plan:q.id,ptab:'plan'}); })()"); pg.wait_for_timeout(500)
    pg.locator('[data-pa="dof"]').first.tap(); pg.wait_for_timeout(500)
    ok("Ver en Óptica abre Objetivos aunque vengas de Análisis", pg.evaluate("view.screen+'/'+view.optTab") == "sweet/opt" and pg.locator("#doflens").count() == 1)
    ctx.close()

    # ---- JSON incompleto
    def sin(f):
        d = json.loads(json.dumps(D)); f(d); return d
    malos = [("sin ISO", sin(lambda d: d.pop("isos")), "faltan los ISO"), ("sin diafragmas", sin(lambda d: d.pop("apertures")), "faltan los diafragmas"),
             ("con un mes mal", sin(lambda d: d["months"].__setitem__(0, None)), "meses"), ("con un objetivo vacío", sin(lambda d: d["lenses"].__setitem__(0, None)), "objetivos")]
    for n, d, av in malos:
        ctx, pg = nueva(); ver(pg)
        r = pg.evaluate("d=>{ const T=[]; window.toast=x=>T.push(x); exImportText(JSON.stringify(d)); const o=JSON.parse(localStorage.equipoR7exif).data; return [T.join(),!!(o.isos&&o.apertures&&o.months[0]&&o.lenses[0])]; }", d)
        ok(f"JSON {n}: avisa y conserva lo que había", av in r[0] and r[1] and pg.locator(".ex-card").count() == 6, r); ctx.close()
    ctx, pg = nueva(); ver(pg); pg.evaluate("d=>exImportText(JSON.stringify(d))", datos(2))
    ok("un JSON completo se carga", pg.evaluate("exLoad().data.lenses.length") == 2); ctx.close()
    ctx, pg = nueva(store=malos[0][1])
    r = pg.evaluate("(()=>{ try{ view.screen='sweet'; view.optTab='stats'; render(); return document.querySelectorAll('[data-act=\"exfile\"]').length; }catch(e){ return String(e); } })()")
    ok("un JSON roto ya guardado no bloquea Análisis", r == 1, r); ctx.close()

    # ---- copia de seguridad y KMZ
    ctx, pg = nueva(); txt = pg.evaluate("backupJSON()"); ok("Exportar incluye las estadísticas", len(json.loads(txt)["exif"]["data"]["lenses"]) == 3)
    pg.evaluate("d=>exSave(d,5)", datos(1)); pg.evaluate("t=>importText(t)", txt); ok("Importar la copia las restaura", pg.evaluate("exLoad().data.lenses.length") == 3)
    pg.get_by_role("button", name="Deshacer").evaluate("b=>b.click()"); ok("Deshacer también las devuelve", pg.evaluate("exLoad().data.lenses.length") == 1 and not pg.errs, pg.errs[:2])
    viejo = json.loads(txt); viejo.pop("exif"); pg.evaluate("t=>importText(t)", json.dumps(viejo)); ok("una copia antigua no borra las estadísticas", pg.evaluate("exLoad().data.lenses.length") == 1)
    r = pg.evaluate("(()=>{ S.home={name:'Casa',sub:'Prueba',lat:40.1234,lon:-3.4321,tz:'Europe/Madrid'}; const q=S.plans[0], a=plKml(q); q.from={...S.home}; return a+plKml(q); })()")
    ok("el KMZ no lleva la posición de casa", "40.1234" not in r and "Casa" not in r and "Cerro Almodóvar" in r); ctx.close()

    # ---- Drive simulado
    def drive(n, mode, rem, remts, locts, fail=None, g0=None):
        ctx, pg = nueva(); ver(pg)
        pg.evaluate(DRIVE, [rem, remts, locts, fail, g0]); pg.evaluate("exSt.lenses=[2]; exSt.months=[9]")
        pg.evaluate("m=>gdExifSync(m,true)", mode)
        r = pg.evaluate("({log:LOG,to:TO.join(),n:(exLoad()||{data:{lenses:[]}}).data.lenses.length,f:exSt.lenses.length+exSt.months.length,busy:exBusy})")
        ok(f"Drive, {n}: sin errores y sin quedarse ocupado", not pg.errs and not r["busy"], (pg.errs[:2], r)); ctx.close(); return r
    N = 4102444800000
    for fail, n in [("read", "falla la lectura"), ("list", "falla la búsqueda"), ("folder", "falla la carpeta")]:
        r = drive(n, "sync", datos(2), N, 1000, fail)
        ok(f"Drive, {n}: no sube ni crea nada y lo dice", r["log"] == [] and "No he cambiado nada" in r["to"] and r["n"] == 3, r)
    r = drive("falla la búsqueda de carpeta", "sync", None, N, 1000, "folderq", {"folderId": ""}); ok("Drive, falla la búsqueda de carpeta: no crea otra", r["log"] == ["busca carpeta"], r)
    r = drive("archivo ilegible", "sync", "{roto", N, 1000); ok("Drive, archivo ilegible: no lo pisa", r["log"] == [] and "no se puede leer" in r["to"], r)
    r = drive("importar sobre archivo ilegible", "push", "{roto", N, 1000); ok("Drive, importar sí sustituye un archivo ilegible", r["log"] == ["PATCH subida"], r)
    r = drive("falla la subida al importar", "push", None, N, 1000, "up"); ok("Drive, falla la subida: dice que solo está en el móvil", "no se han podido subir" in r["to"] and r["n"] == 3, r)
    r = drive("remoto más nuevo", "sync", datos(2), N, 1000); ok("Drive, remoto más nuevo: lo baja y limpia los filtros", r["log"] == [] and r["n"] == 2 and r["f"] == 0, r)
    r = drive("descargar", "pull", datos(1), N, 1000); ok("Drive, descargar: limpia los filtros", r["n"] == 1 and r["f"] == 0, r)
    r = drive("local más nuevo", "sync", datos(2), 1000, N); ok("Drive, local más nuevo: actualiza el mismo archivo", r["log"] == ["PATCH subida"] and r["n"] == 3 and r["f"] == 2, r)
    r = drive("primera vez", "sync", None, 0, 1000); ok("Drive, primera vez: crea el archivo", r["log"] == ["POST subida"], r)

    # ---- la copia general tampoco pisa Drive si falla la lectura
    for fail in [None, "read", "list"]:
        ctx, pg = nueva(); pg.evaluate(DRIVE, [{"x": 1}, 1000, 0, fail, None]); pg.evaluate("gdSync(true)"); r = pg.evaluate("({log:LOG,to:TO.join(),busy:gdBusy})")
        ok(f"copia general, {'falla ' + fail if fail else 'todo bien'}", (r["log"] == [] and "No se pudo" in r["to"] if fail else "PATCH subida" in r["log"]) and not r["busy"], r); ctx.close()

    # ---- fusión inteligente de Drive y cruce EXIF con Equipo / Mochila
    ctx, pg = nueva()
    mg = pg.evaluate("""(()=>{
      const T=Date.now();
      const loc={updatedAt:T,plans:[{id:'a',name:'Local A',_mt:T},{id:'c',name:'Común nuevo',_mt:T}],trips:[{id:'t1',name:'Viaje 1',_mt:T-1000}],places:[{id:'pl1',name:'Sitio 1',_mt:T}],inv:[{id:'r7',cat:'Cámara',name:'R7',_mt:T}],templates:[],plTpl:[],home:{name:'Casa',lat:40.4,lon:-3.7},_del:{plans:{b:T-100},inv:{old1:T-50},places:{pldel:T-50}}};
      const rem={updatedAt:T-200,plans:[{id:'b',name:'Borrado',_mt:T-500},{id:'c',name:'Común viejo',_mt:T-500},{id:'d',name:'Remoto D',_mt:T-200}],trips:[{id:'t2',name:'Viaje 2',_mt:T-200}],places:[{id:'pldel',name:'Sitio borrado',_mt:T-500},{id:'pl2',name:'Sitio 2',_mt:T-200}],inv:[{id:'r7',cat:'Cámara',name:'R7',_mt:T-500},{id:'old1',cat:'Objetivos',name:'Borrado',_mt:T-500},{id:'xt5',cat:'Cámara',name:'X-T5',_mt:T-200}],templates:[],plTpl:[],home:null,_del:{}};
      const M=gdMerge(loc,rem,loc.updatedAt,rem.updatedAt);
      return {merged:M.merged,pids:M.data.plans.map(x=>x.id+':'+x.name),tids:M.data.trips.map(x=>x.id),iids:M.data.inv.map(x=>x.id),plids:M.data.places.map(x=>x.id),home:M.data.home&&M.data.home.name};
    })()""")
    ok("gdMerge conserva cambios de ambos lados, respeta borrados (incl. equipo y lugares) y elige la versión más reciente",
       mg["merged"] and "a:Local A" in mg["pids"] and "d:Remoto D" in mg["pids"] and "c:Común nuevo" in mg["pids"] and not any(x.startswith("b:") for x in mg["pids"]) and set(mg["tids"]) == {"t1", "t2"} and "xt5" in mg["iids"] and "old1" not in mg["iids"] and "pl2" in mg["plids"] and "pldel" not in mg["plids"] and mg["home"] == "Casa", mg)
    exr = pg.evaluate("""(()=>{
      const l400=S.inv.find(x=>/100[-–]400/.test(x.name));
      openSheet({kind:'lens',id:l400.id});
      const sh=document.querySelector('#sheet').innerText;
      closeSheet();
      S.quick.items={}; S.quick.items[l400.id]=1;
      const bg=exBagCardHtml(S.quick.items);
      return {sh,bg};
    })()""")
    ok("la ficha del objetivo y el resumen de mochila muestran tu uso EXIF",
       "uso real (exif)" in exr["sh"].lower() and "disparos" in exr["sh"] and "Tu histórico EXIF con esta mochila" in exr["bg"] and "Cubre el" in exr["bg"], exr)
    ctx.close()
    b.close()
print("\n".join(R))
sys.exit(1 if any(r.startswith("FAIL") for r in R) else 0)
