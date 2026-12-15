// Serves the app from cache first, so it opens with no signal, and refreshes the cache in the background.
const CACHE='light-sheet-v1';
const FILES=[
 "./",
 "manifest.webmanifest",
 "icons/icon-192.png",
 "icons/icon-512.png",
 "icons/apple-touch-icon.png",
 "hdr/warm.jpg",
 "hdr/soft.jpg",
 "hdr/white.jpg",
 "hdr/cool.jpg",
 "hdr/cold.jpg",
 "hdr/pink.jpg",
 "hdr/amber.jpg",
 "hdr/red.jpg",
 "hdr/violet.jpg",
 "hdr/blue.jpg",
 "hdr/aqua.jpg"
];
addEventListener('install',e=>e.waitUntil(caches.open(CACHE).then(c=>c.addAll(FILES)).then(()=>skipWaiting())));
addEventListener('activate',e=>e.waitUntil(caches.keys().then(ks=>Promise.all(ks.filter(k=>k.startsWith('light-sheet-')&&k!==CACHE).map(k=>caches.delete(k)))).then(()=>clients.claim())));
addEventListener('fetch',e=>{
  if(e.request.method!=='GET'||new URL(e.request.url).origin!==location.origin) return;
  e.respondWith(caches.open(CACHE).then(async c=>{
    const hit=await c.match(e.request,{ignoreSearch:true});
    const net=fetch(e.request).then(r=>{if(r.ok&&r.status===200) c.put(e.request,r.clone());return r});
    if(!hit) return net;
    e.waitUntil(net.catch(()=>{})); return hit;
  }));
});
