// The page itself comes from the network when there is one, so updates show at once. Everything else is cache first.
const CACHE='light-sheet-v2';
const FILES=[
  "./", "manifest.webmanifest",
  "icons/icon-192.png", "icons/icon-512.png", "icons/apple-touch-icon.png",
  "hdr/warm.mp4", "hdr/warm.png", "hdr/warm.avif",
  "hdr/soft.mp4", "hdr/soft.png", "hdr/soft.avif",
  "hdr/white.mp4", "hdr/white.png", "hdr/white.avif",
  "hdr/cool.mp4", "hdr/cool.png", "hdr/cool.avif",
  "hdr/cold.mp4", "hdr/cold.png", "hdr/cold.avif",
  "hdr/pink.mp4", "hdr/pink.png", "hdr/pink.avif",
  "hdr/amber.mp4", "hdr/amber.png", "hdr/amber.avif",
  "hdr/red.mp4", "hdr/red.png", "hdr/red.avif",
  "hdr/violet.mp4", "hdr/violet.png", "hdr/violet.avif",
  "hdr/blue.mp4", "hdr/blue.png", "hdr/blue.avif",
  "hdr/aqua.mp4", "hdr/aqua.png", "hdr/aqua.avif",
];
addEventListener('install',e=>e.waitUntil(caches.open(CACHE).then(c=>c.addAll(FILES.map(f=>new Request(f,{cache:'reload'})))).then(()=>skipWaiting())));
addEventListener('activate',e=>e.waitUntil(caches.keys().then(ks=>Promise.all(ks.filter(k=>k.startsWith('light-sheet-')&&k!==CACHE).map(k=>caches.delete(k)))).then(()=>clients.claim())));

// Safari asks for video in byte ranges and refuses a plain 200 answer.
async function ranged(req,res){
  const m=/^bytes=(\d*)-(\d*)$/.exec(req.headers.get('range')||''); if(!m||res.status!==200) return res;
  const b=await res.blob(), n=b.size, from=m[1]?+m[1]:Math.max(0,n-m[2]), to=m[1]&&m[2]?Math.min(+m[2],n-1):n-1;
  return new Response(b.slice(from,to+1),{status:206,headers:{'Content-Type':res.headers.get('Content-Type')||'video/mp4','Content-Range':`bytes ${from}-${to}/${n}`,'Content-Length':String(to-from+1),'Accept-Ranges':'bytes'}});
}
async function page(req,c){
  const hit=await c.match('./');
  const net=fetch(req,{cache:'no-cache'}).then(r=>{if(r.ok) c.put('./',r.clone());return r});
  if(!hit) return net;
  return Promise.race([net.then(r=>r.ok?r:hit,()=>hit),new Promise(ok=>setTimeout(ok,2000,hit))]);
}
addEventListener('fetch',e=>{
  const r=e.request; if(r.method!=='GET'||new URL(r.url).origin!==location.origin) return;
  e.respondWith(caches.open(CACHE).then(async c=>{
    if(r.mode==='navigate') return page(r,c);
    const hit=await c.match(r.url,{ignoreSearch:true});
    return hit?ranged(r,hit):fetch(r);
  }));
});
