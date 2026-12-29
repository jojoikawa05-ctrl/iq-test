// Сеть в приоритете (обновления приходят сами), без интернета — сохранённая копия
const C='vocal-1',F=['./','manifest.webmanifest','icon-180.png','icon-512.png'];
self.addEventListener('install',e=>e.waitUntil(caches.open(C).then(c=>c.addAll(F)).then(()=>self.skipWaiting())));
self.addEventListener('activate',e=>e.waitUntil(self.clients.claim()));
self.addEventListener('fetch',e=>{
  const u=new URL(e.request.url);if(e.request.method!=='GET')return;
  const font=/^fonts\.(googleapis|gstatic)\.com$/.test(u.hostname);
  if(!font&&u.origin!==location.origin)return;
  e.respondWith((async()=>{
    const c=await caches.open(C),hit=await c.match(e.request,{ignoreSearch:!font});
    if(font&&hit)return hit;
    try{const r=await fetch(e.request,hit?{signal:AbortSignal.timeout(4000)}:undefined);if(r.ok||r.type==='opaque')c.put(e.request,r.clone());return r}
    catch(x){if(hit)return hit;throw x}
  })());
});
