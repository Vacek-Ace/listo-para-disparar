const CACHE="equipo-r7-v244";
const FILES=["./", "index.html", "manifest.webmanifest", "icons/icon-180.png", "icons/icon-192.png", "icons/icon-512.png", "icons/icon-maskable-512.png", "fonts/fonts.css", "fonts/fraunces-latin-500-normal.woff2", "fonts/fraunces-latin-600-normal.woff2", "fonts/fraunces-latin-700-normal.woff2", "fonts/fraunces-latin-800-normal.woff2", "fonts/inter-latin-400-normal.woff2", "fonts/inter-latin-500-normal.woff2", "fonts/inter-latin-600-normal.woff2", "fonts/inter-latin-700-normal.woff2", "fonts/inter-latin-800-normal.woff2", "fonts/jetbrains-mono-latin-500-normal.woff2", "fonts/jetbrains-mono-latin-600-normal.woff2", "fonts/jetbrains-mono-latin-700-normal.woff2"];
self.addEventListener("install",e=>{ e.waitUntil(caches.open(CACHE).then(c=>c.addAll(FILES.map(u=>new Request(u,{cache:"reload"})))).then(()=>self.skipWaiting())); });
self.addEventListener("activate",e=>{ e.waitUntil(caches.keys().then(ks=>Promise.all(ks.filter(k=>k!==CACHE).map(k=>caches.delete(k)))).then(()=>self.clients.claim())); });
self.addEventListener("fetch",e=>{ const r=e.request; if(r.method!=="GET") return;
  if(r.mode==="navigate"){
    // red primero, pero si tarda más de 2,5 s se abre la copia guardada (la descarga sigue y actualiza la copia)
    const net=fetch(r.url,{cache:"no-cache"}).then(res=>{ if(res&&res.ok){ const cp=res.clone(); return caches.open(CACHE).then(c=>c.put("index.html",cp)).then(()=>res); } return res; });
    e.waitUntil(net.catch(()=>{}));
    e.respondWith(caches.match("index.html").then(hit=>{ if(!hit) return net.catch(()=>caches.match("index.html")); return Promise.race([net.then(res=>res&&res.ok?res:hit).catch(()=>hit),new Promise(ok=>setTimeout(()=>ok(hit),2500))]); }));
    return; }
  e.respondWith(caches.match(r).then(hit=>hit||fetch(r))); });
